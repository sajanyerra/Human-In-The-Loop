# HITL Approvals

A self-hosted Human-in-the-Loop approval tool. Insert a manual approval gate anywhere
in an automated workflow — deploy pipelines, refunds, account deletions, config
changes — and let a human reviewer approve or reject before execution proceeds.

**Stack:** FastAPI + Next.js + SQLite · **License:** MIT

---

## Features

- **Create approval requests** via REST API
- **Inbox UI** — readable for non-technical reviewers
- **Approve or reject** with optional comment
- **Callback webhook** — notifies your system on decision
- **Idempotent decisions** — already-decided requests cannot be decided twice
- **Audit trail** — every action logged with timestamps
- **Collapsible raw JSON** — technical payload hidden by default
- **Single SQLite database** — all data stays local, zero external dependencies

## Quick Start

### With Docker

```bash
git clone https://github.com/your-org/hitl-approvals.git
cd hitl-approvals
docker compose up --build
```

- Backend: **http://localhost:8000** (health check: `/health`)
- Frontend: **http://localhost:3000** (approval inbox)
- API docs: **http://localhost:8000/docs** (interactive Swagger UI)

### Without Docker

**Prerequisites:** Python 3.11+ and Node.js 20+

```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

### Run the demo

```bash
python examples/client.py
```

Walks through the full workflow: create → inspect → approve → audit.

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/approvals` | Create an approval request |
| `GET` | `/api/approvals` | List all (optional `?status=pending\|approved\|rejected`) |
| `GET` | `/api/approvals/{id}` | Get detail + audit trail |
| `POST` | `/api/approvals/{id}/decide` | Approve or reject |

### Create approval

```bash
curl -X POST http://localhost:8000/api/approvals \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Deploy v2.3 to production",
    "summary": "Release new payment module.",
    "payload": "{\"version\": \"2.3\"}",
    "callback_url": "https://hooks.example.com/approval-done"
  }'
```

Response:

```json
{
  "id": "a1b2c3d4-...",
  "title": "Deploy v2.3 to production",
  "summary": "Release new payment module.",
  "status": "pending",
  "callback_url": "https://hooks.example.com/approval-done",
  "decided_by": null,
  "created_at": "2026-05-19 10:00:00",
  "decided_at": null
}
```

### Decide (approve)

```bash
curl -X POST http://localhost:8000/api/approvals/{id}/decide \
  -H "Content-Type: application/json" \
  -d '{
    "action": "approve",
    "comment": "Changes verified in staging.",
    "decided_by": "alice"
  }'
```

### Callback payload

When a decision is made, the backend POSTs this to `callback_url`:

```json
{
  "approval_request_id": "a1b2c3d4-...",
  "external_workflow_id": "deploy-8821",
  "decision": "approved",
  "comment": "Changes verified in staging.",
  "decided_by": "alice",
  "decided_at": "2026-05-19T10:05:00Z"
}
```

`external_workflow_id` is read from your `payload` JSON. Set it when creating the
request to correlate the callback with your own workflow.

## Project Structure

```
hitl-approvals/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py          # FastAPI entry point
│       ├── database.py      # SQLite init + connection
│       ├── models.py        # Pydantic schemas
│       ├── routes.py        # REST endpoints
│       └── services.py      # Business logic + callback
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   └── app/
│       ├── page.js          # Inbox (list + status tabs)
│       ├── layout.js        # Global layout + header
│       ├── globals.css      # Styles
│       ├── [id]/page.js     # Detail + decision UI
│       └── components/      # Reusable UI components
├── examples/
│   └── client.py            # Demo script (no deps)
└── README.md
```

## Design Decisions

- **SQLite** — no database server to manage. Data stays in `backend/hitl.db`.
- **No auth** in v1 — run behind a reverse proxy or VPN for access control.
- **Synchronous callbacks** — fire inline during the decide request. Keep it
  simple; background queues add complexity that most prototypes don't need.
- **All-or-nothing idempotency** — if the status isn't `pending`, the decide
  endpoint returns 404. No partial state to reason about.

## Out of Scope (v2+ ideas)

- Teams / email notifications / Slack integration
- Multi-tenant architecture
- Role-based access control
- Approval policies and rule engines
- Multiple framework SDKs

## License

MIT
