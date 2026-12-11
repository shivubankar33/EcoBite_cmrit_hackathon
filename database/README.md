# EcoBite Database Setup (PostgreSQL)

This directory holds PostgreSQL initialization scripts, idempotent SQL migrations, and development-only seed data.

## Schema Overview (15 Tables)

1. `users` — Core accounts (`consumer`, `producer`, `admin`, `ngo`) with lowercase unique email enforcement and UTC `created_at`.
2. `producer_profiles` — Food business profiles (`1:1` with `users`), geolocation bounds, and verification status.
3. `consumer_profiles` — Consumer profiles (`1:1` with `users`) with `JSONB` `saved_locations`.
4. `food_listings` — Surplus listings (`N:1` with `producer_profiles`), non-negative price/quantity checks, valid pickup window checks, and atomic inventory columns (`available_quantity`, `reserved_quantity`).
5. `reservations` — Consumer bookings (`N:1` with `consumer_profiles` & `food_listings`), positive quantity check, and transactional overselling protection.
6. `payments` — Payment records (`1:1` with `reservations`), including uniquely identified UPI/card demo transactions, method/status, and a demo flag.
7. `pickup_tokens` — Hashed single-use QR verification tokens (`1:1` with `reservations`).
8. `carbon_impact_records` — Auditable CO₂e diversion calculations (`1:1` with `reservations`).
9. `ngos` — Verified NGO partners.
10. `favourites` — Consumer-to-producer bookmarks with `(consumer_id, producer_id)` uniqueness.
11. `notifications` — User notifications (`N:1` with `users`).
12. `revoked_tokens` — Revoked JWT identifiers used to invalidate logged-out sessions.
13. `saved_recipes` — Consumer-owned recipe snapshots with idempotent save keys.
14. `listing_reports` — Consumer reports routed to administrator moderation.
15. `admin_audit_logs` — Administrative actions and metadata for accountability.

## Local Setup & Migrations (Non-Destructive)

1. Create the PostgreSQL database:
   ```sql
   CREATE DATABASE ecobite;
   ```
2. Configure `DATABASE_URL` in `backend/.env`:
   ```env
   DATABASE_URL=postgresql+pg8000://postgres:postgres@localhost:5432/ecobite
   ```
3. Run extensions (`database/init.sql`) and apply Alembic migrations:
   ```powershell
   psql -U postgres -d ecobite -f database/init.sql
   backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
   ```
   *(Or apply the standalone idempotent SQL script `database/migrations/0001_initial_schema.sql`, which uses `CREATE TABLE IF NOT EXISTS` and never deletes or overwrites existing records.)*

Existing databases should apply the full Alembic migration chain. The saved recipe table
can also be applied manually with `database/migrations/0005_saved_recipes.sql`. Administrator
account controls, report moderation, and audit records are added by
`database/migrations/0006_admin_controls.sql`.

Carbon factors, units, and assumptions are documented in [Carbon impact estimates](../docs/carbon_impact.md).

## Development Sample Data (Separate from Production)

Run the idempotent development seed script manually in development only (it checks existing rows before inserting and refuses to run when `APP_ENV=production`):

```powershell
backend\.venv\Scripts\python.exe database\seeds\dev_seed.py
```

## Running Schema & Relationship Tests

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests\test_database_schema.py -v
```
