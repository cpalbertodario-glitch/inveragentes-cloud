from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field


class TickerBase(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    name: str = Field(..., min_length=1, max_length=160)
    exchange: str = Field(..., min_length=1, max_length=48)
    yf_symbol: str = Field(..., min_length=1, max_length=32)
    yf_fallbacks: str = ""
    market: str = "US"
    currency: str = "USD"
    sector: str = "General"
    active: bool = True


class TickerCreate(TickerBase):
    pass


class TickerOut(TickerBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class MetricRowOut(BaseModel):
    ticker_id: int
    symbol: str
    name: str
    exchange: str
    yf_symbol: str
    market: str
    currency: str
    sector: str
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
    pct_from_max: float | None = None
    pct_from_min: float | None = None
    kurtosis: float | None
    skewness: float | None
    signal: str
    score: float
    analyst_comment: str | None


class SnapshotSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    as_of_date: date
    start_date: date
    annual_rf: float
    monthly_rf: float
    trigger_type: str
    ai_provider: str
    created_at: datetime
    ticker_count: int = 0


class SnapshotDetailOut(SnapshotSummaryOut):
    portfolio_summary_ai: str | None = None
    metrics: list[MetricRowOut] = []


class EvolutionDeltaRow(BaseModel):
    symbol: str
    name: str
    currency: str
    prev_close: float | None
    curr_close: float | None
    price_change_pct: float | None
    prev_annual_return: float | None
    curr_annual_return: float | None
    delta_annual_return: float | None
    prev_monthly_return: float | None
    curr_monthly_return: float | None
    delta_monthly_return: float | None
    prev_annual_volatility: float | None
    curr_annual_volatility: float | None
    delta_annual_volatility: float | None
    prev_annual_ratio: float | None
    curr_annual_ratio: float | None
    delta_annual_ratio: float | None
    prev_monthly_ratio: float | None
    curr_monthly_ratio: float | None
    delta_monthly_ratio: float | None
    prev_signal: str | None
    curr_signal: str
    trend: str  # "MEJORA" | "ESTABLE" | "DETERIORO" | "NUEVO"


class EvolutionCompareOut(BaseModel):
    current_snapshot: SnapshotSummaryOut
    previous_snapshot: SnapshotSummaryOut | None
    rows: list[EvolutionDeltaRow]


class RunPipelineRequest(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    annual_rf: float = Field(default=0.15, ge=-0.5, le=2.0)
    monthly_rf: float = Field(default=0.02, ge=-0.5, le=1.0)
    label: str | None = None
    trigger_type: str = "manual"
    refresh_prices: bool = True


class AgentLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    run_id: str
    agent_name: str
    status: str
    message: str
    details_json: str | None
    created_at: datetime


class MatrixTableOut(BaseModel):
    kind: str  # "prices" | "log_returns"
    start_date: date | None
    end_date: date | None
    total_rows: int
    tickers: list[dict[str, str]]
    rows: list[dict[str, float | str | None]]
