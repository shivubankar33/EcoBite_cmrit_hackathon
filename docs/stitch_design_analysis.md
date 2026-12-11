# EcoBite — Stitch Design Analysis & Page Architecture

Source inspected: [code.html](file:///C:/Users/knish/Downloads/Ecobite/docs/stitch_design/code.html)

## 1. Visual Design System (Extracted from Google Stitch)

- **Typography**:
  - Display & Headlines: `Red Hat Display` (weights 500, 600, 700)
  - Body, Titles & Labels: `Commissioner` (weights 400, 500, 600, 700)
  - Monospace / Numeric Metrics: `Source Code Pro` (weights 500, 600)
  - Icons: `Material Symbols Outlined` (plus `lucide-react` available for interactive application controls)
- **Color Palette**:
  - Light Surface & Background: `#F9FAF6` (`light-surface`, `light-background`)
  - Primary Brand Green: `#012D1D` (`light-primary`), container `#1B4332` (`light-primary-container`)
  - Secondary Emerald Accent: `#006C4A` (`light-secondary`, `success`), container `#82F5C1` (`light-secondary-container`)
  - Surface Container Hierarchy: `#FFFFFF`, `#F3F4F1`, `#EEEEEB`, `#E8E8E5`, `#E2E3E0`
  - Dark Mode Tokens: Full `dark-*` palette defined in Tailwind config (`#121412` surface, `#A5D0B9` primary, `#68DBA9` secondary)
- **Spacing, Radii & Motion**:
  - Custom gutters (`gutter-xs` 4px through `gutter-xl` 32px, `section` 64px)
  - Rounded geometry (`sm` 6px, `DEFAULT` 12px, `md` 16px, `lg` 20px, `xl` 28px, `full` 9999px)
  - Defined transition durations (`150ms`, `240ms`, `160ms`) and easing curves

## 2. Identified Pages & Routes

From the navigation, CTAs, and footer links in `code.html`, the EcoBite frontend requires the following pages and dashboards:

| Route | Page / Dashboard Component | Folder | Source Link in `code.html` | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `LandingPage` | `frontend/src/pages/` | Current page (`EcoBite`) | Public landing page: Hero, Prototype Environmental Impact Stats, Featured Deals Near You (with category filter tabs), Consumer & Food Business benefits, and Footer. |
| `/auth` | `AuthPage` | `frontend/src/pages/` | `../auth/EcoBiteAuth.html` | Consumer sign-in/sign-up and partner onboarding entry point. |
| `/explore` | `ConsumerHomeMapPage` | `frontend/src/pages/` | `../consumer-home-map/ConsumerHomeMap.html` | Consumer discovery with interactive Google Maps view, walking distances, live box counts, deal filtering, and reservation/checkout flow. |
| `/producer/dashboard` | `ProducerPickupAnalyticsDashboard` | `frontend/src/dashboards/` | `../producer-pickup-analytics/ProducerPickupAnalytics.html` | Partner portal for QR pickup ticket verification, sales analytics, and CO₂e diversion metrics. |
| `/producer/add-food` | `ProducerAddFoodPage` | `frontend/src/pages/` | `../producer-add-food/ProducerAddFood.html` | AI-assisted food listing workflow (photo upload, OpenCV/YOLO draft item detection, human review/approval before publishing, dynamic discount suggestions). |
| `/admin/dashboard` | `AdminDashboard` | `frontend/src/dashboards/` | `../admin-dashboard/AdminDashboard.html` | Admin & NGO analytics dashboard for platform-wide food rescue, partner verification, and emission impact reporting. |

## 3. Planned Domain Integrations (Architecture Boundaries)

- **Backend (`FastAPI`)**: Modular routes, SQLAlchemy models, Pydantic schemas, service layer, and AI detection module (`app/ai/`) independent of the frontend.
- **Database (`PostgreSQL`)**: Relational persistence for users, partners, surplus listings, reservations/orders, QR tickets, and carbon impact logs.
- **External Integrations (to be implemented in subsequent phases)**:
  - OpenCV + YOLO food detection pipeline (`backend/app/ai/`)
  - Google Maps Platform (nearby deal discovery & walking distances)
  - Versioned, food-specific Poore & Nemecek / Our World in Data factors with measured-mass normalization; estimates are recorded only after verified pickup.
  - Razorpay test mode (payment order & signature verification)
  - QR code generation & pickup verification
