from __future__ import annotations

from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Ticker(Base):
    __tablename__ = "tickers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    exchange: Mapped[str] = mapped_column(String(48), nullable=False)
    yf_symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    yf_fallbacks: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    market: Mapped[str] = mapped_column(String(12), default="US", nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    sector: Mapped[str] = mapped_column(String(64), default="General", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    prices: Mapped[list[DailyPrice]] = relationship(
        "DailyPrice", back_populates="ticker", cascade="all, delete-orphan"
    )
    metrics: Mapped[list[SnapshotMetric]] = relationship(
        "SnapshotMetric", back_populates="ticker", cascade="all, delete-orphan"
    )


class DailyPrice(Base):
    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("ticker_id", "trade_date", name="uq_ticker_trade_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ticker_id: Mapped[int] = mapped_column(ForeignKey("tickers.id", ondelete="CASCADE"), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    close_price: Mapped[float] = mapped_column(Float, nullable=False)
    log_return: Mapped[float | None] = mapped_column(Float, nullable=True)

    ticker: Mapped[Ticker] = relationship("Ticker", back_populates="prices")


class AnalysisSnapshot(Base):
    __tablename__ = "analysis_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    as_of_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    annual_rf: Mapped[float] = mapped_column(Float, default=0.15, nullable=False)
    monthly_rf: Mapped[float] = mapped_column(Float, default=0.02, nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    portfolio_summary_ai: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_provider: Mapped[str] = mapped_column(String(32), default="quant_engine", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    metrics: Mapped[list[SnapshotMetric]] = relationship(
        "SnapshotMetric", back_populates="snapshot", cascade="all, delete-orphan"
    )


class SnapshotMetric(Base):
    __tablename__ = "snapshot_metrics"
    __table_args__ = (UniqueConstraint("snapshot_id", "ticker_id", name="uq_snapshot_ticker"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("analysis_snapshots.id", ondelete="CASCADE"), index=True
    )
    ticker_id: Mapped[int] = mapped_column(
        ForeignKey("tickers.id", ondelete="CASCADE"), index=True
    )

    last_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_close_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_obs_annual: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    n_obs_monthly: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    annual_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    monthly_return: Mapped[float | None] = mapped_column(Float, nullable=True)
    annual_volatility: Mapped[float | None] = mapped_column(Float, nullable=True)
    monthly_volatility: Mapped[float | None] = mapped_column(Float, nullable=True)
    annual_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    monthly_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)

    min_price_252: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_date_252: Mapped[date | None] = mapped_column(Date, nullable=True)
    max_price_252: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_date_252: Mapped[date | None] = mapped_column(Date, nullable=True)

    kurtosis: Mapped[float | None] = mapped_column(Float, nullable=True)
    skewness: Mapped[float | None] = mapped_column(Float, nullable=True)

    signal: Mapped[str] = mapped_column(String(24), default="MANTENER", nullable=False)
    score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    analyst_comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    snapshot: Mapped[AnalysisSnapshot] = relationship("AnalysisSnapshot", back_populates="metrics")
    ticker: Mapped[Ticker] = relationship("Ticker", back_populates="metrics")


class AgentRunLog(Base):
    __tablename__ = "agent_run_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
