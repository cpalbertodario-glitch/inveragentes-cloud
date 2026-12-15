from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnalysisSnapshot, SnapshotMetric, Ticker
from app.schemas import (
    EvolutionCompareOut,
    EvolutionDeltaRow,
    MetricRowOut,
    SnapshotDetailOut,
    SnapshotSummaryOut,
)

router = APIRouter(prefix="/api/metrics", tags=["Métricas y Evolución"])


def _serialize_snapshot_summary(db: Session, snap: AnalysisSnapshot) -> SnapshotSummaryOut:
    count = (
        db.query(SnapshotMetric)
        .filter(SnapshotMetric.snapshot_id == snap.id)
        .count()
    )
    return SnapshotSummaryOut(
        id=snap.id,
        label=snap.label,
        as_of_date=snap.as_of_date,
        start_date=snap.start_date,
        annual_rf=snap.annual_rf,
        monthly_rf=snap.monthly_rf,
        trigger_type=snap.trigger_type,
        ai_provider=snap.ai_provider,
        created_at=snap.created_at,
        ticker_count=count,
    )


def _serialize_snapshot_detail(db: Session, snap: AnalysisSnapshot) -> SnapshotDetailOut:
    rows = (
        db.query(SnapshotMetric, Ticker)
        .join(Ticker, Ticker.id == SnapshotMetric.ticker_id)
        .filter(SnapshotMetric.snapshot_id == snap.id)
        .order_by(Ticker.id.asc())
        .all()
    )
    metrics_out: list[MetricRowOut] = []
    for m, t in rows:
        pct_from_max = None
        pct_from_min = None
        if m.last_close_price is not None:
            if m.max_price_252 and m.max_price_252 > 0:
                pct_from_max = (m.last_close_price / m.max_price_252) - 1.0
            if m.min_price_252 and m.min_price_252 > 0:
                pct_from_min = (m.last_close_price / m.min_price_252) - 1.0

        metrics_out.append(
            MetricRowOut(
                ticker_id=t.id,
                symbol=t.symbol,
                name=t.name,
                exchange=t.exchange,
                yf_symbol=t.yf_symbol,
                market=t.market,
                currency=t.currency,
                sector=t.sector,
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
                pct_from_max=pct_from_max,
                pct_from_min=pct_from_min,
                kurtosis=m.kurtosis,
                skewness=m.skewness,
                signal=m.signal,
                score=m.score,
                analyst_comment=m.analyst_comment,
            )
        )

    return SnapshotDetailOut(
        id=snap.id,
        label=snap.label,
        as_of_date=snap.as_of_date,
        start_date=snap.start_date,
        annual_rf=snap.annual_rf,
        monthly_rf=snap.monthly_rf,
        trigger_type=snap.trigger_type,
        ai_provider=snap.ai_provider,
        created_at=snap.created_at,
        ticker_count=len(metrics_out),
        portfolio_summary_ai=snap.portfolio_summary_ai,
        metrics=metrics_out,
    )


@router.get("/snapshots", response_model=list[SnapshotSummaryOut])
def list_snapshots(db: Session = Depends(get_db)):
    snaps = (
        db.query(AnalysisSnapshot)
        .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
        .all()
    )
    return [_serialize_snapshot_summary(db, s) for s in snaps]


@router.get("/latest", response_model=SnapshotDetailOut | None)
def get_latest_snapshot(db: Session = Depends(get_db)):
    snap = (
        db.query(AnalysisSnapshot)
        .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
        .first()
    )
    if not snap:
        return None
    return _serialize_snapshot_detail(db, snap)


@router.get("/snapshots/{snapshot_id}", response_model=SnapshotDetailOut)
def get_snapshot(snapshot_id: int, db: Session = Depends(get_db)):
    snap = db.query(AnalysisSnapshot).filter(AnalysisSnapshot.id == snapshot_id).first()
    if not snap:
        raise HTTPException(status_code=404, detail="Corte histórico no encontrado.")
    return _serialize_snapshot_detail(db, snap)


@router.get("/compare", response_model=EvolutionCompareOut | None)
def compare_snapshots(
    current_id: int | None = None,
    previous_id: int | None = None,
    db: Session = Depends(get_db),
):
    snaps = (
        db.query(AnalysisSnapshot)
        .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
        .all()
    )
    if not snaps:
        return None

    curr_snap = (
        next((s for s in snaps if s.id == current_id), None)
        if current_id is not None
        else snaps[0]
    )
    if not curr_snap:
        raise HTTPException(status_code=404, detail="Snapshot actual no encontrado.")

    prev_snap = None
    if previous_id is not None:
        prev_snap = next((s for s in snaps if s.id == previous_id), None)
    else:
        for s in snaps:
            if s.id != curr_snap.id:
                prev_snap = s
                break

    curr_rows = (
        db.query(SnapshotMetric, Ticker)
        .join(Ticker, Ticker.id == SnapshotMetric.ticker_id)
        .filter(SnapshotMetric.snapshot_id == curr_snap.id)
        .order_by(Ticker.id.asc())
        .all()
    )

    prev_map: dict[int, SnapshotMetric] = {}
    if prev_snap:
        prev_rows = (
            db.query(SnapshotMetric)
            .filter(SnapshotMetric.snapshot_id == prev_snap.id)
            .all()
        )
        prev_map = {r.ticker_id: r for r in prev_rows}

    delta_rows: list[EvolutionDeltaRow] = []
    for m, t in curr_rows:
        pm = prev_map.get(t.id)
        price_chg = None
        if pm and pm.last_close_price and m.last_close_price and pm.last_close_price > 0:
            price_chg = (m.last_close_price / pm.last_close_price) - 1.0

        def _diff(curr_v: float | None, prev_v: float | None) -> float | None:
            if curr_v is None or prev_v is None:
                return None
            return curr_v - prev_v

        d_ar = _diff(m.annual_ratio, pm.annual_ratio if pm else None)
        d_mr = _diff(m.monthly_ratio, pm.monthly_ratio if pm else None)

        if pm is None:
            trend = "NUEVO"
        elif d_ar is not None and d_ar > 0.03:
            trend = "MEJORA"
        elif d_ar is not None and d_ar < -0.03:
            trend = "DETERIORO"
        else:
            trend = "ESTABLE"

        delta_rows.append(
            EvolutionDeltaRow(
                symbol=t.symbol,
                name=t.name,
                currency=t.currency,
                prev_close=pm.last_close_price if pm else None,
                curr_close=m.last_close_price,
                price_change_pct=price_chg,
                prev_annual_return=pm.annual_return if pm else None,
                curr_annual_return=m.annual_return,
                delta_annual_return=_diff(m.annual_return, pm.annual_return if pm else None),
                prev_monthly_return=pm.monthly_return if pm else None,
                curr_monthly_return=m.monthly_return,
                delta_monthly_return=_diff(m.monthly_return, pm.monthly_return if pm else None),
                prev_annual_volatility=pm.annual_volatility if pm else None,
                curr_annual_volatility=m.annual_volatility,
                delta_annual_volatility=_diff(
                    m.annual_volatility, pm.annual_volatility if pm else None
                ),
                prev_annual_ratio=pm.annual_ratio if pm else None,
                curr_annual_ratio=m.annual_ratio,
                delta_annual_ratio=d_ar,
                prev_monthly_ratio=pm.monthly_ratio if pm else None,
                curr_monthly_ratio=m.monthly_ratio,
                delta_monthly_ratio=d_mr,
                prev_signal=pm.signal if pm else None,
                curr_signal=m.signal,
                trend=trend,
            )
        )

    return EvolutionCompareOut(
        current_snapshot=_serialize_snapshot_summary(db, curr_snap),
        previous_snapshot=_serialize_snapshot_summary(db, prev_snap) if prev_snap else None,
        rows=delta_rows,
    )


@router.get("/history/{symbol}")
def get_ticker_evolution_history(symbol: str, db: Session = Depends(get_db)):
    ticker = db.query(Ticker).filter(Ticker.symbol == symbol.upper()).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Emisora no encontrada.")

    rows = (
        db.query(SnapshotMetric, AnalysisSnapshot)
        .join(AnalysisSnapshot, AnalysisSnapshot.id == SnapshotMetric.snapshot_id)
        .filter(SnapshotMetric.ticker_id == ticker.id)
        .order_by(AnalysisSnapshot.as_of_date.asc(), AnalysisSnapshot.id.asc())
        .all()
    )
    return {
        "symbol": ticker.symbol,
        "name": ticker.name,
        "currency": ticker.currency,
        "points": [
            {
                "snapshot_id": snap.id,
                "label": snap.label,
                "as_of_date": snap.as_of_date.isoformat(),
                "close_price": m.last_close_price,
                "annual_return": m.annual_return,
                "monthly_return": m.monthly_return,
                "annual_volatility": m.annual_volatility,
                "monthly_volatility": m.monthly_volatility,
                "annual_ratio": m.annual_ratio,
                "monthly_ratio": m.monthly_ratio,
                "kurtosis": m.kurtosis,
                "skewness": m.skewness,
                "signal": m.signal,
                "score": m.score,
            }
            for m, snap in rows
        ],
    }
