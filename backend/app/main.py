from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.orchestrator import MultiAgentOrchestrator
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import agents, metrics, portfolio, prices
from app.seed import seed_initial_tickers

settings = get_settings()
scheduler: BackgroundScheduler | None = None


def _scheduled_biweekly_job() -> None:
    db = SessionLocal()
    try:
        orchestrator = MultiAgentOrchestrator()
        today = date.today()
        orchestrator.run_full_pipeline(
            db=db,
            start_date=date.fromisoformat(settings.default_start_date),
            end_date=today,
            annual_rf=settings.annual_risk_free_rate,
            monthly_rf=settings.monthly_risk_free_rate,
            label=f"Corte Automático 15d — {today.isoformat()}",
            trigger_type="scheduled_15d",
            refresh_prices=True,
        )
    finally:
        db.close()


def get_next_scheduled_run() -> str | None:
    if scheduler is None:
        return None
    job = scheduler.get_job("biweekly_market_sync")
    if job and job.next_run_time:
        return job.next_run_time.isoformat()
    return None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global scheduler
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_tickers(db)
    finally:
        db.close()

    if settings.enable_internal_scheduler:
        scheduler = BackgroundScheduler(timezone="UTC")
        scheduler.add_job(
            _scheduled_biweekly_job,
            trigger="interval",
            days=settings.biweekly_interval_days,
            id="biweekly_market_sync",
            replace_existing=True,
        )
        scheduler.start()

    yield

    if scheduler is not None:
        scheduler.shutdown(wait=False)
        scheduler = None


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Plataforma cloud multi-agente para análisis cuantitativo bursátil y seguimiento quincenal.",
    lifespan=lifespan,
)

cors_origins = settings.cors_origin_list
allow_all = "*" in cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else cors_origins,
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(portfolio.router)
app.include_router(prices.router)
app.include_router(metrics.router)
app.include_router(agents.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": settings.app_name}
