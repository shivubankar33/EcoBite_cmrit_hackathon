# EcoBite

AI-powered hyperlocal surplus food rescue marketplace connecting local restaurants, bakeries, cafés, and grocers with nearby neighbors.

## Project Structure

```text
EcoBite/
├── frontend/                  # React + Vite + Tailwind CSS (JavaScript)
│   ├── src/
│   │   ├── assets/            # Static media and brand assets
│   │   ├── components/        # Reusable Stitch-faithful UI components
│   │   ├── dashboards/        # Producer & Admin/NGO dashboards
│   │   ├── hooks/             # Custom React hooks
│   │   ├── pages/             # Route-level pages
│   │   └── services/          # Centralized Axios API client & services
│   ├── .env.example
│   └── package.json
├── backend/                   # FastAPI + SQLAlchemy + Pydantic
│   ├── app/
│   │   ├── ai/                # OpenCV + YOLO food detection modules (upcoming)
│   │   ├── core/              # Settings (.env) and PostgreSQL SQLAlchemy engine
│   │   ├── models/            # SQLAlchemy ORM models (upcoming)
│   │   ├── routes/            # FastAPI routers
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   └── services/          # Domain & integration services (upcoming)
│   ├── .env.example
│   └── requirements.txt
├── database/                  # PostgreSQL initialization scripts & docs
├── docs/                      # Design exports & architecture notes
│   ├── stitch_design/         # Original Google Stitch export
│   └── stitch_design_analysis.md
└── README.md
```

## Tech Stack

- **Frontend:** React, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide React
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy, Pydantic, Uvicorn
- **Database:** PostgreSQL
- **Planned AI & Integrations:** OpenCV + YOLO food detection, Google Maps Platform, Carbon emission-factor dataset/API, Razorpay test mode, QR code generation & verification

---

## Installation & Setup

### 1. Database (PostgreSQL)

1. Create a PostgreSQL database named `ecobite`:
   ```sql
   CREATE DATABASE ecobite;
   ```
2. Optionally run `database/init.sql` to enable `uuid-ossp`.

### 2. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Update DATABASE_URL and integration keys
```

Start the backend server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/api/v1/health`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite + Tailwind CSS)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

Start the frontend development server:

```powershell
npm run dev
```

- Frontend App: `http://127.0.0.1:5173/`

---

## Identified Frontend Routes (From Stitch Design)

- `/` — Landing Page (`LandingPage`)
- `/auth` — Sign In & Partner Onboarding (`AuthPage`)
- `/explore` — Consumer Discovery & Map (`ConsumerHomeMapPage`)
- `/producer/dashboard` — Producer Portal & QR Pickup Analytics (`ProducerPickupAnalyticsDashboard`)
- `/producer/add-food` — AI-Assisted Food Listing Workflow (`ProducerAddFoodPage`)
- `/admin/dashboard` — Admin & NGO Sustainability Analytics (`AdminDashboard`)
