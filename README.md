# fuel-route-planner

API that takes a start and a finish point in the USA and returns the route,
the cheapest fuel stops, the total fuel cost and an HTML map.
Fuel prices come from `data/fuel-prices-for-be-assessment.csv`.

## How it works

- One OpenRouteService call per route; the result is cached, so a repeated
  request makes no external call.
- Stations get the coordinates of their city (GeoNames dump), so the position of
  a station is accurate to the city. Stations within 10 miles of the route are
  candidates.
- A greedy algorithm picks the cheapest stops: buy just enough to reach a cheaper
  station in range, otherwise fill up.

Assumptions: range 500 miles, 10 miles per gallon, the trip starts with a full
tank (its fuel is free). Start and finish are coordinates (`lat`, `lon`).

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install ".[test]"
cp .env.example .env          # then set ORS_API_KEY
python manage.py migrate
python manage.py import_fuel_prices --download-geonames
python manage.py runserver
```

Settings are in `.env` (see `.env.example`).

After the start:

- API docs (Swagger): http://localhost:PORT/api/
- Admin: http://localhost:PORT/admin/ (create a user with
  `python manage.py createsuperuser`). The **Route planner** page there plans a
  route from a form and shows the map, fuel stops and total cost.

![Route planner in the admin: New York – Los Angeles](docs/images/route-planner.jpg)

Example: New York – Los Angeles, 2790 miles, 17 fuel stops, total fuel cost $692.07.

## API

Postman collection: `docs/postman/`.

`POST /api/route/`

```bash
curl -X POST http://localhost:PORT/api/route/ \
  -H 'Content-Type: application/json' \
  -d '{"start": {"lat": 40.7128, "lon": -74.006},
       "finish": {"lat": 34.0522, "lon": -118.2437}}'
```

The response contains `route`, `fuel_stops`, `total_cost`, `assumptions` and
`map_url`.

`GET /api/route/map/<id>/` — HTML map of the route (available for
`ROUTE_CACHE_TTL` seconds, 10 minutes by default).

Errors have the form `{"error": {"code": "...", "message": "..."}}`.

## Tests

```bash
pytest
```
