"use client";

import React, { useState } from "react";
import {
  Bot,
  CheckCircle2,
  Clock,
  Cpu,
  Play,
  RefreshCw,
  ShieldCheck,
  Terminal,
  AlertTriangle,
  XCircle,
} from "lucide-react";

import { AgentLog, api, SystemStatus } from "@/lib/api";

interface Props {
  status: SystemStatus | null;
  logs: AgentLog[];
  onPipelineComplete: () => void;
}

export function AgentsCenterTab({ status, logs, onPipelineComplete }: Props) {
  const [startDate, setStartDate] = useState(
    status?.default_start_date ?? "2025-04-01"
  );
  const [endDate, setEndDate] = useState(
    status?.default_end_date ?? "2026-12-01"
  );
  const [annualRfPct, setAnnualRfPct] = useState(
    String(((status?.annual_rf ?? 0.15) * 100).toFixed(1))
  );
  const [monthlyRfPct, setMonthlyRfPct] = useState(
    String(((status?.monthly_rf ?? 0.02) * 100).toFixed(1))
  );
  const [label, setLabel] = useState("");
  const [refreshPrices, setRefreshPrices] = useState(true);
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setErrorMsg(null);
    try {
      await api.runPipeline({
        start_date: startDate,
        end_date: endDate,
        annual_rf: Number(annualRfPct) / 100,
        monthly_rf: Number(monthlyRfPct) / 100,
        label: label.trim() || undefined,
        refresh_prices: refreshPrices,
      });
      setLabel("");
      onPipelineComplete();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error ejecutando agentes");
    } finally {
      setRunning(false);
    }
  };

  const statusIcon = (s: string) => {
    switch (s) {
      case "success":
        return <CheckCircle2 className="h-4 w-4 text-emerald-400" />;
      case "warning":
        return <AlertTriangle className="h-4 w-4 text-amber-400" />;
      case "error":
        return <XCircle className="h-4 w-4 text-rose-400" />;
      default:
        return <RefreshCw className="h-4 w-4 animate-spin text-indigo-400" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Tarjetas de los 4 Agentes */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        {(status?.agents ?? []).map((ag) => (
          <div
            key={ag.name}
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4"
          >
            <div className="flex items-center gap-2 text-indigo-400">
              <Bot className="h-5 w-5" />
              <h4 className="text-sm font-semibold text-white">{ag.name}</h4>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-400">
              {ag.role}
            </p>
          </div>
        ))}
      </div>

      {/* Formulario de ejecución personalizada + Estado del programador quincenal */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <form
          onSubmit={handleRun}
          className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-7"
        >
          <div className="flex items-center gap-2">
            <Cpu className="h-5 w-5 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">
              Ejecutar Orquestador Multi-Agente (Nuevo Corte)
            </h3>
          </div>
          <p className="text-xs text-slate-400">
            Al ejecutar, se crea un nuevo corte histórico y se preservan todos los cortes
            anteriores para medir la evolución de tus empresas cada 15 días.
          </p>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-slate-400">
                Fecha inicio histórico
              </label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">
                Fecha de corte (cierre)
              </label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">
                Tasa Anual Ratio (%)
              </label>
              <input
                type="number"
                step="0.1"
                value={annualRfPct}
                onChange={(e) => setAnnualRfPct(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">
                Tasa Mensual Ratio (%)
              </label>
              <input
                type="number"
                step="0.1"
                value={monthlyRfPct}
                onChange={(e) => setMonthlyRfPct(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-400">
              Etiqueta opcional del corte
            </label>
            <input
              type="text"
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              placeholder="Ej. Revisión Quincenal Diciembre 2026"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white placeholder-slate-500"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={refreshPrices}
              onChange={(e) => setRefreshPrices(e.target.checked)}
              className="rounded border-slate-700 bg-slate-950 text-indigo-600"
            />
            Descargar precios actualizados desde Yahoo Finance antes de calcular
          </label>

          {errorMsg && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
              {errorMsg}
            </div>
          )}

          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {running
              ? "Agentes trabajando..."
              : "Lanzar Pipeline Multi-Agente"}
          </button>
        </form>

        <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-5">
          <div className="flex items-center gap-2">
            <Clock className="h-5 w-5 text-emerald-400" />
            <h3 className="text-sm font-semibold text-white">
              Automatización Quincenal en la Nube
            </h3>
          </div>
          <div className="space-y-3 text-xs text-slate-300">
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-slate-400">Frecuencia configurada</div>
              <div className="mt-0.5 font-semibold text-white">
                Cada {status?.biweekly_interval_days ?? 15} días automáticamente
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-slate-400">Motor de Inteligencia Analítica</div>
              <div className="mt-0.5 font-semibold text-indigo-300">
                {status?.ai_mode ?? "Motor Cuantitativo Local"}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-slate-400">Próxima ejecución interna</div>
              <div className="mt-0.5 font-mono text-[11px] text-emerald-300">
                {status?.next_scheduled_run
                  ? new Date(status.next_scheduled_run).toLocaleString("es-MX")
                  : "Programador desactivado (usar webhook cloud)"}
              </div>
            </div>
            <div className="flex items-start gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-[11px] text-slate-300">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
              <div>
                Incluye webhook seguro{" "}
                <code className="text-emerald-300">
                  POST /api/agents/run-scheduled
                </code>{" "}
                y workflow de GitHub Actions listo para ejecutarse cada 15 días
                en la nube aunque el servidor esté en plan gratuito.
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bitácora de Agentes */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70">
        <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-4">
          <Terminal className="h-4 w-4 text-indigo-400" />
          <h3 className="text-sm font-semibold text-white">
            Bitácora de Actividad Multi-Agente
          </h3>
        </div>
        <div className="max-h-96 divide-y divide-slate-800/70 overflow-y-auto">
          {logs.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-500">
              Todavía no hay registros de ejecución de agentes.
            </div>
          ) : (
            logs.map((log) => (
              <div key={log.id} className="flex items-start gap-3 px-5 py-3 text-xs">
                <div className="mt-0.5">{statusIcon(log.status)}</div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-white">
                      {log.agent_name}
                    </span>
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                      run:{log.run_id}
                    </span>
                    <span className="text-[11px] text-slate-500">
                      {new Date(log.created_at).toLocaleString("es-MX")}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-300">{log.message}</p>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
