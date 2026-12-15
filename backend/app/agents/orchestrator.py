from __future__ import annotations

import json
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.agents.analyst_agent import InvestmentAnalystAgent
from app.agents.market_agent import MarketDataAgent
from app.agents.quant_agent import QuantMetricsAgent
from app.config import get_settings
from app.models import AgentRunLog, AnalysisSnapshot, SnapshotMetric, Ticker


class MultiAgentOrchestrator:
    """
    Orquestador Multi-Agente:
    Coordina en secuencia:
      1. Agente Extractor de Mercado (Yahoo Finance -> cierres diarios + logaritmos)
      2. Agente Cuantitativo (métricas 252d / 22d, ratios, min/max, curtosis, asimetría)
      3. Agente Analista IA (señales Compra/Mantener/Venta/Investigar + comparación quincenal)
    Guarda un Snapshot histórico inmutable en cada ejecución para rastrear la evolución cada 15 días.
    """

    AGENT_NAME = "Orquestador Multi-Agente"

    def __init__(self) -> None:
        self.market_agent = MarketDataAgent()
        self.quant_agent = QuantMetricsAgent()
        self.analyst_agent = InvestmentAnalystAgent()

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

    def run_full_pipeline(
        self,
        db: Session,
        start_date: date | None = None,
        end_date: date | None = None,
        annual_rf: float | None = None,
        monthly_rf: float | None = None,
        label: str | None = None,
        trigger_type: str = "manual",
        refresh_prices: bool = True,
    ) -> tuple[AnalysisSnapshot, str]:
        settings = get_settings()
        eff_start = start_date or date.fromisoformat(settings.default_start_date)
        eff_end = end_date or date.fromisoformat(settings.default_end_date)
        eff_annual_rf = annual_rf if annual_rf is not None else settings.annual_risk_free_rate
        eff_monthly_rf = monthly_rf if monthly_rf is not None else settings.monthly_risk_free_rate

        run_id = str(uuid.uuid4())[:12]
        tickers = (
            db.query(Ticker)
            .filter(Ticker.active.is_(True))
            .order_by(Ticker.id.asc())
            .all()
        )

        self._log(
            db,
            run_id,
            "running",
            f"Ejecución multi-agente iniciada (disparador: {trigger_type}) para {len(tickers)} empresas "
            f"con corte al {eff_end.isoformat()}.",
        )

        # 1. Agente Extractor de Mercado
        if refresh_prices:
            self.market_agent.fetch_and_store(
                db=db,
                run_id=run_id,
                tickers=tickers,
                start_date=eff_start,
                end_date=eff_end,
            )

        # Obtener snapshot inmediatamente anterior (para medir evolución quincenal)
        prev_snapshot = (
            db.query(AnalysisSnapshot)
            .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
            .first()
        )
        prev_metrics_by_ticker: dict[int, SnapshotMetric] = {}
        if prev_snapshot:
            prev_rows = (
                db.query(SnapshotMetric)
                .filter(SnapshotMetric.snapshot_id == prev_snapshot.id)
                .all()
            )
            prev_metrics_by_ticker = {r.ticker_id: r for r in prev_rows}

        # 2. Agente Cuantitativo
        computed = self.quant_agent.compute_portfolio(
            db=db,
            run_id=run_id,
            tickers=tickers,
            start_date=eff_start,
            end_date=eff_end,
            annual_rf=eff_annual_rf,
            monthly_rf=eff_monthly_rf,
            annual_window=settings.annual_trading_days,
            monthly_window=settings.monthly_trading_days,
        )

        # 3. Agente Analista IA
        eval_map, portfolio_summary, ai_provider = self.analyst_agent.evaluate_portfolio(
            db=db,
            run_id=run_id,
            tickers=tickers,
            computed_metrics=computed,
            prev_metrics_by_ticker=prev_metrics_by_ticker,
            annual_rf=eff_annual_rf,
            monthly_rf=eff_monthly_rf,
        )

        # 4. Guardar Snapshot Histórico para evolución cada 15 días
        snapshot_label = label or (
            f"Corte Quincenal {eff_end.isoformat()}"
            if trigger_type == "scheduled_15d"
            else f"Corte {eff_end.isoformat()}"
        )
        snapshot = AnalysisSnapshot(
            label=snapshot_label,
            as_of_date=eff_end,
            start_date=eff_start,
            annual_rf=eff_annual_rf,
            monthly_rf=eff_monthly_rf,
            trigger_type=trigger_type,
            portfolio_summary_ai=portfolio_summary,
            ai_provider=ai_provider,
        )
        db.add(snapshot)
        db.flush()

        for m in computed:
            ev = eval_map[m.symbol]
            db.add(
                SnapshotMetric(
                    snapshot_id=snapshot.id,
                    ticker_id=m.ticker_id,
                    last_close_date=m.last_close_date,
                    last_close_price=m.last_close_price,
                    n_obs_annual=m.n_obs_annual,
                    n_obs_monthly=m.n_obs_monthly,
                    annual_return=m.annual_return,
                    monthly_return=m.monthly_return,
                    annual_volatility=m.annual_volatility,
                    monthly_volatility=m.monthly_volatility,
                    annual_ratio=m.annual_ratio,
                    monthly_ratio=m.monthly_ratio,
                    min_price_252=m.min_price_252,
                    min_date_252=m.min_date_252,
                    max_price_252=m.max_price_252,
                    max_date_252=m.max_date_252,
                    kurtosis=m.kurtosis,
                    skewness=m.skewness,
                    signal=ev.signal,
                    score=ev.score,
                    analyst_comment=ev.comment,
                )
            )
        db.commit()
        db.refresh(snapshot)

        self._log(
            db,
            run_id,
            "success",
            f"Snapshot #{snapshot.id} ('{snapshot.label}') guardado con éxito. "
            f"Historial preservado para comparación de evolución quincenal.",
            details={"snapshot_id": snapshot.id, "as_of_date": eff_end.isoformat()},
        )
        return snapshot, run_id
