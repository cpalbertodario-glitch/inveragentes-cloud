"use client";

import React, { useEffect, useState } from "react";
import { CalendarClock, History, Sparkles } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  api,
  EvolutionCompare,
  SnapshotSummary,
  TickerHistoryResponse,
} from "@/lib/api";
import {
  fmtPct,
  fmtPrice,
  fmtSignedPct,
  fmtSignedPP,
  signalStyle,
  trendStyle,
} from "@/lib/format";

interface Props {
  snapshots: SnapshotSummary[];
  onDataUpdated: () => void;
}

export function EvolutionTab({ snapshots, onDataUpdated }: Props) {
  const [currentId, setCurrentId] = useState<number | undefined>(snapshots[0]?.id);
  const [previousId, setPreviousId] = useState<number | undefined>(snapshots[1]?.id);
  const [comparison, setComparison] = useState<EvolutionCompare | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState<string>("AAPL");
  const [tickerHistory, setTickerHistory] = useState<TickerHistoryResponse | null>(
    null
  );
  const [backfilling, setBackfilling] = useState(false);

  useEffect(() => {
    if (snapshots.length > 0) {
      setCurrentId((prev) =>
        prev && snapshots.some((s) => s.id === prev) ? prev : snapshots[0].id
      );
    }
    if (snapshots.length > 1) {
      setPreviousId((prev) =>
        prev && snapshots.some((s) => s.id === prev) ? prev : snapshots[1].id
      );
    }
  }, [snapshots]);

  useEffect(() => {
    if (!currentId) return;
    api
      .compareSnapshots(currentId, previousId)
      .then((res) => {
        setComparison(res);
        if (res && res.rows.length > 0 && !selectedSymbol) {
          setSelectedSymbol(res.rows[0].symbol);
        }
      })
      .catch(console.error);
  }, [currentId, previousId]);

  useEffect(() => {
    if (!selectedSymbol || snapshots.length === 0) return;
    api
      .getTickerHistory(selectedSymbol)
      .then(setTickerHistory)
      .catch(console.error);
  }, [selectedSymbol, snapshots.length]);

  const handleBackfill = async () => {
    setBackfilling(true);
    try {
      const res = await api.backfillBiweekly(3);
      if (res.created_snapshot_ids.length >= 2) {
        const ids = res.created_snapshot_ids;
        setCurrentId(ids[ids.length - 1]);
        setPreviousId(ids[ids.length - 2]);
      }
      onDataUpdated();
    } catch (e) {
      console.error(e);
    } finally {
      setBackfilling(false);
    }
  };

  if (snapshots.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center">
        <History className="mx-auto mb-3 h-10 w-10 text-slate-500" />
        <h3 className="text-lg font-semibold text-white">
          Sin historial de cortes quincenales aún
        </h3>
        <p className="mx-auto mt-2 max-w-lg text-sm text-slate-400">
          Cada 15 días los agentes guardan un corte inmutable con todas las métricas
          para comparar la evolución de cada empresa. Puedes generar ahora mismo 3 cortes
          históricos quincenales (-30d, -15d y 01-Dic-2026) para estrenar la comparativa.
        </p>
        <button
          onClick={handleBackfill}
          disabled={backfilling}
          className="mt-5 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {backfilling
            ? "Generando cortes quincenales..."
            : "Generar 3 Cortes Quincenales Históricos"}
        </button>
      </div>
    );
  }

  const chartPoints =
    tickerHistory?.points.map((p) => ({
      fecha: p.as_of_date,
      rendAnual: p.annual_return !== null ? Number((p.annual_return * 100).toFixed(2)) : null,
      volAnual:
        p.annual_volatility !== null
          ? Number((p.annual_volatility * 100).toFixed(2))
          : null,
      ratioAnual: p.annual_ratio !== null ? Number((p.annual_ratio * 100).toFixed(2)) : null,
    })) ?? [];

  return (
    <div className="space-y-6">
      {/* Barra de selección de cortes */}
      <div className="flex flex-col gap-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-indigo-400" />
            <span className="text-xs font-semibold text-slate-300">
              Comparar Corte:
            </span>
          </div>
          <select
            value={currentId ?? ""}
            onChange={(e) => setCurrentId(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {snapshots.map((s) => (
              <option key={s.id} value={s.id}>
                #{s.id} · {s.label} ({s.as_of_date})
              </option>
            ))}
          </select>

          <span className="text-xs text-slate-500">vs. anterior:</span>

          <select
            value={previousId ?? ""}
            onChange={(e) =>
              setPreviousId(e.target.value ? Number(e.target.value) : undefined)
            }
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            <option value="">(Sin corte previo)</option>
            {snapshots
              .filter((s) => s.id !== currentId)
              .map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} · {s.label} ({s.as_of_date})
                </option>
              ))}
          </select>
        </div>

        {snapshots.length < 3 && (
          <button
            onClick={handleBackfill}
            disabled={backfilling}
            className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-500/40 bg-indigo-500/10 px-3.5 py-2 text-xs font-medium text-indigo-300 hover:bg-indigo-500/20 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {backfilling
              ? "Calculando cortes..."
              : "Simular 3 Cortes Quincenales (-30d, -15d, Actual)"}
          </button>
        )}
      </div>

      {/* Gráfica de evolución por empresa */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Evolución Histórica por Empresa (Cortes Guardados)
            </h3>
            <p className="text-xs text-slate-400">
              Visualiza cómo evolucionaron el Rendimiento Anual, Volatilidad y Ratio Anual en cada corte quincenal.
            </p>
          </div>
          <select
            value={selectedSymbol}
            onChange={(e) => setSelectedSymbol(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-white"
          >
            {(comparison?.rows ?? []).map((r) => (
              <option key={r.symbol} value={r.symbol}>
                {r.symbol} — {r.name}
              </option>
            ))}
          </select>
        </div>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartPoints} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="fecha" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis unit="%" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#020617",
                  border: "1px solid #334155",
                  borderRadius: "12px",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              <Line
                type="monotone"
                dataKey="rendAnual"
                name="Rend. Anual (%)"
                stroke="#10b981"
                strokeWidth={2.5}
                dot={{ r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="volAnual"
                name="Volatilidad Anual (%)"
                stroke="#f59e0b"
                strokeWidth={2}
                dot={{ r: 4 }}
              />
              <Line
                type="monotone"
                dataKey="ratioAnual"
                name="Ratio Anual (%)"
                stroke="#818cf8"
                strokeWidth={2.5}
                dot={{ r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Tabla comparativa de evolución quincenal */}
      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70">
        <div className="border-b border-slate-800 px-5 py-4">
          <h3 className="text-sm font-semibold text-white">
            Comparativa Quincenal de Métricas
          </h3>
          <p className="text-xs text-slate-400">
            Variaciones expresadas en puntos porcentuales (pp) entre{" "}
            <span className="text-slate-200">
              {comparison?.previous_snapshot?.as_of_date ?? "Sin corte anterior"}
            </span>{" "}
            y{" "}
            <span className="text-slate-200">
              {comparison?.current_snapshot.as_of_date}
            </span>
            .
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-right text-xs tabular-nums">
            <thead className="border-b border-slate-800 bg-slate-950/70 text-slate-400">
              <tr>
                <th className="px-4 py-3 text-left font-semibold">Emisora</th>
                <th className="px-3 py-3 font-semibold">Precio Ant → Act</th>
                <th className="px-3 py-3 font-semibold">Δ Precio</th>
                <th className="px-3 py-3 font-semibold">Δ Rend. Anual</th>
                <th className="px-3 py-3 font-semibold">Δ Rend. Mensual</th>
                <th className="px-3 py-3 font-semibold">Δ Vol. Anual</th>
                <th className="px-3 py-3 font-semibold">Ratio Anual Act.</th>
                <th className="px-3 py-3 font-semibold">Δ Ratio Anual</th>
                <th className="px-3 py-3 font-semibold">Señal (Ant → Act)</th>
                <th className="px-4 py-3 font-semibold">Evolución</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {(comparison?.rows ?? []).map((r) => (
                <tr
                  key={r.symbol}
                  onClick={() => setSelectedSymbol(r.symbol)}
                  className={`cursor-pointer transition hover:bg-slate-800/40 ${
                    selectedSymbol === r.symbol ? "bg-indigo-500/10" : ""
                  }`}
                >
                  <td className="px-4 py-3 text-left">
                    <div className="font-bold text-white">{r.symbol}</div>
                    <div className="max-w-[160px] truncate text-[11px] text-slate-400">
                      {r.name}
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 text-slate-300">
                    {fmtPrice(r.prev_close, r.currency)} →{" "}
                    <span className="font-semibold text-white">
                      {fmtPrice(r.curr_close, r.currency)}
                    </span>
                  </td>
                  <td
                    className={`whitespace-nowrap px-3 py-3 font-semibold ${
                      (r.price_change_pct ?? 0) >= 0
                        ? "text-emerald-400"
                        : "text-rose-400"
                    }`}
                  >
                    {fmtSignedPct(r.price_change_pct)}
                  </td>
                  <td
                    className={`whitespace-nowrap px-3 py-3 ${
                      (r.delta_annual_return ?? 0) >= 0
                        ? "text-emerald-400"
                        : "text-rose-400"
                    }`}
                  >
                    {fmtSignedPP(r.delta_annual_return)}
                  </td>
                  <td
                    className={`whitespace-nowrap px-3 py-3 ${
                      (r.delta_monthly_return ?? 0) >= 0
                        ? "text-emerald-400"
                        : "text-rose-400"
                    }`}
                  >
                    {fmtSignedPP(r.delta_monthly_return)}
                  </td>
                  <td
                    className={`whitespace-nowrap px-3 py-3 ${
                      (r.delta_annual_volatility ?? 0) <= 0
                        ? "text-emerald-400"
                        : "text-amber-400"
                    }`}
                  >
                    {fmtSignedPP(r.delta_annual_volatility)}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 font-semibold text-white">
                    {fmtPct(r.curr_annual_ratio)}
                  </td>
                  <td
                    className={`whitespace-nowrap px-3 py-3 font-bold ${
                      (r.delta_annual_ratio ?? 0) >= 0
                        ? "text-emerald-300"
                        : "text-rose-300"
                    }`}
                  >
                    {fmtSignedPP(r.delta_annual_ratio)}
                  </td>
                  <td className="whitespace-nowrap px-3 py-3">
                    <span className="text-[11px] text-slate-500">
                      {r.prev_signal ? `${r.prev_signal.replace("_", " ")} → ` : ""}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        signalStyle(r.curr_signal).badgeClass
                      }`}
                    >
                      {signalStyle(r.curr_signal).label}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${trendStyle(
                        r.trend
                      )}`}
                    >
                      {r.trend}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
