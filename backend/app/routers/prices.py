from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import MatrixTableOut
from app.services.exporter import (
    build_matrix,
    export_full_workbook_xlsx,
    export_matrix_csv,
)

router = APIRouter(prefix="/api/prices", tags=["Precios y Logaritmos"])


@router.get("/matrix", response_model=MatrixTableOut)
def get_matrix(
    kind: str = Query(default="prices", pattern="^(prices|log_returns)$"),
    start_date: date | None = None,
    end_date: date | None = None,
    descending: bool = True,
    limit: int = Query(default=600, ge=10, le=5000),
    db: Session = Depends(get_db),
):
    tickers, rows = build_matrix(
        db=db,
        kind=kind,
        start_date=start_date,
        end_date=end_date,
        descending=descending,
    )
    return MatrixTableOut(
        kind=kind,
        start_date=start_date,
        end_date=end_date,
        total_rows=len(rows),
        tickers=[
            {"symbol": t.symbol, "name": t.name, "currency": t.currency, "market": t.market}
            for t in tickers
        ],
        rows=rows[:limit],
    )


@router.get("/export/csv")
def download_csv(
    kind: str = Query(default="prices", pattern="^(prices|log_returns)$"),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
):
    csv_text = export_matrix_csv(
        db=db, kind=kind, start_date=start_date, end_date=end_date, descending=False
    )
    filename = (
        "precios_cierre_diarios.csv" if kind == "prices" else "rendimientos_logaritmicos.csv"
    )
    return Response(
        content="\ufeff" + csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/excel")
def download_excel(
    snapshot_id: int | None = None,
    db: Session = Depends(get_db),
):
    content = export_full_workbook_xlsx(db=db, snapshot_id=snapshot_id)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="InverAgentes_Analisis_Completo.xlsx"'
        },
    )
