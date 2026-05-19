# Church Welfare Records

A full-stack starter app for managing church welfare contributions and assistance records.

## Stack

- Django 5 + Django REST Framework API
- SQLite for local development
- Next.js 14 frontend
- REST resources for ministry groups, members, contributions, assistance requests, and dashboard totals

## Premium Capabilities

- Receipt numbers generated for welfare contributions.
- Verification fields for treasurer review of contributions.
- Confidential member flag and confidential assistance notes.
- Household size and emergency contact tracking.
- Assistance approval, disbursement, and follow-up fields.
- Audit trail for create/update activity across core records.
- Executive dashboard metrics for unverified gifts, confidential records, and due follow-ups.
- CSV exports for finance and welfare committee reporting.

## Project Layout

```text
backend/    Django API and admin
frontend/   Next.js dashboard
```

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

API endpoints:

- `GET /api/dashboard/`
- `GET|POST /api/members/`
- `GET|POST /api/groups/`
- `GET|POST /api/contributions/`
- `GET|POST /api/assistance-requests/`
- `GET /api/reports/`
- `GET /api/members/{member_id}/ledger/`
- `GET /api/exports/members.csv`
- `GET /api/exports/contributions.csv`
- `GET /api/exports/assistance-requests.csv`
- `GET /api/audit-logs/`

The Django admin is available at `http://127.0.0.1:8000/admin/`.

## Reporting

The reports endpoint returns contribution totals by month and payment method, plus assistance totals by status and category. Add `?year=2026` to limit the report to one year.

The member ledger endpoint returns one member profile with their recent contributions, assistance records, total contributed amount, total approved assistance, and net welfare position.

## Governance Workflow

1. Record members with household and emergency contact details.
2. Mark sensitive members or cases as confidential where needed.
3. Record contributions with payment method, reference, and receiver.
4. Add verifier details after treasury review.
5. Create assistance requests with reason, category, and requested amount.
6. Approve, disburse, and schedule follow-up dates for care accountability.
7. Review audit logs and exports during monthly welfare committee meetings.

## CSV Exports

Use the export endpoints for spreadsheet-ready welfare records:

- `GET /api/exports/members.csv`
- `GET /api/exports/contributions.csv?start=2026-01-01&end=2026-12-31`
- `GET /api/exports/assistance-requests.csv?status=pending`
- `GET /api/exports/assistance-requests.csv?category=medical`

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

Use `frontend/.env.example` as a guide if your API is not running at `http://127.0.0.1:8000/api`.

## Suggested Next Steps

- Add authentication and role permissions for pastors, welfare committee members, and treasurers.
- Add CSV import/export for member and contribution records.
- Add approval workflow notifications for assistance requests.
- Add monthly PDF statements for church welfare reporting.
