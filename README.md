# YouTube Trending — Local Viewer

> Local web app that shows YouTube's most popular videos, reordered by view count.
> Inspired by Apple product pages. Hexagonal architecture, single command to run.

![status](https://img.shields.io/badge/status-scaffold-blue) ![python](https://img.shields.io/badge/python-3.12%2B-blue) ![node](https://img.shields.io/badge/node-20%2B-green)

---

## ✨ Features

- 📊 Videos trending / búsqueda de YouTube ordenados por vistas, fecha u **outlier** (vistas ÷ suscriptores).
- 🎯 **Descubre virales replicables**: filtra por categoría, formato (Shorts / long-form), vistas mínimas, duración, fecha y **tamaño de canal**. Cada video muestra sus vistas/suscriptor y un badge *Outlier* cuando un canal pequeño la rompe.
- 🧭 Vistas de **Canal** (busca canales por tema) y **Nicho** (compara hasta 3 nichos: demanda, competencia, monetización).
- 🎨 Diseño inspirado en apple.com: tipografía grande, mucho espacio, sombras sutiles, esquinas redondeadas.
- 📱 Responsive: 1/2/3/4 columnas según el viewport.
- ⚡ Caché en memoria con TTL — no malgasta cuota de la API de YouTube (enriquecimiento de suscriptores cacheado 24 h).
- 🔄 Endpoint para forzar refresh manual.
- 🚀 **Un solo comando** para levantar todo: `uv run task dev`.

---

## 📋 Requisitos

- **Python 3.12+** (probado en 3.13).
- **Node.js 20+** (probado en 24).
- **[uv](https://docs.astral.sh/uv/)** — gestor de paquetes Python.
- Una **YouTube Data API v3 key** (gratis; ver [PRD §13](./PRD.md#13-cómo-obtener-la-api-key-de-youtube-data-api-v3)).

---

## 🚀 Quickstart

```bash
# 1. Configurar variables de entorno
cp .env.example .env
# Edita .env y pega tu YOUTUBE_API_KEY (ver más abajo)

# 2. Instalar dependencias (Python + dev tools + Node)
uv sync --all-extras
(cd frontend && npm install)

# 3. Levantar la app
uv run task dev
```

Abre **http://localhost:5173** en tu navegador.

> 💡 **Sin API key?** La app arranca igual. Verás el error `YOUTUBE_API_KEY_MISSING` con un botón "Reintentar" — útil para desarrollar el frontend sin gastar cuota. Pega la key en `.env` y reinicia para que funcione contra YouTube.

---

## 🔑 Cómo conseguir la API key (10 minutos, gratis)

1. Ve a [Google Cloud Console](https://console.cloud.google.com/).
2. Crea un proyecto (ej. "youtube-trending-local").
3. **APIs & Services → Library** → busca **"YouTube Data API v3"** → **Enable**.
4. **APIs & Services → Credentials** → **+ Create Credentials → API key**.
5. Copia la key. (Recomendado) restríngela a "YouTube Data API v3".
6. Pégala en `.env` como `YOUTUBE_API_KEY=tu-key-aqui`.

La cuota por defecto es **10.000 unidades/día**. Esta app consume ~5 unidades por refresh, así que tienes margen de sobra.

---

## 🛠️ Desarrollo

```bash
uv run task dev        # backend (8000) + frontend (5173)
uv run task test       # todos los tests
uv run task test.unit  # solo unit
uv run task test.int   # solo integration
uv run task test.cov   # tests con reporte de cobertura
uv run task lint       # ruff
uv run task format     # ruff format
uv run task typecheck  # mypy
uv run task check      # lint + typecheck + test (CI local)
```

El frontend habla con el backend a través del **proxy de Vite** (`/api` → `http://localhost:8000`), así que en el código siempre usamos rutas relativas `/api/v1/...`.

---

## 🏛️ Arquitectura

Hexagonal estricta. El dominio no sabe nada de FastAPI, httpx ni YouTube.

```
domain  (puro: dataclasses frozen, sin imports externos)
  ↓
ports   (Protocol: VideoRepository, Cache, Clock, Logger)
  ↓
adapters (YouTubeHttpAdapter, MemoryCacheAdapter, SystemClock, StructlogLogger)
  ↓
application (use cases: list_trending_videos, refresh_cache, get_video_stats)
  ↓
api (FastAPI routes + Pydantic schemas + error_handlers)
```

Más detalles en [PRD.md §7](./PRD.md#7-arquitectura-hexagonal).

---

## 📁 Estructura

```
.
├── PRD.md                    ← fuente de verdad del producto
├── README.md
├── pyproject.toml            ← deps Python + tools (ruff, mypy, pytest, taskipy)
├── Makefile
├── .env.example
├── src/youtube_trending/     ← backend (hexagonal)
├── frontend/                 ← SPA (Svelte 5 + Vite + Tailwind)
└── tests/                    ← unit + integration + fixtures
```

---

## 🧪 Estado del proyecto

| Fase | Descripción | Estado |
|---|---|---|
| 0 | Aprobación del plan | ✅ |
| 1 | Scaffolding | ✅ |
| 2 | Domain + ports | ⏳ |
| 3 | Adapters | ⏳ |
| 4 | Application + API | ⏳ |
| 5 | Diseño + frontend lib | ⏳ |
| 6 | Componentes + wiring | ⏳ |
| 7 | QA + ship | ⏳ |

---

## 📜 Licencia

MIT.
