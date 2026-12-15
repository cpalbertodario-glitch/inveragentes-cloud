from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
import yfinance as yf
from sqlalchemy.orm import Session

from app.models import AgentRunLog, DailyPrice, Ticker


@dataclass
class TickerFetchResult:
    symbol: str
    used_yf_symbol: str
    rows_fetched: int
    first_date: date | None
    last_date: date | None
    status: str
    note: str = ""


class MarketDataAgent:
    """
    Agente Extractor de Mercado:
    Descarga los precios de cierre diarios desde Yahoo Finance (incluyendo emisoras .MX de la BMV),
    valida huecos o errores por emisora, almacena la serie histórica y calcula los rendimientos
    logarítmicos diarios dejando el primer registro sin valor.
    """

    AGENT_NAME = "Agente Extractor de Mercado"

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
    def _extract_close_series(df: pd.DataFrame) -> pd.Series | None:
        if df is None or df.empty:
            return None

        close_col = None
        if isinstance(df.columns, pd.MultiIndex):
            if "Close" in df.columns.get_level_values(0):
                sub = df["Close"]
                close_col = sub.iloc[:, 0] if isinstance(sub, pd.DataFrame) else sub
        elif "Close" in df.columns:
            close_col = df["Close"]

        if close_col is None:
            return None

        series = pd.to_numeric(close_col, errors="coerce").dropna()
        series = series[series > 0]
        if series.empty:
            return None
        return series

    def _download_ticker_series(
        self,
        ticker: Ticker,
        start_date: date,
        end_date: date,
    ) -> tuple[str, pd.Series | None, str]:
        candidates = [ticker.yf_symbol] + [
            s.strip() for s in (ticker.yf_fallbacks or "").split(",") if s.strip()
        ]
        # yfinance end es exclusivo, por lo que sumamos 1 día para incluir end_date
        end_exclusive = end_date + timedelta(days=1)
        last_err = ""

        for candidate in candidates:
            try:
                df = yf.download(
                    candidate,
                    start=start_date.isoformat(),
                    end=end_exclusive.isoformat(),
                    interval="1d",
                    auto_adjust=False,
                    progress=False,
                    threads=False,
                )
                series = self._extract_close_series(df)
                if series is not None and len(series) > 0:
                    note = (
                        f"Fallback utilizado: {candidate}"
                        if candidate != ticker.yf_symbol
                        else ""
                    )
                    return candidate, series, note
            except Exception as exc:  # noqa: BLE001
                last_err = str(exc)

        return ticker.yf_symbol, None, last_err or "Sin datos disponibles en Yahoo Finance"

    def fetch_and_store(
        self,
        db: Session,
        run_id: str,
        tickers: list[Ticker],
        start_date: date,
        end_date: date,
    ) -> list[TickerFetchResult]:
        self._log(
            db,
            run_id,
            "running",
            f"Iniciando descarga de precios de cierre diarios para {len(tickers)} emisoras "
            f"({start_date.isoformat()} → {end_date.isoformat()}).",
        )

        results: list[TickerFetchResult] = []
        warnings: list[str] = []

        for ticker in tickers:
            used_symbol, series, note = self._download_ticker_series(
                ticker, start_date, end_date
            )
            if series is None or series.empty:
                warnings.append(f"{ticker.symbol} ({used_symbol}): {note}")
                results.append(
                    TickerFetchResult(
                        symbol=ticker.symbol,
                        used_yf_symbol=used_symbol,
                        rows_fetched=0,
                        first_date=None,
                        last_date=None,
                        status="warning",
                        note=note,
                    )
                )
                continue

            # Mapear fechas limpias YYYY-MM-DD -> float
            fetched_map: dict[date, float] = {}
            for idx, val in series.items():
                trade_day = idx.date() if hasattr(idx, "date") else pd.Timestamp(idx).date()
                if start_date <= trade_day <= end_date:
                    fetched_map[trade_day] = float(val)

            if not fetched_map:
                warnings.append(f"{ticker.symbol}: sin registros en el rango solicitado.")
                results.append(
                    TickerFetchResult(
                        symbol=ticker.symbol,
                        used_yf_symbol=used_symbol,
                        rows_fetched=0,
                        first_date=None,
                        last_date=None,
                        status="warning",
                        note="Sin registros dentro del rango de fechas.",
                    )
                )
                continue

            # Upsert de precios diarios
            existing_rows = {
                row.trade_date: row
                for row in db.query(DailyPrice)
                .filter(
                    DailyPrice.ticker_id == ticker.id,
                    DailyPrice.trade_date >= start_date,
                    DailyPrice.trade_date <= end_date,
                )
                .all()
            }

            for trade_day, close_val in fetched_map.items():
                if trade_day in existing_rows:
                    existing_rows[trade_day].close_price = close_val
                else:
                    db.add(
                        DailyPrice(
                            ticker_id=ticker.id,
                            trade_date=trade_day,
                            close_price=close_val,
                            log_return=None,
                        )
                    )
            db.flush()

            # Recalcular logaritmos naturales ordenados cronológicamente (primer registro = None)
            ordered_rows = (
                db.query(DailyPrice)
                .filter(DailyPrice.ticker_id == ticker.id)
                .order_by(DailyPrice.trade_date.asc())
                .all()
            )
            prev_close: float | None = None
            for row in ordered_rows:
                if prev_close is None or prev_close <= 0 or row.close_price <= 0:
                    row.log_return = None
                else:
                    row.log_return = math.log(row.close_price / prev_close)
                prev_close = row.close_price

            db.commit()

            sorted_dates = sorted(fetched_map.keys())
            results.append(
                TickerFetchResult(
                    symbol=ticker.symbol,
                    used_yf_symbol=used_symbol,
                    rows_fetched=len(sorted_dates),
                    first_date=sorted_dates[0],
                    last_date=sorted_dates[-1],
                    status="success",
                    note=note,
                )
            )

        ok_count = sum(1 for r in results if r.status == "success")
        final_status = "success" if ok_count == len(tickers) else ("warning" if ok_count > 0 else "error")
        self._log(
            db,
            run_id,
            final_status,
            f"Descarga completada: {ok_count}/{len(tickers)} emisoras actualizadas con cierres y rendimientos logarítmicos.",
            details={
                "actualizadas": ok_count,
                "total": len(tickers),
                "advertencias": warnings,
                "detalle": [
                    {
                        "symbol": r.symbol,
                        "yf_symbol": r.used_yf_symbol,
                        "rows": r.rows_fetched,
                        "range": f"{r.first_date}..{r.last_date}" if r.first_date else None,
                        "note": r.note,
                    }
                    for r in results
                ],
            },
        )
        return results
