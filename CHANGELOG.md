Changelog
=========

## [Unreleased]

### Added
- **Project:** Django 6.1 project skeleton with `src/{apps,conf,contrib}` layout,
  SQLite database, file-based cache, logging configuration and the standard admin.
- **Tooling:** `pyproject.toml` with pinned dependencies and pytest configuration.
- **Data:** fuel prices CSV moved to `data/`.
- **Errors:** base project exceptions with `StrEnum` error codes
  (`src/contrib/exceptions.py`) and a unified JSON error envelope with
  django-ninja exception handlers (`src/contrib/api/errors.py`).
- **Logging:** `RequestLoggingMiddleware` logging request time, status and
  unhandled exceptions.
- **Fuel:** `FuelStation` and `CityLocation` models, admin, Pydantic validation of
  CSV rows, deduplication by OPIS id (lowest price kept) and the idempotent
  `import_fuel_prices` command. Coordinates come from the offline GeoNames dump
  (`--geonames PATH` or `--download-geonames`) with OpenRouteService geocoding as a
  fallback; results are cached in `CityLocation`. Stations outside the USA
  (Canadian provinces in the CSV) are skipped.
- **ORS:** `src/contrib/ors` wrapper that creates the client, logs calls without
  secrets and wraps library errors into project exceptions; `src/contrib/geocoding`.
- **Tests:** `tests/factories.py` (dataclass factories reproducing real API payloads)
  and `tests/conftest.py` fixtures, so tests run without the internet.
- **Routing:** `src/contrib/routing` — one OpenRouteService directions call per
  route (`driving-car`, no turn instructions), Pydantic validation of the response,
  contiguous-USA bounding-box check, and route caching keyed by rounded
  coordinates with cache hit/miss logging.
- **Planner:** `src/apps/planner` — corridor search of stations around the route
  (scipy `cKDTree` over unit vectors, process-wide station index) and a greedy
  cost-optimal fuel stop algorithm (full initial tank, 500-mile range, 10 mpg,
  verified against exact dynamic programming); explicit error when the route
  cannot be driven with the vehicle range. Parameters via `VEHICLE_RANGE_MILES`,
  `VEHICLE_MPG`, `FUEL_CORRIDOR_MILES`.
- **API:** `POST /api/route/` (django-ninja, Pydantic in/out) returning simplified
  GeoJSON geometry, fuel stops, total cost and assumptions; `GET /api/route/map/<id>/`
  with a folium HTML map built from the cached result; Swagger docs at `/api/`;
  `ROUTE_SIMPLIFY_TOLERANCE_DEG` setting (shapely). The route and the map result are
  cached for `ROUTE_CACHE_TTL` seconds (10 minutes by default).
- **Admin:** "Route planner" page: a form with start and finish coordinates that
  shows the distance, total fuel cost, the table of fuel stops and the map.
- **Docs:** README with a screenshot and a Postman collection in `docs/postman/`.

### Changed
- **Settings:** relative file cache paths from the environment are resolved against
  the project root.
