# Spotter Route Intelligence — Weather-Aware Truck Routing

Spotter Route Intelligence is a full-stack logistics decision-support application that evaluates up to three alternative driving routes between an origin and destination, samples weather forecasts along route checkpoints at each checkpoint's exact estimated arrival time (ETA), applies load-weight-adjusted severe weather rules, and recommends the safest corridor.

---

## Features

- **Route Planning & Validation**: Origin, destination, departure date/time (timezone-aware), truck load weight (lb), and selectable checkpoint intervals (10, 25, or 50 miles).
- **Provider-Abstracted Routing**: Supports up to 3 real alternative driving routes via **OpenRouteService** (`driving-hgv`, free API key) with an optional, clearly disclosed **OSRM** open-source fallback. Never fabricates missing alternatives.
- **ETA-Synchronized Weather Checkpoints**: Interpolates coordinates at 10/25/50-mile marks (always including origin & destination), computes proportional ETAs, and batches hourly **Open-Meteo** forecast queries with local caching and explicit out-of-horizon detection.
- **Truck Weather Risk Engine**: Implements exact wind (mph), rain (in/hr), snow (in/hr), and load-weight escalation rules (`>30,000 lb` and `>40,000 lb`). Highest hazard dominates; lower risk never cancels higher risk.
- **Deterministic Lexicographic Route Ranking**: Compares routes by (1) NO TRAVEL exclusion, (2) fewest SEVERE segment miles, (3) fewest HIGH segment miles, (4) lowest segment-weighted average risk, and (5) shortest travel time.
- **Interactive Fleet Dashboard & 0–48h Heatmap**: Dark navy/teal dispatch UI with Leaflet + OpenStreetMap corridor visualization, route selection, checkpoint telemetry popups, filterable checkpoint table, and a 0–48h forecast scrubber.
- **Sample Demonstration Mode**: Includes 8 realistic deterministic test scenarios (normal weather, high wind, heavy rain, heavy snow, heavy truck load, all-routes NO TRAVEL, interval sensitivity, and tie-breaking/horizon boundary), clearly badged separately from live API data.

---

## Technology Stack

**Frontend**
- React 18, Vite, JavaScript
- Tailwind CSS
- React Router v6
- Axios
- Leaflet & React Leaflet (OpenStreetMap tiles)
- Lucide React icons

**Backend**
- Python 3.11+, Django 5.1, Django REST Framework, Django CORS Headers
- SQLite (`db.sqlite3`) for route analysis audit history
- WhiteNoise & Gunicorn for production serving

**External Free APIs**
- **Open-Meteo**: Hourly weather forecasts (no key required)
- **OpenRouteService**: Alternative HGV driving routes (free API key)
- **OSRM** (fallback): OpenStreetMap driving routes when ORS key is absent or restricted on long corridors
- **Nominatim**: Geocoding with 1 req/s rate limiting & caching

---

## Architecture

```
React (Vite + Leaflet)  ──Axios/JSON──▶  Django REST Framework (/api/*)
                                            ├── geocoding.py (Nominatim + cache)
                                            ├── routing_provider.py (ORS / OSRM abstraction)
                                            ├── checkpoints.py (Haversine interpolation + ETA + segment miles)
                                            ├── weather.py (Open-Meteo batch + unit normalization + 48h matrix)
                                            ├── risk_engine.py (Wind/Rain/Snow + Load rules)
                                            ├── recommendation.py (Lexicographic ranking + NO TRAVEL gate)
                                            └── sample_scenarios.py (8 deterministic test fixtures)
```

---

## Folder Structure

```
spotter-route-intelligence/
├── backend/
│   ├── config/                # Django settings, root URLs, WSGI
│   ├── routing/               # Core app (models, serializers, views, exceptions)
│   │   ├── services/          # Geocoding, routing, checkpoints, weather, risk, recommendation
│   │   └── tests/             # Unit & API integration test suite
│   ├── manage.py
│   ├── requirements.txt
│   └── Procfile
├── frontend/
│   ├── src/
│   │   ├── api/               # Axios client & error parser
│   │   ├── components/        # Map, form, heatmap slider, table, cards
│   │   ├── pages/             # Planning Dashboard & Sample Scenarios pages
│   │   └── utils/             # Formatters & risk color definitions
│   ├── vercel.json
│   └── package.json
├── .env.example
├── render.yaml
└── README.md
```

---

## Local Setup & Installation

### 1. Environment Configuration
Copy `.env.example` to `.env` (or `backend/.env` and `frontend/.env`):
```bash
cp .env.example .env
```

Set `ORS_API_KEY` if you have a free OpenRouteService token from [openrouteservice.org](https://openrouteservice.org/dev/#/signup). If omitted and `ENABLE_OSRM_FALLBACK=True`, the backend automatically uses OSRM and discloses the fallback in the UI.

### 2. Backend Setup (Django)
```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

### 3. Frontend Setup (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Running Tests

### Backend Test Suite
```bash
cd backend
.\venv\Scripts\python.exe manage.py test -v 2
```

### Frontend Production Build Check
```bash
cd frontend
npm run build
```

---

## API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health/` | Health check, DB status, and configured providers |
| `GET` | `/api/samples/` | List available sample demonstration scenarios |
| `POST` | `/api/geocode/` | Resolve location string or `lat, lon` via Nominatim |
| `POST` | `/api/routes/` | Fetch up to 3 alternative routes between coordinates |
| `POST` | `/api/weather/` | Fetch Open-Meteo checkpoint weather & risk assessments |
| `POST` | `/api/analyze/` | Full end-to-end live or sample route analysis |
| `POST` | `/api/recommend/` | Rank pre-analyzed routes using recommendation rules |

---

## Deployment (Free Tier)

### Backend on Render
1. Push repository to GitHub.
2. Create a new **Blueprint** or **Web Service** on [Render](https://render.com) pointing to `render.yaml` (or `backend/` root directory).
3. Build command: `pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`
4. Start command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
5. Set environment variables (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `ORS_API_KEY`, `CORS_ALLOWED_ORIGINS=https://your-app.vercel.app`).

### Frontend on Vercel
1. Import the repository on [Vercel](https://vercel.com) with Root Directory set to `frontend`.
2. Add environment variable `VITE_API_BASE_URL=https://your-render-service.onrender.com/api`.
3. Deploy (`vercel.json` handles React Router SPA rewrites).

---

## Known API Limitations

- **OpenRouteService Free Tier**: Restricts `alternative_routes` on trips longer than ~100 km (~62 miles) and enforces rate/daily quotas. When `ENABLE_OSRM_FALLBACK=True`, long-distance multi-route lookups fall back to OSRM (car profile) and disclose this limitation clearly.
- **Nominatim**: Public usage policy limits requests to 1 req/second and forbids bulk geocoding; mitigated via rate-limiting lock and 24-hour caching.
- **Open-Meteo Forecast Horizon**: Provides hourly forecasts up to ~16 days ahead; checkpoints arriving beyond the returned horizon are explicitly flagged as `UNAVAILABLE` without inventing data.


## Application Screenshots

### 1. Dashboard
![Dashboard](frontend/src/pages/screenshots/dashboard.jpg)

### 2. Demo Mode
![Demo Mode](frontend/src/pages/screenshots/demo.jpg)

### 3. Map View
![Map View](frontend/src/pages/screenshots/map.jpg)

### 4. Route Planner
![Route Planner](frontend/src/pages/screenshots/routeplanner.jpg)
