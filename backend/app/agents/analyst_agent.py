from __future__ import annotations

import json
from dataclasses import dataclass

import httpx
from sqlalchemy.orm import Session

from app.agents.quant_agent import ComputedTickerMetrics
from app.config import get_settings
from app.models import AgentRunLog, SnapshotMetric, Ticker


@dataclass
class StockEvaluation:
    symbol: str
    signal: str  # "COMPRA" | "MANTENER" | "VENTA" | "INVESTIGAR_OTRA"
    score: float
    comment: str


class InvestmentAnalystAgent:
    """
    Agente Analista de Inversiones:
    Combina un motor cuantitativo determinista (siempre disponible) con un módulo opcional
    de IA generativa (Google Gemini u OpenAI) para clasificar cada acción en:
    COMPRA, MANTENER, VENTA o INVESTIGAR_OTRA, y generar un resumen ejecutivo de cartera.
    """

    AGENT_NAME = "Agente Analista IA"

    def _log(
        self,
        db: Session,
        run_id: str,
        status: str,
        message: str,
        details: dict | None = None,
    ) -> None:
        db.add(
            AgentRunLog(
                run_id=run_id,
                agent_name=self.AGENT_NAME,
                status=status,
                message=message,
                details_json=json.dumps(details, ensure_ascii=False, default=str)
                if details
                else None,
            )
        )
        db.commit()

    @staticmethod
    def _evaluate_deterministic(
        m: ComputedTickerMetrics,
        prev: SnapshotMetric | None,
        annual_rf: float,
        monthly_rf: float,
    ) -> StockEvaluation:
        if m.annual_return is None or m.annual_volatility is None:
            return StockEvaluation(
                symbol=m.symbol,
                signal="INVESTIGAR_OTRA",
                score=0.0,
                comment="Sin datos históricos suficientes para evaluar esta emisora.",
            )

        ar = m.annual_ratio if m.annual_ratio is not None else -1.0
        mr = m.monthly_ratio if m.monthly_ratio is not None else 0.0
        kurt = m.kurtosis if m.kurtosis is not None else 0.0
        skew = m.skewness if m.skewness is not None else 0.0

        # Score cuantitativo transparente (0 - 100)
        score = 50.0
        score += max(-28.0, min(28.0, ar * 28.0))
        score += max(-16.0, min(16.0, mr * 10.0))
        # Penalización moderada por colas pesadas extremas (curtosis > 4)
        if kurt > 4.0:
            score -= min(8.0, (kurt - 4.0) * 1.5)
        # Bonificación/penalización por asimetría
        if skew > 0.25:
            score += 4.0
        elif skew < -0.5:
            score -= 5.0

        # Ajuste por evolución respecto al corte quincenal anterior
        delta_note = ""
        if prev is not None and prev.annual_ratio is not None and m.annual_ratio is not None:
            d_ar = m.annual_ratio - prev.annual_ratio
            if d_ar > 0.08:
                score += 5.0
                delta_note = f" Mejora quincenal en Ratio Anual (+{d_ar*100:.1f} pp)."
            elif d_ar < -0.08:
                score -= 5.0
                delta_note = f" Deterioro quincenal en Ratio Anual ({d_ar*100:.1f} pp)."

        score = round(max(0.0, min(100.0, score)), 1)

        # Clasificación clara de decisión del inversionista
        if ar >= 0.20 and (mr >= 0.0 or (m.monthly_return or 0.0) >= 0.0):
            signal = "COMPRA"
            headline = "Oportunidad de compra"
        elif ar >= 0.0 and mr >= -0.35:
            signal = "MANTENER"
            headline = "Mantener en cartera y vigilar"
        elif ar < -0.35 and mr < -0.20:
            signal = "INVESTIGAR_OTRA"
            headline = "Evaluar reemplazo / investigar otra empresa"
        else:
            signal = "VENTA"
            headline = "Precaución / evaluar toma de utilidades o venta"

        # Posición relativa entre mínimo y máximo 252d
        pos_note = ""
        if (
            m.last_close_price is not None
            and m.max_price_252
            and m.min_price_252
            and m.max_price_252 > m.min_price_252
        ):
            pct_from_max = ((m.last_close_price / m.max_price_252) - 1.0) * 100.0
            pos_note = f" Cotiza a {pct_from_max:.1f}% de su máximo 252d."

        tail_note = ""
        if kurt > 4.0:
            tail_note = f" Alerta de colas pesadas (curtosis {kurt:.2f})."
        elif skew < -0.5:
            tail_note = f" Sesgo negativo en rendimientos (asimetría {skew:.2f})."

        comment = (
            f"{headline}: Rend. anual {m.annual_return*100:.1f}% vs tasa {annual_rf*100:.0f}% "
            f"(Ratio anual {ar*100:.1f}%), mensual {(m.monthly_return or 0)*100:.1f}% vs {monthly_rf*100:.0f}% "
            f"(Ratio mensual {mr*100:.1f}%).{pos_note}{tail_note}{delta_note}"
        )

        return StockEvaluation(symbol=m.symbol, signal=signal, score=score, comment=comment)

    @staticmethod
    def _build_quant_portfolio_summary(
        evals: list[StockEvaluation],
        metrics_by_symbol: dict[str, ComputedTickerMetrics],
        annual_rf: float,
        monthly_rf: float,
    ) -> str:
        compras = [e for e in evals if e.signal == "COMPRA"]
        mantener = [e for e in evals if e.signal == "MANTENER"]
        ventas = [e for e in evals if e.signal == "VENTA"]
        investigar = [e for e in evals if e.signal == "INVESTIGAR_OTRA"]

        ranked = sorted(evals, key=lambda x: x.score, reverse=True)
        top3 = ", ".join(
            f"{e.symbol} (Ratio Anual {(metrics_by_symbol[e.symbol].annual_ratio or 0)*100:.1f}%)"
            for e in ranked[:3]
            if e.symbol in metrics_by_symbol
        )
        weak3 = ", ".join(
            f"{e.symbol} (Ratio Anual {(metrics_by_symbol[e.symbol].annual_ratio or 0)*100:.1f}%)"
            for e in ranked[-3:]
            if e.symbol in metrics_by_symbol
        )

        lines = [
            f"Resumen Cuantitativo de Cartera (Tasas objetivo: {annual_rf*100:.0f}% anual / {monthly_rf*100:.0f}% mensual):",
            f"• Distribución de señales: {len(compras)} COMPRA, {len(mantener)} MANTENER, "
            f"{len(ventas)} VENTA y {len(investigar)} INVESTIGAR OTRA.",
            f"• Líderes ajustados por riesgo: {top3 or 'N/A'}.",
            f"• Rezago relativo a vigilar/reemplazar: {weak3 or 'N/A'}.",
        ]
        if compras:
            lines.append(
                f"• Candidatas prioritarias para acumular: {', '.join(e.symbol for e in compras)}."
            )
        if investigar:
            lines.append(
                f"• Sugerencia del Agente: revisar tesis fundamental o buscar alternativas para {', '.join(e.symbol for e in investigar)}."
            )
        return "\n".join(lines)

    def _try_llm_summary(
        self,
        prompt: str,
    ) -> tuple[str | None, str]:
        settings = get_settings()

        # 1. Intentar Google Gemini si hay API Key configurada
        if settings.gemini_api_key:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
            )
            try:
                resp = httpx.post(
                    url,
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=25.0,
                )
                resp.raise_for_status()
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text")
                )
                if text:
                    return text.strip(), "gemini"
            except Exception:  # noqa: BLE001
                pass

        # 2. Intentar OpenAI si hay API Key configurada
        if settings.openai_api_key:
            try:
                resp = httpx.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": settings.openai_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "Eres un analista cuantitativo senior de renta variable que escribe reportes claros, concisos y accionables en español.",
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.3,
                    },
                    timeout=25.0,
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"]
                if text:
                    return text.strip(), "openai"
            except Exception:  # noqa: BLE001
                pass

        return None, "quant_engine"

    def evaluate_portfolio(
        self,
        db: Session,
        run_id: str,
        tickers: list[Ticker],
        computed_metrics: list[ComputedTickerMetrics],
        prev_metrics_by_ticker: dict[int, SnapshotMetric],
        annual_rf: float,
        monthly_rf: float,
    ) -> tuple[dict[str, StockEvaluation], str, str]:
        self._log(
            db,
            run_id,
            "running",
            f"Evaluando oportunidades de compra, venta o reemplazo para {len(computed_metrics)} empresas.",
        )

        ticker_map = {t.symbol: t for t in tickers}
        metrics_by_symbol = {m.symbol: m for m in computed_metrics}
        evals: list[StockEvaluation] = []

        for m in computed_metrics:
            prev = prev_metrics_by_ticker.get(m.ticker_id)
            evals.append(self._evaluate_deterministic(m, prev, annual_rf, monthly_rf))

        eval_map = {e.symbol: e for e in evals}
        fallback_summary = self._build_quant_portfolio_summary(
            evals, metrics_by_symbol, annual_rf, monthly_rf
        )

        # Intentar enriquecimiento con LLM si existe API key
        table_lines = []
        for m in computed_metrics:
            ev = eval_map[m.symbol]
            t = ticker_map.get(m.symbol)
            table_lines.append(
                f"- {m.symbol} ({t.name if t else ''}): "
                f"RendAnual={(m.annual_return or 0)*100:.1f}%, "
                f"RendMens={(m.monthly_return or 0)*100:.1f}%, "
                f"VolAnual={(m.annual_volatility or 0)*100:.1f}%, "
                f"RatioAnual={(m.annual_ratio or 0)*100:.1f}%, "
                f"RatioMens={(m.monthly_ratio or 0)*100:.1f}%, "
                f"Curtosis={m.kurtosis if m.kurtosis is not None else 'N/A'}, "
                f"Asimetría={m.skewness if m.skewness is not None else 'N/A'}, "
                f"Señal={ev.signal}"
            )

        prompt = (
            "Analiza esta cartera de acciones con base en las métricas cuantitativas actuales "
            f"(tasa objetivo anual {annual_rf*100:.0f}% y mensual {monthly_rf*100:.0f}%). "
            "Entrega un informe ejecutivo breve en español (máximo 180 palabras) dividido en: "
            "1) Principales oportunidades de compra, 2) Alertas de riesgo/venta (incluyendo curtosis/asimetría), "
            "y 3) Empresas rezagadas donde conviene investigar otra alternativa.\n\n"
            + "\n".join(table_lines)
        )

        llm_text, provider = self._try_llm_summary(prompt)
        summary = llm_text if llm_text else fallback_summary

        counts = {
            sig: sum(1 for e in evals if e.signal == sig)
            for sig in ("COMPRA", "MANTENER", "VENTA", "INVESTIGAR_OTRA")
        }
        self._log(
            db,
            run_id,
            "success",
            f"Diagnóstico finalizado ({provider}): {counts['COMPRA']} COMPRA, "
            f"{counts['MANTENER']} MANTENER, {counts['VENTA']} VENTA, "
            f"{counts['INVESTIGAR_OTRA']} INVESTIGAR OTRA.",
            details={"provider": provider, "conteo_senales": counts},
        )
        return eval_map, summary, provider
