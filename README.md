# EcoBite

AI-powered hyperlocal surplus food rescue marketplace connecting local restaurants, bakeries, cafés, and grocers with nearby neighbors.

## Project Structure

```text
EcoBite/
├── frontend/                  # React + Vite + Tailwind CSS (JavaScript)
│   ├── src/
│   │   ├── assets/            # Static media and brand assets
│   │   ├── components/        # Reusable UI components (Navbar, Maps, QR, Admin, Producer)
│   │   ├── config/            # Maps & client config
│   │   ├── context/           # AuthContext
│   │   ├── dashboards/        # Producer & Admin/NGO dashboards
│   │   ├── hooks/             # Custom React hooks (useBackendHealth, useGoogleMapsLoader)
│   │   ├── pages/             # Route-level pages (Landing, Auth, Consumer, Producer, Profile)
│   │   └── services/          # Centralized Axios API client & services
│   ├── vercel.json            # Vercel SPA rewrite & security headers
│   ├── .env.example
│   └── package.json
├── backend/                   # FastAPI + SQLAlchemy + Pydantic + Alembic
│   ├── alembic/               # PostgreSQL database migrations (0001–0006)
│   ├── app/
│   │   ├── ai/                # OpenCV + YOLO food detection (food_detector.py)
│   │   ├── core/              # Settings (.env), PostgreSQL engine, JWT security, RBAC deps
│   │   ├── models/            # SQLAlchemy ORM models (15 tables)
│   │   ├── routes/            # FastAPI routers (auth, producer, consumer, admin, ai, maps, pickup, carbon, recipes, health)
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   └── services/          # Domain & integration services
│   ├── tests/                 # Pytest suite (51+ tests)
│   ├── Procfile               # Render/Heroku web process command
│   ├── .env.example
│   └── requirements.txt
├── database/                  # PostgreSQL initialization scripts, SQL migrations, & dev seeds
├── docs/                      # Architecture, AI, Carbon Impact, & QA testing documentation
├── render.yaml                # Render Blueprint (FastAPI web service + Managed PostgreSQL)
└── README.md
```

## Tech Stack

- **Frontend:** React 18, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide React, `qrcode`
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Uvicorn
- **Database:** PostgreSQL (`pg8000` driver)
- **Integrations:** OpenCV + ONNX Runtime (`yolov8-foodseg103`), Google Maps Platform, Cloudinary / S3 cloud image storage, simulated UPI/Card demo checkout, SHA-256 hashed QR pickup tokens, Poore & Nemecek (2018) carbon impact engine

Consumer checkout offers only UPI (Demo) and Credit/Debit Card (Demo). Payment outcomes and uniquely identified transactions are simulated and stored locally; no real payment provider or banking credentials are used.

---

## Local Development Setup

### 1. Database (PostgreSQL)

1. Create a PostgreSQL database named `ecobite`:
   ```sql
   CREATE DATABASE ecobite;
   ```
2. Run Alembic migrations from `backend/`:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```
   *(Never run `database/seeds/dev_seed.py` in production; it is strictly for local development.)*

### 2. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Update DATABASE_URL, JWT_SECRET_KEY, and integration keys
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/api/v1/health`
- Interactive Swagger Docs (dev only): `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite + Tailwind CSS)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

- Frontend App: `http://127.0.0.1:5173/`

---

## API Endpoints Overview

### Health & Public
- `GET /api/v1/health` — Service readiness, PostgreSQL connectivity, and Maps server key boolean
- `GET /api/v1/carbon/factors` — Versioned Poore & Nemecek (2018) food emission factors

### Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register/consumer` — Register Consumer account
- `POST /api/v1/auth/register/producer` — Register Producer account (pending verification)
- `POST /api/v1/auth/login` — Authenticate and receive JWT Bearer token
- `POST /api/v1/auth/logout` — Revoke active JWT (`revoked_tokens`)
- `GET /api/v1/auth/me` — Get authenticated user profile
- `PATCH /api/v1/auth/profile` & `POST /api/v1/auth/change-password` — Profile & password management

### Producer Portal (`/api/v1/producer`, `/api/ai`, `/api/pickup`)
- `GET /api/v1/producer/overview` — Dashboard summary metrics
- `POST /api/v1/producer/uploads/image` — Validate (MIME, extension, magic bytes, <=5 MB) & upload image to Cloudinary/S3/local
- `POST /api/ai/analyze-food` — OpenCV + YOLO food detection & annotated preview
- `POST /api/v1/producer/listings` — Create listing (`draft` or `active`)
- `GET /api/v1/producer/listings`, `PATCH /api/v1/producer/listings/{id}`, `DELETE /api/v1/producer/listings/{id}` — Manage & publish listings
- `POST /api/pickup/verify` & `POST /api/v1/producer/pickups/verify` — Atomic QR pickup verification & CO₂e calculation
- `GET /api/v1/producer/analytics` — Sales & CO₂e impact analytics

### Consumer Marketplace (`/api/v1/consumer`, `/api/maps`, `/api/recipes`)
- `GET /api/v1/consumer/home` — Personalized home feed
- `GET /api/v1/consumer/listings` & `GET /api/v1/consumer/listings/{id}` — Search, filter, & view details
- `GET /api/maps/producers/nearby` — Nearby verified producers & active listings by Haversine distance
- `POST /api/v1/consumer/reservations` — Atomic reservation + demo payment (`upi_demo` / `card_demo`)
- `GET /api/v1/consumer/reservations` & `POST /api/v1/consumer/reservations/{id}/cancel` — Order history & cancellation
- `POST /api/v1/consumer/tickets/{id}/issue` — Issue one-time hashed QR pickup token
- `GET /api/v1/consumer/carbon-impact` — Consumer CO₂e savings & monthly trend
- `GET/POST/DELETE /api/v1/consumer/favourites` — Favourite producers
- `POST /api/v1/consumer/listings/{id}/report` — Report listing for admin review

### Admin Portal (`/api/v1/admin`)
- `GET /api/v1/admin/dashboard` — Platform-wide users, listings, transactions, & CO₂e impact
- `GET /api/v1/admin/users` & `PATCH /api/v1/admin/users/{id}/status` — User management & suspension
- `GET /api/v1/admin/producers` & `PATCH /api/v1/admin/producers/{id}/verification` — Producer verification (`verified`/`rejected`/`suspended`)
- `GET /api/v1/admin/listings`, `POST /api/v1/admin/listings/{id}/remove` — Listing moderation
- `GET /api/v1/admin/reports` & `PATCH /api/v1/admin/reports/{id}` — Moderate consumer reports
- `GET/POST/PATCH /api/v1/admin/ngos` — NGO partner management & verification
- `GET /api/v1/admin/audit-logs` — Immutable administrative audit trail

---

## Production Deployment

### 1. Backend + PostgreSQL on Render (`render.yaml`)
1. Push this repository to GitHub (verify `.env`, `*.db`, and `backend/uploads/` are excluded by `.gitignore`).
2. In Render, create a new **Blueprint** pointing to your GitHub repository (Render reads `render.yaml`).
3. Render provisions:
   - **Managed PostgreSQL** (`ecobite-db`)
   - **Web Service** (`ecobite-api`, root `backend/`, running `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers`, health check `/api/v1/health`)
4. Set the remaining secret environment variables in Render Dashboard:
   - `CORS_ORIGINS`: `https://<your-vercel-domain>.vercel.app`
   - `PUBLIC_API_BASE_URL`: `https://<your-render-service>.onrender.com`
   - `STORAGE_BACKEND`: `cloudinary` (or `s3`) with `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
   - `GOOGLE_MAPS_SERVER_KEY` & `GEMINI_API_KEY` (optional, for AI recipes)
5. Provision the initial production Admin account using a one-off Render Shell command:
   ```bash
   python -m app.core.create_admin --name "EcoBite Admin" --email "admin@yourdomain.com"
   ```

### 2. Frontend on Vercel (`frontend/vercel.json`)
1. Import the GitHub repository in **Vercel** and set **Root Directory** to `frontend`.
2. Vercel auto-detects **Vite** (`npm run build` -> `dist/`) and uses `frontend/vercel.json` for SPA routing (`/(.*) -> /index.html`) and security headers.
3. Configure Vercel Environment Variables:
   - `VITE_API_BASE_URL`: `https://<your-render-service>.onrender.com/api/v1`
   - `VITE_GOOGLE_MAPS_API_KEY`: Your browser Google Maps API key
4. Restrict `VITE_GOOGLE_MAPS_API_KEY` in Google Cloud Console to your exact Vercel HTTPS origin(s) with only **Maps JavaScript API** and **Geocoding API** enabled.
