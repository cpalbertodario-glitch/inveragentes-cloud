# InverAgentes Cloud — Plataforma Multi-Agente de Análisis Bursátil

Aplicación web en la nube impulsada por un **sistema multi-agente** diseñada para inversionistas que monitorean una cartera de empresas cada **15 días**, automatizando la extracción de cierres diarios, el cálculo de rendimientos logarítmicos, métricas cuantitativas de riesgo/rendimiento, conservación de cortes históricos quincenales y diagnóstico de compra, venta o reemplazo.

---

## Emisoras precargadas (17 empresas: EE.UU. y BMV México)

| Ticker | Empresa | Bolsa | Símbolo Yahoo Finance | Moneda |
|---|---|---|---|---|
| `TM` | TOYOTA MOTOR CORPORATION | XNYS:TM | `TM` | USD |
| `RIVN` | RIVIAN AUTOMOTIVE, INC. | XNAS:RIVN | `RIVN` | USD |
| `RACE` | Ferrari N.V. | XNYS:RACE | `RACE` | USD |
| `BBVA` | Banco Bilbao Vizcaya Argentaria, S.A. | XMEX:BBVA* | `BBVA.MX` | MXN |
| `BBAJIOO` | Banco del Bajío S.A. | XMEX:BBAJIOO | `BBAJIOO.MX` | MXN |
| `BLK` | BLACKROCK, INC. | XNYS:BLK | `BLK` | USD |
| `CAT` | CATERPILLAR INC. | XNYS:CAT | `CAT` | USD |
| `GMEXICOB` | Grupo México, S.A.B. de C.V. | XMEX:GMEXICOB | `GMEXICOB.MX` | MXN |
| `CEMEX` | Cemex, S.A.B. de C.V. | XMEX:CEMEXCPO | `CEMEXCPO.MX` | MXN |
| `AAPL` | APPLE INC. | XNAS:AAPL | `AAPL` | USD |
| `MSFT` | MICROSOFT CORPORATION | XNAS:MSFT | `MSFT` | USD |
| `FTNT` | FORTINET, INC. | XNAS:FTNT | `FTNT` | USD |
| `BRKR` | BRUKER CORPORATION | XNAS:BRKR | `BRKR` | USD |
| `EPD` | ENTERPRISE PRODUCTS PARTNERS UNT | XNYS:EPD | `EPD` | USD |
| `CLH` | CLEAN HARBORS, INC. | XNYS:CLH | `CLH` | USD |
| `XRAY` | DENTSPLY SIRONA INC. | XNAS:XRAY | `XRAY` | USD |
| `TBBB` | BBB FOODS INC. | XNYS:TBBB | `TBBB` | USD |

> Desde la interfaz (**Emisoras**) puedes agregar nuevas empresas para investigar o desactivar las que ya vendiste.

---

## Arquitectura Multi-Agente

1. **Agente Extractor de Mercado (`backend/app/agents/market_agent.py`)**
   - Descarga los precios de cierre diarios desde el **01 de abril de 2025** hasta el **01 de diciembre de 2026** (y fechas posteriores cada 15 días) usando Yahoo Finance (con soporte nativo `.MX` y fallbacks).
   - Almacena la tabla de precios diarios y calcula los rendimientos logarítmicos naturales `ln(P_t / P_{t-1})`, dejando vacío el primer registro de cada emisora y respetando los días festivos reales de EE.UU. vs México.

2. **Agente Cuantitativo (`backend/app/agents/quant_agent.py`)**
   - **Rendimiento Anual (%)**: promedio de los últimos **252** rendimientos logarítmicos × `252`.
   - **Rendimiento Mensual (%)**: promedio de los últimos **22** rendimientos logarítmicos × `22`.
   - **Volatilidad Anual (%)**: desviación estándar muestral (`ddof=1`) de los últimos **252** logaritmos × `√252`.
   - **Volatilidad Mensual (%)**: desviación estándar muestral (`ddof=1`) de los últimos **22** logaritmos × `√22`.
   - **Ratio Anual (%)**: `(Rendimiento Anual - 15%) / Volatilidad Anual`.
   - **Ratio Mensual (%)**: `(Rendimiento Mensual - 2%) / Volatilidad Mensual`.
   - **Mínimo y Máximo (252 cierres)**: valor y fecha exacta dentro de los últimos 252 cierres de cada emisora.
   - **Curtosis** y **Coeficiente de Asimetría**: fórmulas muestrales exactas equivalentes a `CURTOSIS` y `COEFICIENTE.ASIMETRIA` de Excel sobre los últimos 252 rendimientos logarítmicos.

3. **Agente Analista IA (`backend/app/agents/analyst_agent.py`)**
   - Clasifica cada acción en `COMPRA`, `MANTENER`, `VENTA` o `INVESTIGAR OTRA` comparando sus métricas y su evolución frente al corte quincenal previo.
   - Funciona 100% sin API keys mediante su motor cuantitativo, y si configuras `GEMINI_API_KEY` u `OPENAI_API_KEY`, enriquece el resumen ejecutivo con IA generativa.

4. **Agente Programador Quincenal (`backend/app/main.py` + `.github/workflows/biweekly-sync.yml`)**
   - Ejecuta actualizaciones automáticas cada **15 días**, guardando un **Corte Histórico (Snapshot)** inmutable para comparar la evolución en la pestaña **Evolución Quincenal**.

---

## Ejecución Local Rápida

### Opción A: Python + Node.js (sin Docker)

1. **Backend (FastAPI)**:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env
   uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend (Next.js)**:
   ```powershell
   cd frontend
   copy .env.example .env.local
   npm install
   npm run dev
   ```

3. Abre **http://localhost:3000** y haz clic en **"Ejecutar Agentes (Análisis Inicial)"**.

### Opción B: Docker Compose (PostgreSQL + Backend + Frontend)

```powershell
docker compose up --build
```

---

## Despliegue en la Nube (100% Gratis Permanente: Neon + Render + Vercel + GitHub Actions)

1. **Sube este proyecto a un repositorio en GitHub** (público o privado).
2. **Base de datos PostgreSQL gratuita permanente en [Neon.tech](https://neon.tech)** (o Supabase):
   - Crea un proyecto gratis y copia tu **Connection String** (`postgresql://...`).
3. **Backend Multi-Agente en [Render.com](https://render.com)**:
   - Clic en **New → Blueprint** y selecciona tu repositorio (usa [render.yaml](render.yaml)).
   - Pega tu `DATABASE_URL` de Neon y opcionalmente `GEMINI_API_KEY` (si quieres reportes con Gemini; si la dejas vacía funciona igual con el motor cuantitativo).
   - Copia la URL pública que te asigne Render (ej. `https://inveragentes-api.onrender.com`) y el `CRON_SECRET` generado.
4. **Frontend Web en [Vercel.com](https://vercel.com)**:
   - Clic en **Add New → Project** e importa tu repositorio de GitHub.
   - En **Root Directory** elige `frontend`.
   - En **Environment Variables** agrega:
     - `BACKEND_URL` = `https://inveragentes-api.onrender.com` (tu URL de Render, sin `/` al final).
   - Clic en **Deploy** (el proxy interno `/api/proxy` conecta automáticamente con Render sin problemas de CORS).
5. **Automatización cada 15 días en la nube (GitHub Actions)**:
   - En tu repositorio de GitHub, ve a **Settings → Secrets and variables → Actions** y agrega:
     - `API_BASE_URL`: tu URL de Render (ej. `https://inveragentes-api.onrender.com`)
     - `CRON_SECRET`: el mismo valor configurado en Render.
   - El workflow `.github/workflows/biweekly-sync.yml` ejecutará el sistema multi-agente automáticamente los días **1 y 16 de cada mes** tras el cierre de mercados y guardará el historial quincenal.
