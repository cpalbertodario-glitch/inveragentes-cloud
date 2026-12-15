"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Bot,
  Briefcase,
  FileSpreadsheet,
  History,
  RefreshCw,
  Table2,
  TrendingUp,
} from "lucide-react";

import {
  AgentLog,
  api,
  SnapshotDetail,
  SnapshotSummary,
  SystemStatus,
  TickerItem,
} from "@/lib/api";
import { AgentsCenterTab } from "@/components/AgentsCenterTab";
import { EvolutionTab } from "@/components/EvolutionTab";
import { MetricsDashboard } from "@/components/MetricsDashboard";
import { PortfolioManagerModal } from "@/components/PortfolioManagerModal";
import { PricesAndLogsTab } from "@/components/PricesAndLogsTab";

type TabId = "metrics" | "tables" | "evolution" | "agents";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<TabId>("metrics");
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [snapshot, setSnapshot] = useState<SnapshotDetail | null>(null);
  const [snapshots, setSnapshots] = useState<SnapshotSummary[]>([]);
  const [tickers, setTickers] = useState<TickerItem[]>([]);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [running, setRunning] = useState(false);
  const [portfolioOpen, setPortfolioOpen] = useState(false);
  const [refreshTick, setRefreshTick] = useState(0);
  const [apiError, setApiError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      setApiError(null);
      const [st, latest, snaps, tks, lg] = await Promise.all([
        api.getStatus(),
        api.getLatestSnapshot(),
        api.getSnapshots(),
        api.getTickers(),
        api.getLogs(50),
      ]);
      setStatus(st);
      setSnapshot(latest);
      setSnapshots(snaps);
      setTickers(tks);
      setLogs(lg);
      setRefreshTick((n) => n + 1);
    } catch (err) {
      setApiError(
        err instanceof Error
          ? err.message
          : "No se pudo conectar con el servidor backend."
      );
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleQuickRun = async () => {
    setRunning(true);
    try {
      await api.runPipeline({
        start_date: status?.default_start_date ?? "2025-04-01",
        end_date: status?.default_end_date ?? "2026-12-01",
        annual_rf: status?.annual_rf ?? 0.15,
        monthly_rf: status?.monthly_rf ?? 0.02,
        refresh_prices: true,
      });
      await loadAll();
    } catch (err) {
      setApiError(
        err instanceof Error ? err.message : "Error ejecutando los agentes"
      );
    } finally {
      setRunning(false);
    }
  };

  const tabs: { id: TabId; label: string; icon: React.ReactNode }[] = [
    {
      id: "metrics",
      label: "Métricas y Señales",
      icon: <TrendingUp className="h-4 w-4" />,
    },
    {
      id: "tables",
      label: "Precios y Logaritmos",
      icon: <Table2 className="h-4 w-4" />,
    },
    {
      id: "evolution",
      label: "Evolución Quincenal",
      icon: <History className="h-4 w-4" />,
    },
    {
      id: "agents",
      label: "Centro de Agentes",
      icon: <Bot className="h-4 w-4" />,
    },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-emerald-500 text-white shadow-lg shadow-indigo-500/20">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white">
                InverAgentes Cloud
              </h1>
              <p className="text-[11px] text-slate-400">
                Análisis Bursátil Multi-Agente · {tickers.length} emisoras ·
                Seguimiento Quincenal
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setPortfolioOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <Briefcase className="h-3.5 w-3.5 text-indigo-400" />
              Emisoras ({tickers.length})
            </button>

            <a
              href={api.excelDownloadUrl(snapshot?.id)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs font-medium text-emerald-300 hover:bg-emerald-500/20"
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              Exportar Excel
            </a>

            <button
              onClick={handleQuickRun}
              disabled={running}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:bg-indigo-500 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`}
              />
              {running ? "Agentes ejecutando..." : "Actualizar con Agentes"}
            </button>
          </div>
        </div>

        {/* Navegación por pestañas */}
        <div className="mx-auto max-w-[1600px] px-4 sm:px-6">
          <nav className="flex gap-1 overflow-x-auto pb-0">
            {tabs.map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`inline-flex items-center gap-2 whitespace-nowrap border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
                  activeTab === t.id
                    ? "border-indigo-500 text-white"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                {t.icon}
                {t.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Contenido principal */}
      <main className="mx-auto max-w-[1600px] px-4 py-6 sm:px-6">
        {apiError && (
          <div className="mb-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
            <strong>Error de conexión con la API:</strong> {apiError}. Verifica que el
            servicio backend FastAPI esté activo (en el plan gratuito de Render puede tardar
            ~30 segundos en despertar la primera vez).
          </div>
        )}

        {activeTab === "metrics" && (
          <MetricsDashboard
            snapshot={snapshot}
            onRunInitial={handleQuickRun}
            running={running}
          />
        )}

        {activeTab === "tables" && (
          <PricesAndLogsTab
            defaultStart={status?.default_start_date ?? "2025-04-01"}
            defaultEnd={status?.default_end_date ?? "2026-12-01"}
            refreshTrigger={refreshTick}
          />
        )}

        {activeTab === "evolution" && (
          <EvolutionTab snapshots={snapshots} onDataUpdated={loadAll} />
        )}

        {activeTab === "agents" && (
          <AgentsCenterTab
            status={status}
            logs={logs}
            onPipelineComplete={loadAll}
          />
        )}
      </main>

      <PortfolioManagerModal
        open={portfolioOpen}
        onClose={() => setPortfolioOpen(false)}
        tickers={tickers}
        onUpdated={loadAll}
      />
    </div>
  );
}
