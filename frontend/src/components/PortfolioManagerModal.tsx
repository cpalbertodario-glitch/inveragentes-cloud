"use client";

import React, { useState } from "react";
import { Plus, Trash2, X } from "lucide-react";

import { api, TickerItem } from "@/lib/api";

interface Props {
  open: boolean;
  onClose: () => void;
  tickers: TickerItem[];
  onUpdated: () => void;
}

export function PortfolioManagerModal({
  open,
  onClose,
  tickers,
  onUpdated,
}: Props) {
  const [symbol, setSymbol] = useState("");
  const [name, setName] = useState("");
  const [exchange, setExchange] = useState("XNAS:");
  const [yfSymbol, setYfSymbol] = useState("");
  const [market, setMarket] = useState("US");
  const [currency, setCurrency] = useState("USD");
  const [sector, setSector] = useState("Tecnología");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  if (!open) return null;

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    try {
      const sym = symbol.trim().toUpperCase();
      await api.addTicker({
        symbol: sym,
        name: name.trim() || sym,
        exchange: exchange.trim() || `${market}:${sym}`,
        yf_symbol: (yfSymbol.trim() || sym).toUpperCase(),
        yf_fallbacks: "",
        market,
        currency,
        sector: sector.trim() || "General",
      });
      setSymbol("");
      setName("");
      setYfSymbol("");
      onUpdated();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "No se pudo agregar");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    await api.deleteTicker(id);
    onUpdated();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <div>
            <h3 className="text-base font-semibold text-white">
              Gestionar Empresas en Seguimiento ({tickers.length})
            </h3>
            <p className="text-xs text-slate-400">
              Agrega nuevas empresas para investigar o desactiva las que ya vendiste.
              Para BMV (México), agrega <code className="text-indigo-300">.MX</code> en el símbolo Yahoo.
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form
          onSubmit={handleAdd}
          className="grid grid-cols-1 gap-3 border-b border-slate-800 bg-slate-950/60 p-5 sm:grid-cols-6"
        >
          <input
            value={symbol}
            onChange={(e) => {
              setSymbol(e.target.value);
              if (!yfSymbol) setYfSymbol(e.target.value);
            }}
            placeholder="Ticker (ej. NVDA)"
            required
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-1"
          />
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Nombre de la empresa"
            required
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-2"
          />
          <input
            value={yfSymbol}
            onChange={(e) => setYfSymbol(e.target.value)}
            placeholder="Yahoo (ej. NVDA o BIMBOA.MX)"
            required
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-2"
          />
          <select
            value={market}
            onChange={(e) => {
              setMarket(e.target.value);
              setCurrency(e.target.value === "MX" ? "MXN" : "USD");
              setExchange(e.target.value === "MX" ? "XMEX:" : "XNYS:");
            }}
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-1"
          >
            <option value="US">EE.UU. (USD)</option>
            <option value="MX">BMV (MXN)</option>
          </select>

          <input
            value={exchange}
            onChange={(e) => setExchange(e.target.value)}
            placeholder="Bolsa (ej. XNAS:NVDA)"
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-2"
          />
          <input
            value={sector}
            onChange={(e) => setSector(e.target.value)}
            placeholder="Sector"
            className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white sm:col-span-2"
          />
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50 sm:col-span-2"
          >
            <Plus className="h-4 w-4" />
            {saving ? "Agregando..." : "Agregar Empresa"}
          </button>
          {err && (
            <div className="text-xs text-rose-400 sm:col-span-6">{err}</div>
          )}
        </form>

        <div className="flex-1 overflow-y-auto p-5">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {tickers.map((t) => (
              <div
                key={t.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5 text-xs"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 font-bold text-white">
                    <span>{t.symbol}</span>
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-normal text-slate-400">
                      {t.yf_symbol} · {t.currency}
                    </span>
                  </div>
                  <div className="truncate text-[11px] text-slate-400">
                    {t.name} ({t.exchange})
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(t.id)}
                  title="Desactivar emisora"
                  className="ml-2 rounded-lg p-1.5 text-slate-500 hover:bg-rose-500/10 hover:text-rose-400"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
