# EcoBite Database Setup (PostgreSQL)

This directory holds PostgreSQL initialization scripts and future schema migrations.

## Local Setup

1. Ensure PostgreSQL (14+ recommended) is installed and running.
2. Create the database:
   ```sql
   CREATE DATABASE ecobite;
   ```
3. Run `init.sql` against the `ecobite` database to enable required extensions:
   ```bash
   psql -U postgres -d ecobite -f database/init.sql
   ```
4. Configure `DATABASE_URL` in `backend/.env`:
   ```env
   DATABASE_URL=postgresql+pg8000://postgres:postgres@localhost:5432/ecobite
   ```
5. Verify connectivity via the FastAPI health endpoint:
   `GET http://127.0.0.1:8000/api/v1/health`
