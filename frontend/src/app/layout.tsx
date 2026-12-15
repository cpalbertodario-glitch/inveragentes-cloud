import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "InverAgentes Cloud — Análisis Bursátil Multi-Agente",
  description:
    "Plataforma en la nube impulsada por agentes para seguimiento bursátil quincenal, rendimientos logarítmicos, volatilidad, ratios, curtosis, asimetría y señales de inversión.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es" className="dark">
      <body className="min-h-screen bg-slate-950 text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
