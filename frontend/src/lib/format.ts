export function fmtPct(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${(value * 100).toFixed(digits)}%`;
}

export function fmtSignedPct(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const pct = value * 100;
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(digits)}%`;
}

export function fmtSignedPP(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const pp = value * 100;
  const sign = pp > 0 ? "+" : "";
  return `${sign}${pp.toFixed(digits)} pp`;
}

export function fmtPrice(
  value: number | null | undefined,
  currency = "USD"
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const prefix = currency === "MXN" ? "MX$" : "$";
  return `${prefix}${value.toLocaleString("es-MX", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function fmtNumber(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return value.toFixed(digits);
}

export function signalStyle(signal: string): {
  label: string;
  badgeClass: string;
  dotColor: string;
} {
  switch (signal) {
    case "COMPRA":
      return {
        label: "COMPRA",
        badgeClass: "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30",
        dotColor: "#10b981",
      };
    case "MANTENER":
      return {
        label: "MANTENER",
        badgeClass: "bg-sky-500/15 text-sky-300 border border-sky-500/30",
        dotColor: "#38bdf8",
      };
    case "VENTA":
      return {
        label: "VENTA",
        badgeClass: "bg-amber-500/15 text-amber-300 border border-amber-500/30",
        dotColor: "#f59e0b",
      };
    case "INVESTIGAR_OTRA":
      return {
        label: "INVESTIGAR OTRA",
        badgeClass: "bg-rose-500/15 text-rose-300 border border-rose-500/30",
        dotColor: "#f43f5e",
      };
    default:
      return {
        label: signal,
        badgeClass: "bg-slate-700/60 text-slate-200 border border-slate-600",
        dotColor: "#94a3b8",
      };
  }
}

export function trendStyle(trend: string): string {
  switch (trend) {
    case "MEJORA":
      return "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30";
    case "DETERIORO":
      return "bg-rose-500/15 text-rose-300 border border-rose-500/30";
    case "ESTABLE":
      return "bg-slate-700/60 text-slate-300 border border-slate-600";
    default:
      return "bg-indigo-500/15 text-indigo-300 border border-indigo-500/30";
  }
}
