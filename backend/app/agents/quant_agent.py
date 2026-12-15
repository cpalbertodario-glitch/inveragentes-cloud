from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date

import numpy as np
from sqlalchemy.orm import Session

from app.models import AgentRunLog, DailyPrice, Ticker


@dataclass
class ComputedTickerMetrics:
    ticker_id: int
    symbol: str
    last_close_date: date | None
    last_close_price: float | None
    n_obs_annual: int
    n_obs_monthly: int
    annual_return: float | None
    monthly_return: float | None
    annual_volatility: float | None
    monthly_volatility: float | None
    annual_ratio: float | None
    monthly_ratio: float | None
    min_price_252: float | None
    min_date_252: date | None
    max_price_252: float | None
    max_date_252: date | None
    kurtosis: float | None
    skewness: float | None


def excel_sample_skewness(values: list[float]) -> float | None:
    """
    Calcula el coeficiente de asimetría muestral idéntico a la función
    COEFICIENTE.ASIMETRIA (SKEW) de Excel:
        S = [n / ((n - 1)(n - 2))] * sum(((x_i - mean) / s)^3)
    """
    n = len(values)
    if n < 3:
        return None
    arr = np.asarray(values, dtype=np.float64)
    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1))
    if std == 0.0 or math.isnan(std):
        return None
    z3 = np.sum(((arr - mean) / std) ** 3)
    return float((n / ((n - 1) * (n - 2))) * z3)


def excel_sample_kurtosis(values: list[float]) -> float | None:
    """
    Calcula la curtosis muestral en exceso idéntica a la función
    CURTOSIS (KURT) de Excel:
        K = [n(n + 1) / ((n - 1)(n - 2)(n - 3))] * sum(((x_i - mean) / s)^4)
            - [3(n - 1)^2 / ((n - 2)(n - 3))]
    """
    n = len(values)
    if n < 4:
        return None
    arr = np.asarray(values, dtype=np.float64)
    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1))
    if std == 0.0 or math.isnan(std):
        return None
    z4 = np.sum(((arr - mean) / std) ** 4)
    term1 = (n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3)) * z4
    term2 = (3.0 * ((n - 1) ** 2)) / ((n - 2) * (n - 3))
    return float(term1 - term2)


def compute_ticker_metrics(
    ticker_id: int,
    symbol: str,
    closes_with_dates: list[tuple[date, float]],
    annual_rf: float = 0.15,
    monthly_rf: float = 0.02,
    annual_window: int = 252,
    monthly_window: int = 22,
) -> ComputedTickerMetrics:
    """
    Ejecuta exactamente el modelo cuantitativo del inversionista sobre una serie
    cronológica ascendente [(fecha, precio_cierre), ...]:
      - Logaritmos naturales: ln(P_t / P_{t-1}), primer registro vacío (None)
      - Rendimiento Anual: promedio(últimos 252 logs) * 252
      - Rendimiento Mensual: promedio(últimos 22 logs) * 22
      - Volatilidad Anual: desvest_muestral(últimos 252 logs) * sqrt(252)
      - Volatilidad Mensual: desvest_muestral(últimos 22 logs) * sqrt(22)
      - Ratio Anual: (Rendimiento Anual - 15%) / Volatilidad Anual
      - Ratio Mensual: (Rendimiento Mensual - 2%) / Volatilidad Mensual
      - Mínimo y Máximo con fecha sobre los últimos 252 cierres
      - Curtosis y Coeficiente de Asimetría muestrales sobre los últimos 252 logs
    """
    if not closes_with_dates:
        return ComputedTickerMetrics(
            ticker_id=ticker_id,
            symbol=symbol,
            last_close_date=None,
            last_close_price=None,
            n_obs_annual=0,
            n_obs_monthly=0,
            annual_return=None,
            monthly_return=None,
            annual_volatility=None,
            monthly_volatility=None,
            annual_ratio=None,
            monthly_ratio=None,
            min_price_252=None,
            min_date_252=None,
            max_price_252=None,
            max_date_252=None,
            kurtosis=None,
            skewness=None,
        )

    ordered = sorted(closes_with_dates, key=lambda x: x[0])
    last_close_date, last_close_price = ordered[-1]

    # Serie de rendimientos logarítmicos (el índice 0 no tiene rendimiento)
    log_returns: list[float] = []
    for i in range(1, len(ordered)):
        prev_p = ordered[i - 1][1]
        curr_p = ordered[i][1]
        if prev_p > 0 and curr_p > 0:
            log_returns.append(math.log(curr_p / prev_p))

    # Últimos 252 y 22 elementos empezando desde el último registro hacia atrás
    r_annual = log_returns[-annual_window:] if log_returns else []
    r_monthly = log_returns[-monthly_window:] if log_returns else []

    n_annual = len(r_annual)
    n_monthly = len(r_monthly)

    annual_return: float | None = None
    annual_volatility: float | None = None
    annual_ratio: float | None = None

    if n_annual >= 1:
        arr_a = np.asarray(r_annual, dtype=np.float64)
        annual_return = float(np.mean(arr_a) * annual_window)
        if n_annual >= 2:
            std_a = float(np.std(arr_a, ddof=1))
            annual_volatility = float(std_a * math.sqrt(annual_window))
            if annual_volatility > 0:
                annual_ratio = float((annual_return - annual_rf) / annual_volatility)

    monthly_return: float | None = None
    monthly_volatility: float | None = None
    monthly_ratio: float | None = None

    if n_monthly >= 1:
        arr_m = np.asarray(r_monthly, dtype=np.float64)
        monthly_return = float(np.mean(arr_m) * monthly_window)
        if n_monthly >= 2:
            std_m = float(np.std(arr_m, ddof=1))
            monthly_volatility = float(std_m * math.sqrt(monthly_window))
            if monthly_volatility > 0:
                monthly_ratio = float((monthly_return - monthly_rf) / monthly_volatility)

    # Mínimos y máximos sobre los últimos 252 cierres reales
    closes_252 = ordered[-annual_window:]
    min_date_252, min_price_252 = min(closes_252, key=lambda x: x[1])
    max_date_252, max_price_252 = max(closes_252, key=lambda x: x[1])

    # Curtosis y Asimetría muestral (fórmula exacta de Excel) sobre los últimos 252 logaritmos
    kurtosis = excel_sample_kurtosis(r_annual)
    skewness = excel_sample_skewness(r_annual)

    return ComputedTickerMetrics(
        ticker_id=ticker_id,
        symbol=symbol,
        last_close_date=last_close_date,
        last_close_price=float(last_close_price),
        n_obs_annual=n_annual,
        n_obs_monthly=n_monthly,
        annual_return=annual_return,
        monthly_return=monthly_return,
        annual_volatility=annual_volatility,
        monthly_volatility=monthly_volatility,
        annual_ratio=annual_ratio,
        monthly_ratio=monthly_ratio,
        min_price_252=float(min_price_252),
        min_date_252=min_date_252,
        max_price_252=float(max_price_252),
        max_date_252=max_date_252,
        kurtosis=kurtosis,
        skewness=skewness,
    )


class QuantMetricsAgent:
    """
    Agente Cuantitativo:
    Calcula rendimientos anual/mensual, volatilidad anual/mensual, ratios de desempeño
    con tasa libre de riesgo (15% anual / 2% mensual), mínimos y máximos de 252 cierres con fecha,
    curtosis y coeficiente de asimetría.
    """

    AGENT_NAME = "Agente Cuantitativo"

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

    def compute_portfolio(
        self,
        db: Session,
        run_id: str,
        tickers: list[Ticker],
        start_date: date,
        end_date: date,
        annual_rf: float = 0.15,
        monthly_rf: float = 0.02,
        annual_window: int = 252,
        monthly_window: int = 22,
    ) -> list[ComputedTickerMetrics]:
        self._log(
            db,
            run_id,
            "running",
            f"Calculando métricas cuantitativas (ventanas {annual_window}d / {monthly_window}d, "
            f"tasas {annual_rf*100:.1f}% anual / {monthly_rf*100:.1f}% mensual).",
        )

        results: list[ComputedTickerMetrics] = []
        insufficient_window: list[str] = []

        for ticker in tickers:
            rows = (
                db.query(DailyPrice.trade_date, DailyPrice.close_price)
                .filter(
                    DailyPrice.ticker_id == ticker.id,
                    DailyPrice.trade_date >= start_date,
                    DailyPrice.trade_date <= end_date,
                )
                .order_by(DailyPrice.trade_date.asc())
                .all()
            )
            closes = [(r[0], float(r[1])) for r in rows]
            metrics = compute_ticker_metrics(
                ticker_id=ticker.id,
                symbol=ticker.symbol,
                closes_with_dates=closes,
                annual_rf=annual_rf,
                monthly_rf=monthly_rf,
                annual_window=annual_window,
                monthly_window=monthly_window,
            )
            if metrics.n_obs_annual < annual_window:
                insufficient_window.append(
                    f"{ticker.symbol} ({metrics.n_obs_annual}/{annual_window} obs)"
                )
            results.append(metrics)

        computed_ok = sum(1 for m in results if m.annual_return is not None)
        self._log(
            db,
            run_id,
            "success" if not insufficient_window else "warning",
            f"Métricas calculadas para {computed_ok}/{len(tickers)} empresas "
            f"(rendimientos, volatilidad, ratios, min/max 252d, curtosis y asimetría).",
            details={
                "empresas_calculadas": computed_ok,
                "ventana_menor_252": insufficient_window,
            },
        )
        return results
