"use client";

import React, { useMemo, useState } from "react";
import {
  AlertTriangle,
  ArrowUpDown,
  Bot,
  ChevronDown,
  ChevronUp,
  Search,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import {
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

import { MetricRow, SnapshotDetail } from "@/lib/api";
import {
  fmtNumber,
  fmtPct,
  fmtPrice,
  fmtSignedPct,
  signalStyle,
} from "@/lib/format";

type SortKey =
  | "symbol"
  | "annual_return"
  | "monthly_return"
  | "annual_volatility"
  | "monthly_volatility"
  | "annual_ratio"
  | "monthly_ratio"
  | "kurtosis"
  | "skewness"
  | "score";

interface Props {
  snapshot: SnapshotDetail | null;
  onRunInitial: () => void;
  running: boolean;
}

export function MetricsDashboard({ snapshot, onRunInitial, running }: Props) {
  const [search, setSearch] = useState("");
  const [signalFilter, setSignalFilter] = useState<string>("ALL");
  const [sortKey, setSortKey] = useState<SortKey>("annual_ratio");
  const [sortDesc, setSortDesc] = useState(true);
  const [expandedSymbol, setExpandedSymbol] = useState<string | null>(null);

  const metrics = snapshot?.metrics ?? [];

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return metrics
      .filter((m) => {
        if (signalFilter !== "ALL" && m.signal !== signalFilter) return false;
        if (!q) return true;
        return (
          m.symbol.toLowerCase().includes(q) ||
          m.name.toLowerCase().includes(q) ||
          m.sector.toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        if (sortKey === "symbol") {
          return sortDesc
            ? b.symbol.localeCompare(a.symbol)
            : a.symbol.localeCompare(b.symbol);
        }
        const av = a[sortKey] ?? -999999;
        const bv = b[sortKey] ?? -999999;
        return sortDesc ? Number(bv) - Number(av) : Number(av) - Number(bv);
      });
  }, [metrics, search, signalFilter, sortKey, sortDesc]);

  const scatterData = useMemo(() => {
    return metrics
      .filter(
        (m) => m.annual_volatility !== null && m.annual_return !== null
      )
      .map((m) => ({
        symbol: m.symbol,
        name: m.name,
        volPct: Number(((m.annual_volatility ?? 0) * 100).toFixed(2)),
        retPct: Number(((m.annual_return ?? 0) * 100).toFixed(2)),
        ratioPct: Number(((m.annual_ratio ?? 0) * 100).toFixed(2)),
        signal: m.signal,
        color: signalStyle(m.signal).dotColor,
      }));
  }, [metrics]);

  if (!snapshot) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-10 text-center">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-500/15 text-indigo-400">
          <Bot className="h-7 w-7" />
        </div>
        <h2 className="text-xl font-semibold text-white">
          Aún no hay un corte cuantitativo calculado
        </h2>
        <p className="mx-auto mt-2 max-w-xl text-sm text-slate-400">
          Tus 17 acciones de EE.UU. y la BMV ya están registradas. Ejecuta el
          sistema multi-agente para descargar los precios de cierre desde el{" "}
          <span className="text-slate-200 font-medium">01 de abril de 2025</span>{" "}
          hasta el{" "}
          <span className="text-slate-200 font-medium">01 de diciembre de 2026</span>,
          calcular logaritmos y generar todas las métricas.
        </p>
        <button
          onClick={onRunInitial}
          disabled={running}
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-lg shadow-indigo-500/20 transition hover:bg-indigo-500 disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {running
            ? "Agentes descargando y calculando..."
            : "Ejecutar Agentes (Análisis Inicial)"}
        </button>
      </div>
    );
  }

  const compras = metrics.filter((m) => m.signal === "COMPRA").length;
  const alertas = metrics.filter(
    (m) => m.signal === "VENTA" || m.signal === "INVESTIGAR_OTRA"
  ).length;
  const bestRatio = [...metrics]
    .filter((m) => m.annual_ratio !== null)
    .sort((a, b) => (b.annual_ratio ?? -99) - (a.annual_ratio ?? -99))[0];

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDesc(!sortDesc);
    } else {
      setSortKey(key);
      setSortDesc(true);
    }
  };

  const SortTh = ({
    label,
    colKey,
    sub,
  }: {
    label: string;
    colKey: SortKey;
    sub?: string;
  }) => (
    <th
      onClick={() => handleSort(colKey)}
      className="cursor-pointer select-none whitespace-nowrap px-3 py-3 text-right text-xs font-semibold uppercase tracking-wider text-slate-400 hover:text-white"
    >
      <div className="inline-flex items-center justify-end gap-1">
        <span>{label}</span>
        <ArrowUpDown className="h-3 w-3 opacity-60" />
      </div>
      {sub && <div className="text-[10px] font-normal normal-case text-slate-500">{sub}</div>}
    </th>
  );

  return (
    <div className="space-y-6">
      {/* KPIs superiores */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
            Corte Analizado
          </div>
          <div className="mt-1.5 text-xl font-bold text-white tabular-nums">
            {snapshot.as_of_date}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            {snapshot.label} · {metrics.length} empresas
          </div>
        </div>

        <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/5 p-4">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wider text-emerald-400">
            <span>Oportunidades COMPRA</span>
            <TrendingUp className="h-4 w-4" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-emerald-300 tabular-nums">
            {compras}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Superan tasa objetivo ({fmtPct(snapshot.annual_rf, 0)} anual /{" "}
            {fmtPct(snapshot.monthly_rf, 0)} mens.)
          </div>
        </div>

        <div className="rounded-2xl border border-rose-500/20 bg-rose-500/5 p-4">
          <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wider text-rose-400">
            <span>Venta / Investigar Otra</span>
            <AlertTriangle className="h-4 w-4" />
          </div>
          <div className="mt-1.5 text-2xl font-bold text-rose-300 tabular-nums">
            {alertas}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Candidatas a revisión o reemplazo
          </div>
        </div>

        <div className="rounded-2xl border border-indigo-500/20 bg-indigo-500/5 p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-indigo-300">
            Mejor Ratio Anual
          </div>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white">
              {bestRatio?.symbol ?? "—"}
            </span>
            <span className="text-sm font-semibold text-emerald-400 tabular-nums">
              {fmtPct(bestRatio?.annual_ratio)}
            </span>
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Rend. anual {fmtSignedPct(bestRatio?.annual_return)} · Vol{" "}
            {fmtPct(bestRatio?.annual_volatility)}
          </div>
        </div>
      </div>

      {/* Diagnóstico IA + Gráfica Riesgo-Rendimiento */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-indigo-400" />
              <h3 className="text-sm font-semibold text-white">
                Diagnóstico del Agente Analista
              </h3>
            </div>
            <span className="rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2.5 py-0.5 text-[11px] font-medium text-indigo-300">
              {snapshot.ai_provider}
            </span>
          </div>
          <div className="whitespace-pre-line text-sm leading-relaxed text-slate-300">
            {snapshot.portfolio_summary_ai ||
              "Ejecuta el sistema multi-agente para generar el diagnóstico ejecutivo."}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-7">
          <div className="mb-2 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Mapa Riesgo vs. Rendimiento Anual (252 días)
              </h3>
              <p className="text-xs text-slate-400">
                Línea punteada = tasa anual objetivo ({fmtPct(snapshot.annual_rf, 0)}).
                Arriba a la izquierda = mayor rendimiento con menor volatilidad.
              </p>
            </div>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 14, right: 20, bottom: 12, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  type="number"
                  dataKey="volPct"
                  name="Volatilidad Anual"
                  unit="%"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  stroke="#334155"
                />
                <YAxis
                  type="number"
                  dataKey="retPct"
                  name="Rendimiento Anual"
                  unit="%"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  stroke="#334155"
                />
                <ZAxis range={[90, 90]} />
                <ReferenceLine
                  y={Number((snapshot.annual_rf * 100).toFixed(1))}
                  stroke="#818cf8"
                  strokeDasharray="5 5"
                  label={{
                    value: `Tasa ${(snapshot.annual_rf * 100).toFixed(0)}%`,
                    fill: "#a5b4fc",
                    fontSize: 11,
                    position: "insideTopRight",
                  }}
                />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const p = payload[0].payload;
                    return (
                      <div className="rounded-xl border border-slate-700 bg-slate-950/95 px-3 py-2 text-xs shadow-xl">
                        <div className="font-bold text-white">
                          {p.symbol}{" "}
                          <span className="font-normal text-slate-400">
                            · {p.name}
                          </span>
                        </div>
                        <div className="mt-1 space-y-0.5 tabular-nums text-slate-300">
                          <div>Rend. Anual: {p.retPct}%</div>
                          <div>Volatilidad Anual: {p.volPct}%</div>
                          <div>Ratio Anual: {p.ratioPct}%</div>
                          <div>Señal: {p.signal}</div>
                        </div>
                      </div>
                    );
                  }}
                />
                <Scatter data={scatterData} name="Empresas">
                  {scatterData.map((entry) => (
                    <Cell key={entry.symbol} fill={entry.color} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Filtros de tabla */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70">
        <div className="flex flex-col gap-3 border-b border-slate-800 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-base font-semibold text-white">
              Tabla Completa de Métricas Cuantitativas
            </h3>
            <p className="text-xs text-slate-400">
              Haz clic en cualquier fila para ver el análisis detallado del Agente Analista.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Buscar ticker o empresa..."
                className="w-52 rounded-xl border border-slate-700 bg-slate-950 py-2 pl-9 pr-3 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </div>
            {(["ALL", "COMPRA", "MANTENER", "VENTA", "INVESTIGAR_OTRA"] as const).map(
              (sig) => (
                <button
                  key={sig}
                  onClick={() => setSignalFilter(sig)}
                  className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                    signalFilter === sig
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-800/80 text-slate-300 hover:bg-slate-700"
                  }`}
                >
                  {sig === "ALL" ? "Todas" : sig.replace("_", " ")}
                </button>
              )
            )}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/70">
              <tr>
                <th
                  onClick={() => handleSort("symbol")}
                  className="sticky left-0 z-10 cursor-pointer bg-slate-950 px-4 py-3 text-xs font-semibold uppercase tracking-wider text-slate-400 hover:text-white"
                >
                  Emisora
                </th>
                <th className="whitespace-nowrap px-3 py-3 text-right text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Último Cierre
                </th>
                <SortTh label="Rend. Anual" sub="252 logs" colKey="annual_return" />
                <SortTh label="Rend. Mensual" sub="22 logs" colKey="monthly_return" />
                <SortTh label="Vol. Anual" sub="252 logs" colKey="annual_volatility" />
                <SortTh label="Vol. Mensual" sub="22 logs" colKey="monthly_volatility" />
                <SortTh
                  label="Ratio Anual"
                  sub={`rf ${fmtPct(snapshot.annual_rf, 0)}`}
                  colKey="annual_ratio"
                />
                <SortTh
                  label="Ratio Mensual"
                  sub={`rf ${fmtPct(snapshot.monthly_rf, 0)}`}
                  colKey="monthly_ratio"
                />
                <th className="whitespace-nowrap px-3 py-3 text-right text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Mínimo 252d
                  <div className="text-[10px] font-normal normal-case text-slate-500">
                    Valor y Fecha
                  </div>
                </th>
                <th className="whitespace-nowrap px-3 py-3 text-right text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Máximo 252d
                  <div className="text-[10px] font-normal normal-case text-slate-500">
                    Valor y Fecha
                  </div>
                </th>
                <SortTh label="Curtosis" sub="Excel 252" colKey="kurtosis" />
                <SortTh label="Asimetría" sub="Excel 252" colKey="skewness" />
                <SortTh label="Señal IA" sub="Puntaje" colKey="score" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {filtered.map((m: MetricRow) => {
                const st = signalStyle(m.signal);
                const isOpen = expandedSymbol === m.symbol;
                return (
                  <React.Fragment key={m.symbol}>
                    <tr
                      onClick={() =>
                        setExpandedSymbol(isOpen ? null : m.symbol)
                      }
                      className="cursor-pointer transition hover:bg-slate-800/40"
                    >
                      <td className="sticky left-0 z-10 bg-slate-900/95 px-4 py-3">
                        <div className="flex items-center gap-2">
                          {isOpen ? (
                            <ChevronUp className="h-3.5 w-3.5 text-slate-400" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                          )}
                          <div>
                            <div className="flex items-center gap-1.5 font-bold text-white">
                              <span>{m.symbol}</span>
                              <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-normal text-slate-400">
                                {m.market}
                              </span>
                            </div>
                            <div className="max-w-[170px] truncate text-[11px] text-slate-400">
                              {m.name}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums">
                        <div className="font-semibold text-white">
                          {fmtPrice(m.last_close_price, m.currency)}
                        </div>
                        <div className="text-[10px] text-slate-500">
                          {m.last_close_date ?? "—"}
                        </div>
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right font-semibold tabular-nums ${
                          (m.annual_return ?? 0) >= snapshot.annual_rf
                            ? "text-emerald-400"
                            : (m.annual_return ?? 0) >= 0
                            ? "text-slate-200"
                            : "text-rose-400"
                        }`}
                      >
                        {fmtSignedPct(m.annual_return)}
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right font-semibold tabular-nums ${
                          (m.monthly_return ?? 0) >= snapshot.monthly_rf
                            ? "text-emerald-400"
                            : (m.monthly_return ?? 0) >= 0
                            ? "text-slate-200"
                            : "text-rose-400"
                        }`}
                      >
                        {fmtSignedPct(m.monthly_return)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums text-slate-300">
                        {fmtPct(m.annual_volatility)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums text-slate-300">
                        {fmtPct(m.monthly_volatility)}
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right font-bold tabular-nums ${
                          (m.annual_ratio ?? 0) > 0
                            ? "text-emerald-300"
                            : "text-rose-300"
                        }`}
                      >
                        {fmtPct(m.annual_ratio)}
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right font-bold tabular-nums ${
                          (m.monthly_ratio ?? 0) > 0
                            ? "text-emerald-300"
                            : "text-rose-300"
                        }`}
                      >
                        {fmtPct(m.monthly_ratio)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums">
                        <div className="text-slate-200">
                          {fmtPrice(m.min_price_252, m.currency)}
                        </div>
                        <div className="text-[10px] text-slate-500">
                          {m.min_date_252 ?? "—"}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right tabular-nums">
                        <div className="text-slate-200">
                          {fmtPrice(m.max_price_252, m.currency)}
                        </div>
                        <div className="text-[10px] text-slate-500">
                          {m.max_date_252 ?? "—"}
                        </div>
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right tabular-nums ${
                          (m.kurtosis ?? 0) > 4
                            ? "font-semibold text-amber-300"
                            : "text-slate-300"
                        }`}
                      >
                        {fmtNumber(m.kurtosis, 3)}
                      </td>
                      <td
                        className={`whitespace-nowrap px-3 py-3 text-right tabular-nums ${
                          (m.skewness ?? 0) < -0.5
                            ? "text-rose-300"
                            : (m.skewness ?? 0) > 0.3
                            ? "text-emerald-300"
                            : "text-slate-300"
                        }`}
                      >
                        {fmtNumber(m.skewness, 3)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">
                        <span
                          className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${st.badgeClass}`}
                        >
                          {st.label}
                        </span>
                        <div className="mt-0.5 text-[10px] tabular-nums text-slate-500">
                          Score {m.score.toFixed(0)}/100
                        </div>
                      </td>
                    </tr>
                    {isOpen && (
                      <tr className="bg-slate-950/80">
                        <td colSpan={13} className="px-6 py-4">
                          <div className="flex flex-col gap-2 text-xs text-slate-300 sm:flex-row sm:items-center sm:justify-between">
                            <div>
                              <span className="font-semibold text-indigo-300">
                                Análisis de {m.symbol} ({m.exchange} · Yahoo:{" "}
                                {m.yf_symbol}):
                              </span>{" "}
                              {m.analyst_comment}
                            </div>
                            <div className="flex shrink-0 gap-4 tabular-nums text-[11px] text-slate-400">
                              <span>
                                Obs: {m.n_obs_annual}d / {m.n_obs_monthly}d
                              </span>
                              <span>
                                Desde Máx 252d: {fmtSignedPct(m.pct_from_max, 1)}
                              </span>
                              <span>
                                Sobre Mín 252d: {fmtSignedPct(m.pct_from_min, 1)}
                              </span>
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
