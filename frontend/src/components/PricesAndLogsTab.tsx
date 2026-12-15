"use client";

import React, { useEffect, useState } from "react";
import { ArrowDownUp, Download, FileSpreadsheet, Info } from "lucide-react";

import { api, MatrixTable } from "@/lib/api";

interface Props {
  defaultStart: string;
  defaultEnd: string;
  refreshTrigger: number;
}

export function PricesAndLogsTab({
  defaultStart,
  defaultEnd,
  refreshTrigger,
}: Props) {
  const [kind, setKind] = useState<"prices" | "log_returns">("prices");
  const [startDate, setStartDate] = useState(defaultStart);
  const [endDate, setEndDate] = useState(defaultEnd);
  const [descending, setDescending] = useState(true);
  const [data, setData] = useState<MatrixTable | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getMatrix(kind, startDate, endDate, descending)
      .then((res) => {
        if (active) setData(res);
      })
      .catch(console.error)
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [kind, startDate, endDate, descending, refreshTrigger]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setKind("prices")}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
              kind === "prices"
                ? "bg-indigo-600 text-white shadow"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Precios de Cierre Diarios
          </button>
          <button
            onClick={() => setKind("log_returns")}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
              kind === "log_returns"
                ? "bg-indigo-600 text-white shadow"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Logaritmos Naturales ln(Pₜ / Pₜ₋₁)
          </button>

          <button
            onClick={() => setDescending(!descending)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-300 hover:text-white"
          >
            <ArrowDownUp className="h-3.5 w-3.5" />
            {descending ? "Más recientes primero" : "Cronológico (01-Abr-2025 →)"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
          />
          <span className="text-xs text-slate-500">a</span>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white"
          />

          <a
            href={api.csvDownloadUrl(kind, startDate, endDate)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-white hover:bg-slate-700"
          >
            <Download className="h-3.5 w-3.5" />
            CSV ({kind === "prices" ? "Precios" : "Logaritmos"})
          </a>
          <a
            href={api.excelDownloadUrl()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-medium text-white hover:bg-emerald-500"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            Excel Completo (.xlsx)
          </a>
        </div>
      </div>

      <div className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-3 text-xs text-slate-400">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
        <div>
          {kind === "log_returns" ? (
            <>
              Cada celda muestra el logaritmo natural del cierre del día entre el cierre hábil anterior:{" "}
              <span className="font-mono text-slate-200">ln(Pₜ / Pₜ₋₁)</span>. El primer día de cada emisora
              (ej. 01 de abril de 2025) permanece vacío (<span className="text-slate-200">—</span>) porque no existe un cierre anterior.
              Los días festivos exclusivos de EE.UU. o México se muestran vacíos para no distorsionar la volatilidad.
            </>
          ) : (
            <>
              Tabla consultable y descargable de precios de cierre diarios extraídos por el{" "}
              <span className="text-slate-200 font-medium">Agente Extractor de Mercado</span>.
              Total de fechas registradas en el rango:{" "}
              <span className="font-semibold text-white">{data?.total_rows ?? 0}</span>.
            </>
          )}
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70">
        <div className="max-h-[600px] overflow-auto">
          {loading ? (
            <div className="p-10 text-center text-sm text-slate-400">
              Cargando matriz histórica...
            </div>
          ) : !data || data.rows.length === 0 ? (
            <div className="p-10 text-center text-sm text-slate-400">
              No hay precios almacenados todavía. Ejecuta los agentes para descargar la serie histórica.
            </div>
          ) : (
            <table className="w-full border-collapse text-right text-xs tabular-nums">
              <thead className="sticky top-0 z-20 border-b border-slate-800 bg-slate-950">
                <tr>
                  <th className="sticky left-0 z-30 bg-slate-950 px-4 py-3 text-left font-semibold text-slate-300">
                    Fecha
                  </th>
                  {data.tickers.map((t) => (
                    <th
                      key={t.symbol}
                      className="whitespace-nowrap px-3 py-3 font-semibold text-slate-300"
                      title={t.name}
                    >
                      <div>{t.symbol}</div>
                      <div className="text-[10px] font-normal text-slate-500">
                        {t.currency}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.rows.map((row) => {
                  const rowDate = String(row.date);
                  return (
                    <tr key={rowDate} className="hover:bg-slate-800/40">
                      <td className="sticky left-0 z-10 whitespace-nowrap bg-slate-900/95 px-4 py-2 text-left font-mono text-slate-300">
                        {rowDate}
                      </td>
                      {data.tickers.map((t) => {
                        const raw = row[t.symbol];
                        if (raw === null || raw === undefined) {
                          return (
                            <td
                              key={t.symbol}
                              className="px-3 py-2 text-slate-600"
                            >
                              —
                            </td>
                          );
                        }
                        const num = Number(raw);
                        if (kind === "prices") {
                          return (
                            <td
                              key={t.symbol}
                              className="whitespace-nowrap px-3 py-2 text-slate-200"
                            >
                              {num.toFixed(2)}
                            </td>
                          );
                        }
                        return (
                          <td
                            key={t.symbol}
                            className={`whitespace-nowrap px-3 py-2 font-mono ${
                              num > 0
                                ? "text-emerald-400"
                                : num < 0
                                ? "text-rose-400"
                                : "text-slate-400"
                            }`}
                          >
                            {(num * 100).toFixed(3)}%
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
