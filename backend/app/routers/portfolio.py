from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Ticker
from app.schemas import TickerCreate, TickerOut

router = APIRouter(prefix="/api/portfolio", tags=["Portafolio"])


@router.get("/tickers", response_model=list[TickerOut])
def list_tickers(include_inactive: bool = False, db: Session = Depends(get_db)):
    q = db.query(Ticker)
    if not include_inactive:
        q = q.filter(Ticker.active.is_(True))
    return q.order_by(Ticker.id.asc()).all()


@router.post("/tickers", response_model=TickerOut, status_code=status.HTTP_201_CREATED)
def add_ticker(payload: TickerCreate, db: Session = Depends(get_db)):
    symbol = payload.symbol.strip().upper()
    existing = db.query(Ticker).filter(Ticker.symbol == symbol).first()
    if existing:
        if not existing.active:
            existing.active = True
            existing.name = payload.name
            existing.exchange = payload.exchange
            existing.yf_symbol = payload.yf_symbol
            existing.yf_fallbacks = payload.yf_fallbacks
            existing.market = payload.market
            existing.currency = payload.currency
            existing.sector = payload.sector
            db.commit()
            db.refresh(existing)
            return existing
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La emisora {symbol} ya existe en tu cartera.",
        )

    ticker = Ticker(
        symbol=symbol,
        name=payload.name.strip(),
        exchange=payload.exchange.strip(),
        yf_symbol=payload.yf_symbol.strip(),
        yf_fallbacks=payload.yf_fallbacks.strip(),
        market=payload.market.strip().upper(),
        currency=payload.currency.strip().upper(),
        sector=payload.sector.strip(),
        active=True,
    )
    db.add(ticker)
    db.commit()
    db.refresh(ticker)
    return ticker


@router.delete("/tickers/{ticker_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_ticker(ticker_id: int, db: Session = Depends(get_db)):
    ticker = db.query(Ticker).filter(Ticker.id == ticker_id).first()
    if not ticker:
        raise HTTPException(status_code=404, detail="Emisora no encontrada.")
    ticker.active = False
    db.commit()
