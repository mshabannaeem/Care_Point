# CarePoint HMS

A responsive hospital-management demo with a React dashboard, FastAPI REST API,
MySQL persistence, role-aware JWT authentication, and a safety-wrapped healthcare
assistant. Demo seed data is provided for all four roles.

## Quick start

1. Copy `.env.example` to `.env` and set `JWT_SECRET_KEY` (and MySQL credentials if
   needed). The default database URL targets the Docker Compose MySQL service.
2. Start MySQL: `docker compose up -d db`
3. Start the API:
   ```sh
   cd backend
   python -m venv .venv && . .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```
4. In another terminal, start the UI:
   ```sh
   npm install
   npm run dev
   ```
   Open `http://localhost:5173`. The API docs are at `http://localhost:8000/docs`.

For a containerized demo after copying the environment file, run `docker compose up --build`;
the API seeds the demo database automatically. The local development approach
below also creates tables on startup for convenience. For managed deployments, apply
`database/migrations/001_initial.sql` and disable automatic table creation with
`AUTO_CREATE_TABLES=false`. Load the demo fixtures with
`python -m app.seed` from `backend/`; alternatively apply `database/seed.sql`
after the migration on a fresh MySQL database.

Run the focused safety tests with `pip install -r requirements-dev.txt && python -m pytest`
from `backend/`. Configure a daily scheduler to call `POST /api/email/reminders`
with `X-Webhook-Secret` to send next-day reminders; the endpoint skips reminders
already sent.

### Demo accounts

All demo accounts use `CarePointDemo!26`.

| Role | Email |
|---|---|
| Admin | `admin@carepoint.org` |
| Doctor | `doctor@carepoint.org` |
| Receptionist | `reception@carepoint.org` |
| Patient | `patient@carepoint.org` |

## Included modules

- Role-aware login and dashboard navigation for Admin, Doctor, Receptionist, and
  Patient.
- Patient and doctor directories, doctor availability, appointment booking with
  database-enforced slot uniqueness, source tracking, and status updates.
- Medical records, invoices, medicine inventory, dispensing, and admin metrics.
- Chat history with emergency flags. The chatbot gives conservative deterministic
  guidance by default; an optional Claude-compatible model can be configured.
- SMTP appointment confirmations/reminders when SMTP settings are supplied.
- File upload validation for PDF/JPEG/PNG lab reports (max 10 MB).
- MySQL migration/seed SQL and a Postman collection.

## Safety and privacy

The chatbot is not a medical provider. Every assistant response carries a
non-diagnostic disclaimer; emergency language triggers a prominent urgent-care
message and a stored `flagged_emergency` indicator. The default assistant does
not diagnose or prescribe. For real deployments, require clinician review,
configure retention and consent policies, secure uploads in private object
storage, rotate keys, enforce TLS, and complete a privacy/security assessment.
When `LLM_API_KEY` is configured, chat text is sent to the configured Anthropic
endpoint; only enable that integration after appropriate privacy review and
authorization for the data being processed.
The demo seed passwords and permissive local CORS settings are for local
development only.

Patient routes scope record access to the signed-in patient. Doctors see their
own appointment and record data; receptionist/admin routes are explicitly
role-protected. Never expose a development `.env` or use demo users in production.

## Configuration

See `.env.example`. `LLM_API_KEY` and `LLM_MODEL` enable optional Claude-compatible
generation through the Anthropic Messages API. If it is unset, the assistant
uses the local safety-first response path. `SMTP_*` settings enable email.

## API overview

All protected routes use `Authorization: Bearer <JWT>`.

| Method | Path | Access |
|---|---|---|
| POST | `/api/auth/login` | Public |
| POST | `/api/auth/register` | Public (creates Patient account) |
| GET | `/api/auth/me` | Authenticated |
| GET | `/api/dashboard/summary` | Authenticated |
| GET | `/api/doctors` | Authenticated |
| GET | `/api/doctors/{id}/availability?date=YYYY-MM-DD` | Authenticated |
| GET/POST | `/api/appointments` | Authenticated / Patient, Receptionist, Admin |
| PATCH | `/api/appointments/{id}` | Patient, Doctor, Receptionist, Admin |
| GET/POST | `/api/patients` | Patient self / Receptionist, Admin |
| GET/POST | `/api/records` | Patient (own read) / Doctor (assigned), Admin (write) |
| GET/POST/PATCH | `/api/invoices` and `/api/invoices/{id}` | Patient (own read) / Receptionist, Admin |
| GET/POST/PATCH | `/api/medicines` and `/api/medicines/{id}` | Authenticated read / Admin, Receptionist write |
| GET/POST | `/api/dispensing` | Patient (own read), Doctor, Receptionist, Admin |
| POST | `/api/chat` | Authenticated |
| POST | `/api/email/appointments` | Signed webhook secret |
| POST | `/api/email/reminders` | Signed webhook secret |
| GET/PATCH | `/api/admin/users` and `/api/admin/users/{id}` | Admin |
| GET | `/api/admin/audit-logs`, `/api/admin/chat-logs` | Admin (doctors see emergency chat logs) |
| GET/POST | `/api/records/{id}/upload` | Patient/Doctor (own record), Receptionist, Admin |

The Postman collection contains request examples for the documented routes.
Email booking requests require `X-Webhook-Secret`; set
`EMAIL_WEBHOOK_SECRET` before enabling the endpoint.

## Eight-week delivery map

1. Schema, initial responsive dashboard, and navigation.
2. MySQL persistence, password hashing, JWT login, and role guards.
3. Patient, doctor, and appointment APIs plus booking conflict protection.
4. Role-oriented dashboards and appointment UI.
5. Medical records, restricted report uploads, billing, and pharmacy inventory.
6. Chat safety layer, emergency escalation, SMTP, and email-booking webhook.
7. Postman requests, input validation, and role/access test coverage.
8. Docker Compose, environment template, deployment notes, and demo fixtures.
