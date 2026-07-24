# CLAUDE.md

## Estilo de respuesta (siempre activo)
- Respuestas cortas y precisas. Ve al grano.
- No des explicaciones detalladas salvo que se pidan explícitamente.
- Prioriza ahorrar tokens: sin relleno, sin repetir el contexto ni resumir lo obvio.
- Mantén la memoria al mínimo: guarda solo lo no derivable del código/git.
- Responde en español.

## Proyecto
Backend Python (FastAPI, arquitectura hexagonal) + frontend Svelte. Consume YouTube Data API v3.

## Filtros de video (/videos y /videos/search)
Objetivo: hallar virales replicables con el mínimo tiempo.
- Nativos (van al fetch + cache key): `region`, `language`, `video_category_id` (id numérico), `video_duration`, `published_after/before`, `channel_id`, y `order` (search: `views_desc`/`outlier_desc` → `viewCount`).
- Post-fetch (sobre el snapshot, no en cache key): `view_count_min/max`, `video_format` (`shorts` ≤60s / `long_form`), `subscriber_min/max`.
- Orden `outlier_desc` = vistas ÷ suscriptores. Cada video se enriquece con suscriptores del canal (vía GetChannelStats cacheado) → `views_per_subscriber` + `is_outlier` (umbral 5×).
- Límite YouTube: search es página única (~50) y cuesta 100u; por eso `order=viewCount` importa.

## Convenciones
- Máx 300 LOC/archivo. Hexagonal: domain sin I/O; application usa ports; adapters no importan api/application.
- `uv run task check` (ruff + mypy + pytest). Nota: hay deuda mypy pre-existente en fakes de tests y 4 lint pre-existentes en frontend (`const p = $props()`).
