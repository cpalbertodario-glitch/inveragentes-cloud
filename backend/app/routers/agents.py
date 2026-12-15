from __future__ import annotations

from datetime import date, timedelta
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents.orchestrator import MultiAgentOrchestrator
from app.config import get_settings
from app.database import get_db
from app.models import AgentRunLog, AnalysisSnapshot, Ticker
from app.routers.metrics import _serialize_snapshot_detail
from app.schemas import AgentLogOut, RunPipelineRequest

router = APIRouter(prefix="/api/agents", tags=["Sistema Multi-Agente"])
orchestrator = MultiAgentOrchestrator()


@router.post("/run")
def run_agents_now(
    payload: RunPipelineRequest,
    db: Session = Depends(get_db),
):
    snapshot, run_id = orchestrator.run_full_pipeline(
        db=db,
        start_date=payload.start_date,
        end_date=payload.end_date,
        annual_rf=payload.annual_rf,
        monthly_rf=payload.monthly_rf,
        label=payload.label,
        trigger_type=payload.trigger_type,
        refresh_prices=payload.refresh_prices,
    )
    return {
        "run_id": run_id,
        "snapshot": _serialize_snapshot_detail(db, snapshot),
    }


@router.post("/backfill-biweekly")
def generate_biweekly_history_snapshots(
    steps: int = Query(default=3, ge=1, le=6),
    end_date: date | None = None,
    annual_rf: float = Query(default=0.15),
    monthly_rf: float = Query(default=0.02),
    db: Session = Depends(get_db),
):
    """
    Genera cortes históricos cada 15 días hacia atrás (usando los precios ya descargados
    o descargándolos primero) para habilitar de inmediato la comparativa de evolución quincenal.
    """
    settings = get_settings()
    start_d = date.fromisoformat(settings.default_start_date)
    target_end = end_date or date.fromisoformat(settings.default_end_date)

    # Primero descargar/actualizar precios una sola vez hasta target_end
    active_tickers = (
        db.query(Ticker).filter(Ticker.active.is_(True)).order_by(Ticker.id.asc()).all()
    )
    orchestrator.market_agent.fetch_and_store(
        db=db,
        run_id=f"bf-{str(uuid.uuid4())[:8]}",
        tickers=active_tickers,
        start_date=start_d,
        end_date=target_end,
    )

    cut_dates = [target_end - timedelta(days=15 * i) for i in reversed(range(steps))]
    created_ids: list[int] = []

    for idx, cut_d in enumerate(cut_dates):
        snap, _ = orchestrator.run_full_pipeline(
            db=db,
            start_date=start_d,
            end_date=cut_d,
            annual_rf=annual_rf,
            monthly_rf=monthly_rf,
            label=f"Corte Quincenal {cut_d.isoformat()}",
            trigger_type="scheduled_15d" if idx < len(cut_dates) - 1 else "initial",
            refresh_prices=False,
        )
        created_ids.append(snap.id)

    return {
        "created_snapshot_ids": created_ids,
        "cut_dates": [d.isoformat() for d in cut_dates],
    }


@router.post("/run-scheduled")
def run_scheduled_biweekly_webhook(
    x_cron_secret: str | None = Header(default=None),
    secret: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """
    Endpoint seguro para disparadores externos en la nube cada 15 días
    (GitHub Actions, Render Cron Job, Google Cloud Scheduler o Vercel Cron).
    """
    settings = get_settings()
    provided = x_cron_secret or secret or ""
    if settings.cron_secret and provided != settings.cron_secret:
        raise HTTPException(status_code=403, detail="Token CRON_SECRET inválido.")

    today = date.today()
    snapshot, run_id = orchestrator.run_full_pipeline(
        db=db,
        start_date=date.fromisoformat(settings.default_start_date),
        end_date=today,
        annual_rf=settings.annual_risk_free_rate,
        monthly_rf=settings.monthly_risk_free_rate,
        label=f"Corte Automático 15d — {today.isoformat()}",
        trigger_type="scheduled_15d",
        refresh_prices=True,
    )
    return {
        "run_id": run_id,
        "snapshot_id": snapshot.id,
        "as_of_date": snapshot.as_of_date.isoformat(),
    }


@router.get("/logs", response_model=list[AgentLogOut])
def get_agent_logs(
    limit: int = Query(default=50, ge=5, le=200),
    db: Session = Depends(get_db),
):
    return (
        db.query(AgentRunLog)
        .order_by(AgentRunLog.created_at.desc(), AgentRunLog.id.desc())
        .limit(limit)
        .all()
    )


@router.get("/status")
def get_system_status(db: Session = Depends(get_db)):
    from app.main import get_next_scheduled_run

    settings = get_settings()
    active_tickers = db.query(Ticker).filter(Ticker.active.is_(True)).count()
    snapshots_count = db.query(AnalysisSnapshot).count()
    latest = (
        db.query(AnalysisSnapshot)
        .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
        .first()
    )
    ai_mode = (
        f"Google Gemini ({settings.gemini_model})"
        if settings.gemini_api_key
        else (
            f"OpenAI ({settings.openai_model})"
            if settings.openai_api_key
            else "Motor Cuantitativo Local (sin API key externa)"
        )
    )
    return {
        "active_tickers": active_tickers,
        "snapshots_count": snapshots_count,
        "latest_as_of_date": latest.as_of_date.isoformat() if latest else None,
        "default_start_date": settings.default_start_date,
        "default_end_date": settings.default_end_date,
        "annual_rf": settings.annual_risk_free_rate,
        "monthly_rf": settings.monthly_risk_free_rate,
        "biweekly_interval_days": settings.biweekly_interval_days,
        "scheduler_enabled": settings.enable_internal_scheduler,
        "next_scheduled_run": get_next_scheduled_run(),
        "ai_mode": ai_mode,
        "agents": [
            {
                "name": "Agente Extractor de Mercado",
                "role": "Descarga cierres diarios de NYSE/NASDAQ y BMV (.MX) desde Yahoo Finance y valida huecos.",
            },
            {
                "name": "Agente Cuantitativo",
                "role": "Calcula logaritmos naturales, rendimientos 252/22, volatilidad, ratios (15%/2%), min/max 252d, curtosis y asimetría.",
            },
            {
                "name": "Agente Analista IA",
                "role": "Clasifica oportunidades de COMPRA, MANTENER, VENTA o INVESTIGAR OTRA comparando evolución quincenal.",
            },
            {
                "name": "Agente Programador Quincenal",
                "role": f"Ejecuta actualizaciones automáticas cada {settings.biweekly_interval_days} días y conserva el historial de cortes.",
            },
        ],
    }
