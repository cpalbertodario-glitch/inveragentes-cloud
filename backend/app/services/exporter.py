from __future__ import annotations

import csv
import io
from datetime import date

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.models import AnalysisSnapshot, DailyPrice, SnapshotMetric, Ticker


def build_matrix(
    db: Session,
    kind: str,
    start_date: date | None = None,
    end_date: date | None = None,
    descending: bool = True,
) -> tuple[list[Ticker], list[dict[str, float | str | None]]]:
    """
    Construye la tabla matricial (Fecha x Emisoras) para precios de cierre ('prices')
    o rendimientos logarítmicos ('log_returns').
    Deja vacío (None) el primer registro de cada acción en 'log_returns' y los días
    festivos propios de cada mercado.
    """
    tickers = (
        db.query(Ticker)
        .filter(Ticker.active.is_(True))
        .order_by(Ticker.id.asc())
        .all()
    )
    if not tickers:
        return [], []

    ticker_ids = [t.id for t in tickers]
    id_to_symbol = {t.id: t.symbol for t in tickers}

    q = db.query(DailyPrice).filter(DailyPrice.ticker_id.in_(ticker_ids))
    if start_date:
        q = q.filter(DailyPrice.trade_date >= start_date)
    if end_date:
        q = q.filter(DailyPrice.trade_date <= end_date)

    all_prices = q.order_by(DailyPrice.trade_date.asc()).all()

    # Recalcular logaritmos relativos al start_date solicitado para garantizar que
    # la primera fecha de cada emisora dentro del rango sea None.
    by_ticker: dict[int, list[DailyPrice]] = {tid: [] for tid in ticker_ids}
    for row in all_prices:
        by_ticker[row.ticker_id].append(row)

    grid: dict[date, dict[str, float | None]] = {}
    for tid, plist in by_ticker.items():
        symbol = id_to_symbol[tid]
        prev_close: float | None = None
        for idx, p in enumerate(plist):
            if p.trade_date not in grid:
                grid[p.trade_date] = {}
            if kind == "prices":
                grid[p.trade_date][symbol] = round(p.close_price, 6)
            else:
                if idx == 0 or prev_close is None or prev_close <= 0 or p.close_price <= 0:
                    grid[p.trade_date][symbol] = None
                else:
                    import math

                    grid[p.trade_date][symbol] = math.log(p.close_price / prev_close)
            prev_close = p.close_price

    sorted_dates = sorted(grid.keys(), reverse=descending)
    rows: list[dict[str, float | str | None]] = []
    for d in sorted_dates:
        row_obj: dict[str, float | str | None] = {"date": d.isoformat()}
        day_map = grid[d]
        for t in tickers:
            row_obj[t.symbol] = day_map.get(t.symbol)
        rows.append(row_obj)

    return tickers, rows


def export_matrix_csv(
    db: Session,
    kind: str,
    start_date: date | None = None,
    end_date: date | None = None,
    descending: bool = False,
) -> str:
    tickers, rows = build_matrix(
        db, kind=kind, start_date=start_date, end_date=end_date, descending=descending
    )
    buf = io.StringIO()
    fieldnames = ["Fecha"] + [t.symbol for t in tickers]
    writer = csv.writer(buf)
    writer.writerow(fieldnames)

    for r in rows:
        line = [r["date"]]
        for t in tickers:
            val = r.get(t.symbol)
            if val is None:
                line.append("")
            elif kind == "prices":
                line.append(f"{float(val):.4f}")
            else:
                line.append(f"{float(val):.8f}")
        writer.writerow(line)
    return buf.getvalue()


def export_full_workbook_xlsx(
    db: Session,
    snapshot_id: int | None = None,
) -> bytes:
    wb = openpyxl.Workbook()

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    center = Alignment(horizontal="center", vertical="center")

    def style_header(ws) -> None:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center
        ws.freeze_panes = "B2"

    def autosize(ws) -> None:
        for col in ws.columns:
            col_idx = col[0].column
            max_len = 10
            for cell in col[:200]:
                v = str(cell.value or "")
                if len(v) > max_len:
                    max_len = min(len(v), 36)
            ws.column_dimensions[get_column_letter(col_idx)].width = max_len + 3

    # Obtener snapshot seleccionado o el más reciente
    if snapshot_id is not None:
        snapshot = db.query(AnalysisSnapshot).filter(AnalysisSnapshot.id == snapshot_id).first()
    else:
        snapshot = (
            db.query(AnalysisSnapshot)
            .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
            .first()
        )

    # Hoja 1: Métricas Cuantitativas
    ws_metrics = wb.active
    ws_metrics.title = "Metricas_Actuales"
    ws_metrics.append(
        [
            "Ticker",
            "Empresa",
            "Bolsa",
            "Moneda",
            "Último Cierre",
            "Fecha Cierre",
            "Rend. Anual (252)",
            "Rend. Mensual (22)",
            "Vol. Anual (252)",
            "Vol. Mensual (22)",
            "Ratio Anual",
            "Ratio Mensual",
            "Mínimo 252d",
            "Fecha Mínimo",
            "Máximo 252d",
            "Fecha Máximo",
            "Curtosis",
            "Asimetría",
            "Señal Agente",
            "Puntaje",
            "Comentario Agente",
        ]
    )
    style_header(ws_metrics)

    if snapshot:
        rows = (
            db.query(SnapshotMetric, Ticker)
            .join(Ticker, Ticker.id == SnapshotMetric.ticker_id)
            .filter(SnapshotMetric.snapshot_id == snapshot.id)
            .order_by(Ticker.id.asc())
            .all()
        )
        for m, t in rows:
            ws_metrics.append(
                [
                    t.symbol,
                    t.name,
                    t.exchange,
                    t.currency,
                    m.last_close_price,
                    m.last_close_date.isoformat() if m.last_close_date else "",
                    m.annual_return,
                    m.monthly_return,
                    m.annual_volatility,
                    m.monthly_volatility,
                    m.annual_ratio,
                    m.monthly_ratio,
                    m.min_price_252,
                    m.min_date_252.isoformat() if m.min_date_252 else "",
                    m.max_price_252,
                    m.max_date_252.isoformat() if m.max_date_252 else "",
                    m.kurtosis,
                    m.skewness,
                    m.signal,
                    m.score,
                    m.analyst_comment or "",
                ]
            )
            r_idx = ws_metrics.max_row
            for c_idx in (7, 8, 9, 10, 11, 12):
                ws_metrics.cell(row=r_idx, column=c_idx).number_format = "0.00%"
            for c_idx in (5, 13, 15):
                ws_metrics.cell(row=r_idx, column=c_idx).number_format = "#,##0.00"
            for c_idx in (17, 18):
                ws_metrics.cell(row=r_idx, column=c_idx).number_format = "0.0000"
    autosize(ws_metrics)

    # Hoja 2: Precios de Cierre Diarios
    ws_prices = wb.create_sheet("Precios_Cierre")
    start_d = snapshot.start_date if snapshot else None
    end_d = snapshot.as_of_date if snapshot else None
    tickers, price_rows = build_matrix(
        db, kind="prices", start_date=start_d, end_date=end_d, descending=False
    )
    ws_prices.append(["Fecha"] + [t.symbol for t in tickers])
    style_header(ws_prices)
    for r in price_rows:
        ws_prices.append([r["date"]] + [r.get(t.symbol) for t in tickers])
    autosize(ws_prices)

    # Hoja 3: Rendimientos Logarítmicos Diarios
    ws_logs = wb.create_sheet("Logaritmos_Diarios")
    tickers, log_rows = build_matrix(
        db, kind="log_returns", start_date=start_d, end_date=end_d, descending=False
    )
    ws_logs.append(["Fecha"] + [t.symbol for t in tickers])
    style_header(ws_logs)
    for r in log_rows:
        ws_logs.append([r["date"]] + [r.get(t.symbol) for t in tickers])
    autosize(ws_logs)

    # Hoja 4: Historial de Cortes Quincenales
    ws_hist = wb.create_sheet("Historico_Evolucion")
    ws_hist.append(
        [
            "ID Corte",
            "Etiqueta",
            "Fecha Corte",
            "Ticker",
            "Último Cierre",
            "Rend. Anual",
            "Rend. Mensual",
            "Vol. Anual",
            "Vol. Mensual",
            "Ratio Anual",
            "Ratio Mensual",
            "Curtosis",
            "Asimetría",
            "Señal",
        ]
    )
    style_header(ws_hist)
    all_snaps = (
        db.query(AnalysisSnapshot)
        .order_by(AnalysisSnapshot.as_of_date.desc(), AnalysisSnapshot.id.desc())
        .all()
    )
    for snap in all_snaps:
        srows = (
            db.query(SnapshotMetric, Ticker)
            .join(Ticker, Ticker.id == SnapshotMetric.ticker_id)
            .filter(SnapshotMetric.snapshot_id == snap.id)
            .order_by(Ticker.id.asc())
            .all()
        )
        for m, t in srows:
            ws_hist.append(
                [
                    snap.id,
                    snap.label,
                    snap.as_of_date.isoformat(),
                    t.symbol,
                    m.last_close_price,
                    m.annual_return,
                    m.monthly_return,
                    m.annual_volatility,
                    m.monthly_volatility,
                    m.annual_ratio,
                    m.monthly_ratio,
                    m.kurtosis,
                    m.skewness,
                    m.signal,
                ]
            )
            r_idx = ws_hist.max_row
            for c_idx in (6, 7, 8, 9, 10, 11):
                ws_hist.cell(row=r_idx, column=c_idx).number_format = "0.00%"
    autosize(ws_hist)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
