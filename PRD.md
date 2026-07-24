# PRD — YouTube Trending Viewer

**Versión:** 0.1 (borrador para revisión)
**Fecha:** 2026-07-15
**Autor:** Mavis (arquitecto de software)
**Estado:** ⏳ Pendiente de aprobación del usuario

> Este PRD es la fuente de verdad del producto. Si una sección no tiene criterios de aceptación claros, **no se implementa** hasta que se aclaren.

---

## 1. Resumen ejecutivo

### 1.1 Visión
Una aplicación web local que muestra los videos **trending de YouTube** ordenados por número de visualizaciones, con un diseño visual inspirado en las páginas de producto de Apple (apple.com).

### 1.2 Objetivo
Permitir al usuario, ejecutando **un único comando** desde su computadora, visualizar de forma inmediata los videos más populares de YouTube en una interfaz limpia, jerárquica y enfocada en el contenido visual.

### 1.3 Restricción clave
- YouTube Data API v3 con `chart=mostPopular` **no soporta ordenamiento por `viewCount`**.
- **Estrategia:** se solicita la mayor cantidad posible de videos trending permitidos por la API y se **reordenan localmente en backend** por `viewCount` descendente. Esto se documenta explícitamente en la UI.

### 1.4 Fuera de alcance (v1)
- Autenticación de usuarios, perfiles, favoritos.
- Mostrar likes / dislikes (YouTube retiró `likeCount` de la API pública en 2021).
- Despliegue en producción (la app es **solo local**).
- Tests E2E con browser automation.

---

## 2. Glosario

| Término | Definición |
|---|---|
| **Trending** | Videos identificados por el algoritmo de YouTube como populares en una región y ventana temporal. |
| **Region code** | Código ISO 3166-1 alpha-2 (ej. `ES`, `US`, `MX`). |
| **Page token** | Token opaco devuelto por la API para paginar resultados. |
| **Hexagonal** | Estilo arquitectónico donde el dominio es independiente de la infraestructura. |
| **Puerto** | Interfaz (en Python: `Protocol`; en TS: `interface`) que define un contrato. |
| **Adaptador** | Implementación concreta de un puerto. |
| **Video ID** | Identificador único de 11 caracteres (ej. `dQw4w9WgXcQ`). |

---

## 3. Usuarios y casos de uso

### 3.1 Persona única
**"Curioso local"** — desarrollador o entusiasta que quiere ver de un vistazo qué es lo que más se ve en YouTube.

### 3.2 Casos de uso

| ID | Caso de uso | Prioridad |
|---|---|---|
| CU-01 | Levantar la app con un solo comando y ver la lista de trending. | Must |
| CU-02 | Ver miniatura, vistas, canal y enlace de cada video. | Must |
| CU-03 | Navegar la lista paginada. | Must |
| CU-04 | Ver la fecha/hora de la última actualización de los datos. | Must |
| CU-05 | Hacer clic en un video y abrir YouTube en nueva pestaña. | Must |
| CU-06 | Configurar región e idioma de los trending. | Should |
| CU-07 | Ver estados de carga, error y vacío. | Must |
| CU-08 | Refrescar manualmente la caché. | Should |

---

## 4. Requisitos funcionales

### RF-01 — Listado de videos trending
Cada registro debe incluir: `thumbnail_url`, `view_count`, `channel_title`, `video_url`. Datos opcionales: `title`, `published_at`, `channel_id`, `category_id`.

### RF-02 — Orden por visualizaciones
Ordenamiento en backend tras la recolección, `view_count` descendente.

### RF-03 — Paginación
- API interna: 25 elementos por página (configurable; máx 50).
- Cantidad total de YouTube: configurable (default 250, máximo 1000 — 20 páginas de 50).

### RF-04 — Configuración regional
- `YOUTUBE_REGION` (default `ES`).
- `YOUTUBE_LANGUAGE` (default `es`).

### RF-05 — Caché
TTL 3600 s. Implementación en memoria (singleton). Interfaz lista para sustituir. Exponer `cache_ttl_seconds` y `fetched_at` en la respuesta.

### RF-06 — Endpoint de refresco manual
`POST /api/v1/cache/refresh` invalida y recarga.

### RF-07 — Manejo de errores
Estructura `{ "error": { "code": "...", "message": "...", "details": {...} } }`. Códigos: `YOUTUBE_API_KEY_MISSING`, `YOUTUBE_QUOTA_EXCEEDED`, `YOUTUBE_NETWORK_ERROR`, `INVALID_REGION`.

### RF-08 — Salud y metadatos
`GET /api/v1/health` → `{ "status": "ok", "version": "...", "uptime_seconds": N }`.

---

## 5. Requisitos no funcionales

- **RNF-01** Hexagonal estricto. `mypy --strict` + Pydantic v2. TS estricto (`noUncheckedIndexedAccess`).
- **RNF-02** snake_case Python, kebab-case TS, sin `any`, funciones puras por defecto.
- **RNF-03** Backend < 200 ms con caché caliente, < 2 s en frío. Frontend LCP < 1.5 s.
- **RNF-04** UI estilo apple.com, responsive 1/2/3/4 cols, estados completos, WCAG AA.
- **RNF-05** `.env` permisos 600, CORS restringido, API key nunca al frontend, proxy de Vite.
- **RNF-06** Logs estructurados (`structlog`) con `request_id`.
- **RNF-07** Config vía `pydantic-settings` validada. `.env.example` documenta cada variable.

---

## 6. Stack tecnológico

### 6.1 Backend
Python 3.12+, uv, FastAPI 0.115+, Pydantic v2, httpx 0.27+, mypy 1.10+ (strict), ruff 0.6+, pytest 8+, taskipy, structlog 24+.

### 6.2 Frontend
Node 20+, TypeScript 5.5+, Vite 5+, Svelte 5+ (con runes), Tailwind 3.4+. **No SvelteKit.** vitest 2+, @testing-library/svelte 5+.

### 6.3 Orquestación
`taskipy` corre en paralelo backend + frontend vía `uv run task dev`.

---

## 7. Arquitectura (hexagonal)

### 7.1 Reglas de dependencia
- `domain` no importa nada externo (excepto stdlib).
- `ports` solo importa `domain`.
- `adapters` importa `ports` y `domain`, pero no `api` ni `application`.
- `application` importa `ports` y `domain`, pero no `adapters` ni `api`.
- `api` importa `application` y schemas Pydantic, pero no `adapters` directamente (DI).

### 7.2 Estructura del repositorio

```
youtube-trending/
├── .env.example
├── .gitignore
├── .python-version
├── .nvmrc
├── pyproject.toml
├── README.md
├── PRD.md
├── Makefile
│
├── src/youtube_trending/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── dev.py
│   ├── domain/      ← NÚCLEO PURO (models, errors, sorting, pagination)
│   ├── ports/       ← INTERFACES (Protocol)
│   ├── adapters/    ← INFRAESTRUCTURA (youtube, cache, clock, logger)
│   ├── application/ ← USE CASES
│   └── api/         ← HTTP (routes, schemas, deps, error_handlers)
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── svelte.config.js
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── src/
│       ├── main.ts
│       ├── App.svelte
│       ├── app.css
│       ├── lib/         (api, types, format, env)
│       ├── stores/      (videos)
│       └── components/  (Header, VideoCard, VideoGrid, Pagination, Skeleton, Empty, Error, Footer)
│
└── tests/
    ├── unit/
    ├── integration/
    └── fixtures/
```

---

## 8. Diseño UX/UI (estilo Apple)

### 8.1 Principios
1. Claridad, 2. Deferencia al contenido, 3. Profundidad con sombras sutiles, 4. Espacio generoso.

### 8.2 Tokens Apple (Tailwind)
- `apple-bg: #fbfbfd`, `apple-surface: #ffffff`, `apple-text: #1d1d1f`, `apple-text-2: #6e6e73`, `apple-border: #d2d2d7`, `apple-accent: #0071e3`.
- `rounded-apple: 18px`, `rounded-apple-lg: 24px`.
- `shadow-apple-sm`, `shadow-apple`, `shadow-apple-lg`.
- `ease-apple: cubic-bezier(0.16, 1, 0.3, 1)`.

### 8.3 Componente `VideoCard`
- Miniatura 16:9, `rounded-apple-lg`, `aspect-video`.
- Rank badge circular negro semitransparente (#1, #2, ...).
- Título 2 líneas `line-clamp-2`, 16 px, font-medium.
- Canal 14 px, `apple-text-2`.
- Vistas con icono de ojo outline (lucide-svelte).
- Hover: `scale(1.02)` + `shadow-apple-lg`, 300 ms `ease-apple`.
- Click: `target="_blank" rel="noopener"`.
- Foco visible: ring 2 px `apple-accent`, offset 2 px.

### 8.4 Estados
Loading (8 SkeletonCard con `animate-pulse` y shimmer), Error (ilustración + CTA), Empty (ilustración + mensaje).

### 8.5 Responsive
| Breakpoint | Columnas |
|---|---|
| `< 640 px` | 1 |
| `640-1024 px` | 2 |
| `1024-1440 px` | 3 |
| `> 1440 px` | 4 |

---

## 9. Contrato HTTP (API)

### 9.1 `GET /api/v1/videos` (y `GET /api/v1/videos/search`)
Query params base: `region` (default `ES`), `language` (default `es`), `page` (1), `page_size` (25, max 50).

**Filtros para descubrir virales replicables** (aplican a ambos endpoints):
- `sort_by`: `published_desc` (default) · `views_desc` · `outlier_desc` (vistas ÷ suscriptores).
- Nativos YouTube (participan en la cache key): `video_category_id` (id numérico, p.ej. 10=Música, 20=Gaming, 24=Entretenimiento), `video_duration` (`short`/`medium`/`long`), `published_after`/`published_before`, `channel_id`. En `search`, `sort_by` mapea a `order=viewCount` para traer los realmente más vistos.
- Post-fetch (sobre el snapshot cacheado; no en la cache key): `view_count_min`/`view_count_max`, `video_format` (`shorts` ≤60s · `long_form`), `subscriber_min`/`subscriber_max`.
- Enriquecimiento: cada video se completa con `channel_subscriber_count` (vía `channels.list`, cacheado 24 h) para exponer `views_per_subscriber` e `is_outlier` (umbral 5×). Señal clave de replicabilidad: canal pequeño + muchas vistas.

**Response 200:**
```json
{
  "items": [
    {
      "id": "dQw4w9WgXcQ",
      "title": "Video de ejemplo",
      "channel_title": "Canal Ejemplo",
      "channel_id": "UC_x5XG1OV2P6uZZ5FSM9Ttw",
      "view_count": 12345678,
      "published_at": "2024-01-15T10:00:00Z",
      "thumbnail_url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
      "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
      "channel_subscriber_count": 15000,
      "views_per_subscriber": 823.0,
      "is_outlier": true
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 250,
  "total_pages": 10,
  "metadata": {
    "region": "ES",
    "language": "es",
    "fetched_at": "2024-01-15T10:00:00Z",
    "cache_ttl_seconds": 3600,
    "source": "youtube_data_api_v3"
  }
}
```

### 9.2 `POST /api/v1/cache/refresh`
204 No Content o 200 con `{ "items_refreshed": 250, "fetched_at": "..." }`.

### 9.3 `GET /api/v1/health`
`{ "status": "ok", "version": "0.1.0", "uptime_seconds": N }`.

### 9.4 Errores
| Código | HTTP | Cuando |
|---|---|---|
| `INVALID_REGION` | 400 | region no es código ISO válido |
| `INVALID_PAGE` | 400 | page < 1 o page_size fuera de [1, 50] |
| `YOUTUBE_API_KEY_MISSING` | 503 | `YOUTUBE_API_KEY` no configurada |
| `YOUTUBE_QUOTA_EXCEEDED` | 503 | Cuota diaria agotada |
| `YOUTUBE_NETWORK_ERROR` | 502 | Fallo de red con YouTube |
| `INTERNAL_ERROR` | 500 | Bug nuestro |

---

## 10. Modelo de datos (dominio)

```python
VideoId = NewType("VideoId", str)
ChannelId = NewType("ChannelId", str)
Region = NewType("Region", str)
Language = NewType("Language", str)

@dataclass(frozen=True, slots=True)
class Thumbnail:
    url: str
    width: int
    height: int

@dataclass(frozen=True, slots=True)
class Video:
    id: VideoId
    title: str
    channel_title: str
    channel_id: ChannelId
    view_count: int
    published_at: datetime
    thumbnail: Thumbnail
    video_url: str  # derivado: f"https://www.youtube.com/watch?v={id}"
```

Tipos TS espejo en `frontend/src/lib/types.ts`.

---

## 11. Configuración y variables de entorno

### `.env.example`
```bash
YOUTUBE_API_KEY=YOUR_API_KEY_HERE
YOUTUBE_REGION=ES
YOUTUBE_LANGUAGE=es
YOUTUBE_FETCH_PAGES=5
API_DEFAULT_PAGE_SIZE=25
CACHE_TTL_SECONDS=3600
BACKEND_PORT=8000
FRONTEND_ORIGIN=http://localhost:5173
LOG_LEVEL=INFO
```

Si falta `YOUTUBE_API_KEY`, la app arranca pero todos los endpoints devuelven `503 YOUTUBE_API_KEY_MISSING` con mensaje accionable.

---

## 12. Cómo ejecutar

### Setup inicial
```bash
cp .env.example .env
# Editar .env y pegar tu YOUTUBE_API_KEY
uv sync
(cd frontend && npm install)
```

### Levantar la app
```bash
uv run task dev
```
Abre `http://localhost:5173`.

### Comandos
| Comando | Acción |
|---|---|
| `uv run task dev` | Backend + frontend |
| `uv run task backend` | Solo backend |
| `uv run task frontend` | Solo frontend |
| `uv run task test` | Todos los tests |
| `uv run task test.unit` | Solo unit |
| `uv run task test.int` | Solo integration |
| `uv run task lint` | ruff + eslint |
| `uv run task format` | ruff format + prettier |
| `uv run task typecheck` | mypy + tsc |
| `uv run task check` | lint + typecheck + test (CI local) |

---

## 13. Cómo obtener la API key de YouTube Data API v3

1. [Google Cloud Console](https://console.cloud.google.com/).
2. Crea un proyecto (ej. "youtube-trending-local").
3. **APIs & Services → Library → "YouTube Data API v3" → Enable**.
4. **APIs & Services → Credentials → + Create Credentials → API key**.
5. Copia la key. (Recomendado) restríngela a "YouTube Data API v3".
6. Pégala en `.env` como `YOUTUBE_API_KEY=...`.
7. Cuota por defecto: 10.000 unidades/día. Cada `videos.list` con `maxResults=50` cuesta 1 unidad.

---

## 14. Estrategia de pruebas

- **Unit Python**: `test_domain_sorting.py`, `test_domain_pagination.py`, `test_youtube_parser.py`. Cobertura dominio 100%.
- **Integration Python**: `test_api_videos.py`, `test_api_cache.py` con `httpx.AsyncClient` + `VideoRepository` mockeado.
- **Unit TS**: `test_format.ts`, `test_api.ts`.
- **Component Svelte**: `VideoCard.test.ts`, `Pagination.test.ts`.
- **Cobertura objetivo**: dominio 100%, adaptadores ≥ 80%, frontend ≥ 70%.

---

## 15. Decisiones registradas

| # | Decisión | Razón |
|---|---|---|
| D-01 | Pydantic v2 + mypy strict | Más validación en fronteras, mejor DX. |
| D-02 | Svelte + Vite (sin SvelteKit) | App local SPA, no necesitamos SSR. |
| D-03 | TypeScript estricto | Compilador real da más seguridad. |
| D-04 | Caché en memoria | v1 local, sin persistencia entre reinicios. |
| D-05 | Reordenar localmente por viewCount | El usuario pidió orden por visualizaciones, API no lo permite. |
| D-06 | No mostrar likes | El usuario renunció explícitamente. |
| D-07 | taskipy como task runner | Nativo Python, integrable con uv. |
| D-08 | Hexagonal estricta | Pedido explícito; mejor para mantenibilidad y testing. |
| D-09 | Equipo de 3 sub-agentes (dev/test/design) + orquestador | Las 14 tareas del plan se ejecutan como iteraciones del loop plan→design→build→test. |
| D-10 | Svelte 5 con runes | Dirección oficial del framework. |
| D-11 | App arranca sin API key (503 accionable) | Desbloquea el desarrollo sin esperar la key. |
| D-12 | `git init` desde el inicio, commits por fase | Historial limpio, bisectable. |

---

## 16. Criterios de aceptación globales

- [ ] `uv run task dev` arranca backend y frontend sin errores.
- [ ] `http://localhost:5173` muestra la lista de videos en < 3 s.
- [ ] Los videos están ordenados por `view_count` descendente.
- [ ] Cada card muestra miniatura, título, canal, vistas y es clickeable.
- [ ] La paginación funciona y "Última actualización" refleja la hora real.
- [ ] El caché no vuelve a llamar a YouTube en menos de 1 hora.
- [ ] `POST /api/v1/cache/refresh` invalida y recarga.
- [ ] El diseño respeta los tokens Apple.
- [ ] Responsive 1/2/3/4 columnas.
- [ ] `uv run task check` pasa.
- [ ] Cobertura de dominio Python: 100%.
- [ ] No hay secretos en el repo.
- [ ] El README explica cómo obtener la API key y cómo levantar la app.

---

## 17. Backlog (v2, no en alcance)

Búsqueda, filtro por categoría, modo oscuro, persistencia de caché, historial, compartir, Playwright E2E, Docker.
