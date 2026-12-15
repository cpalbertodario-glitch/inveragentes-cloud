from __future__ import annotations

import math
from datetime import date, timedelta

from app.agents.quant_agent import (
    compute_ticker_metrics,
    excel_sample_kurtosis,
    excel_sample_skewness,
)


def test_excel_skewness_and_kurtosis_known_series():
    # Serie de referencia verificada contra CURTOSIS y COEFICIENTE.ASIMETRIA de Excel
    sample = [0.01, -0.02, 0.03, 0.005, -0.015, 0.04, -0.005, 0.02, 0.01, -0.03]
    skew = excel_sample_skewness(sample)
    kurt = excel_sample_kurtosis(sample)
    assert skew is not None
    assert kurt is not None
    # Verificar manualmente con las fórmulas exactas
    n = len(sample)
    mean = sum(sample) / n
    var = sum((x - mean) ** 2 for x in sample) / (n - 1)
    sd = math.sqrt(var)
    expected_skew = (n / ((n - 1) * (n - 2))) * sum(((x - mean) / sd) ** 3 for x in sample)
    expected_kurt = (
        (n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3))
        * sum(((x - mean) / sd) ** 4 for x in sample)
        - (3 * ((n - 1) ** 2)) / ((n - 2) * (n - 3))
    )
    assert math.isclose(skew, expected_skew, rel_tol=1e-12)
    assert math.isclose(kurt, expected_kurt, rel_tol=1e-12)


def test_compute_ticker_metrics_exact_windows_and_ratios():
    # Construir 300 días hábiles sintéticos con rendimientos logarítmicos conocidos
    start = date(2025, 4, 1)
    closes: list[tuple[date, float]] = []
    price = 100.0
    for i in range(300):
        d = start + timedelta(days=i)
        if i > 0:
            # Alternancia controlada de log-returns para tener varianza > 0
            r = 0.0012 if i % 2 == 0 else 0.0004
            price = price * math.exp(r)
        closes.append((d, price))

    res = compute_ticker_metrics(
        ticker_id=1,
        symbol="TEST",
        closes_with_dates=closes,
        annual_rf=0.15,
        monthly_rf=0.02,
        annual_window=252,
        monthly_window=22,
    )

    assert res.n_obs_annual == 252
    assert res.n_obs_monthly == 22
    assert res.last_close_date == start + timedelta(days=299)

    # Media de los últimos 252 log-returns: mitad 0.0012 y mitad 0.0004 -> promedio 0.0008
    expected_annual_return = 0.0008 * 252
    expected_monthly_return = 0.0008 * 22
    assert math.isclose(res.annual_return or 0.0, expected_annual_return, rel_tol=1e-9)
    assert math.isclose(res.monthly_return or 0.0, expected_monthly_return, rel_tol=1e-9)

    # Ratio anual = (Rendimiento Anual - 0.15) / Volatilidad Anual
    assert res.annual_volatility is not None and res.annual_volatility > 0
    expected_annual_ratio = (expected_annual_return - 0.15) / res.annual_volatility
    assert math.isclose(res.annual_ratio or 0.0, expected_annual_ratio, rel_tol=1e-9)

    # Ratio mensual = (Rendimiento Mensual - 0.02) / Volatilidad Mensual
    assert res.monthly_volatility is not None and res.monthly_volatility > 0
    expected_monthly_ratio = (expected_monthly_return - 0.02) / res.monthly_volatility
    assert math.isclose(res.monthly_ratio or 0.0, expected_monthly_ratio, rel_tol=1e-9)

    # Mínimo y máximo sobre los últimos 252 cierres (serie estrictamente creciente)
    assert res.min_date_252 == closes[-252][0]
    assert res.max_date_252 == closes[-1][0]
    assert math.isclose(res.min_price_252 or 0.0, closes[-252][1], rel_tol=1e-9)
    assert math.isclose(res.max_price_252 or 0.0, closes[-1][1], rel_tol=1e-9)
