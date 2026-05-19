# HITL Approval Layer

A self-hosted approval middleware that developers insert into AI agent workflows
or automation pipelines as a reusable human decision checkpoint.

**Stack:** FastAPI + Next.js + SQLite · **License:** MIT

---

## What it does

| Before HITL | After HITL |
|---|---|
| `if (autoApprove) doRiskyThing()` | `POST /api/approvals` → human reviews → callback resumes |
| AI agent fires refunds unsupervised | Agent pauses, human approves, agent resumes |
| Deploy pipelines skip manual gates | Pipeline stops at approval checkpoint, continues on green |

HITL is not a workflow engine — it's the approval layer *between* your workflow
and the human who needs to sign off.

---

## Features

- **Structured approvals** — title, human-friendly summary, risk level, key facts, raw payload
- **Inbox UI** — card-driven layout designed for non-technical reviewers
- **Approve / reject** with comment and audit trail
- **Callback webhook** — resume contract fires on decision, never erases data on failure
- **Idempotent decisions** — already-decided requests return 409
- **Notification channels** — Slack, Microsoft Teams, Email (notification + deep link)
- **LangGraph-compatible** — interrupt/resume pattern for AI agent frameworks
- **Single SQLite database** — all data stays local, zero external dependencies

![App screenshot](frontend/2HITL.png)
---

## Quick Start

### Prerequisites

Python 3.11+, Node.js 20+

### Terminal 1 — Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Terminal 2 — Frontend

```bash
cd frontend
npm install
npm run dev
```

- API: **http://localhost:8000/docs**
- UI: **http://localhost:3000**


![App screenshot](frontend/1HITL.png))

### With Docker

```bash
docker compose up --build
```

### Run the demos

```bash
# Generic workflow demo (creates approvals, approves, rejects, inspects audit)
python examples/client.py

# LangGraph-style AI agent interrupt pattern
python examples/langgraph_demo.py
```

## Python Client

Install the client library for programmatic access from any Python application:

```bash
cd python_client
pip install -e .
```

Then use it in your code:

```python
from hitl_client import HITLClient

client = HITLClient(base_url="http://localhost:8000")

# With auto-summarization (requires HITL_SUMMARIZER_ENDPOINT)
approval = client.create_approval(
    title="Refund for order 123",
    raw_payload={"amount": 50, "currency": "EUR", "order_id": 123},
    auto_summarize=True,
    callback_url="http://localhost:9000/resume",
)

# With pre-computed summary
approval = client.create_approval(
    title="Refund for order 123",
    human_summary="Customer requested a €50 refund for duplicate billing.",
    key_facts=["Duplicate charge detected", "Customer in good standing"],
    recommended_action="approve",
    risk_level="low",
    raw_payload={"amount": 50, "currency": "EUR", "order_id": 123},
    callback_url="http://localhost:9000/resume",
)

# Get approval detail with audit trail
detail = client.get_approval(approval["id"])

# List with filters
pending = client.list_approvals(status="pending")

# Decide
result = client.decide_approval(approval["id"], "approved", comment="Looks good")
```

---

## Natural-Language Summarization

Configure an LLM backend to auto-generate human-readable summaries from raw
payloads:

```
HITL_SUMMARIZER_ENDPOINT=https://your-llm-service/api/summarize
HITL_SUMMARIZER_API_KEY=sk-...
```

The summarizer endpoint receives:

```json
{ "raw_payload": {...}, "context": "...", "hints": [...] }
```

And must return:

```json
{ "human_summary": "...", "key_facts": [...], "recommended_action": "approve", "risk_level": "low" }
```

When configured, the `POST /api/approvals` endpoint accepts `auto_summarize: true`.
The UI will label AI-generated summaries clearly so reviewers know the source.

---

## Notification Channels

Copy `.env.example` to `.env` and configure:

| Channel | Env var | What you need |
|---------|---------|---------------|
| Slack | `HITL_SLACK_WEBHOOK_URL` | Incoming webhook URL |
| Teams | `HITL_TEAMS_WEBHOOK_URL` | Incoming webhook URL |
| Email | `HITL_SMTP_HOST`, `HITL_SMTP_PORT`, `HITL_SMTP_USER`, `HITL_SMTP_PASS`, `HITL_EMAIL_FROM`, `HITL_EMAIL_TO` | SMTP server |

The UI is the **authoritative review surface**. Slack, Teams, and email send
notification cards with a deep link to the native UI. They are convenience
channels, not the primary decision interface.

### Email Notifications

Email notifications are sent automatically when a new approval is created with `"email"` in `preferred_channels`.

**SMTP Configuration:**

- **Port 465** → SMTP SSL (implicit SSL)
- **Port 587 or 2525** → SMTP + STARTTLS (explicit TLS)

**Example for Mailtrap:**
```
HITL_SMTP_HOST=sandbox.smtp.mailtrap.io
HITL_SMTP_PORT=2525
HITL_SMTP_USER=your-username
HITL_SMTP_PASS=your-password
HITL_EMAIL_FROM=approvals@yourcompany.com
HITL_EMAIL_TO=reviewer@yourcompany.com
```

**Creating an approval with email notification:**
```json
{
  "title": "Refund request #123",
  "preferred_channels": ["ui", "email"],
  ...
}
```

**Audit events:**
- `email_notification_sent` — email delivered successfully
- `email_notification_failure` — send failed (approval creation still succeeds)

---

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/approvals` | Create an approval request |
| `GET` | `/api/approvals` | List (filters: `?status=&source_system=&risk_level=`) |
| `GET` | `/api/approvals/{id}` | Detail + audit trail |
| `POST` | `/api/approvals/{id}/decision` | Approve or reject |
| `POST` | `/api/approvals/summarize` | Summarize a raw payload via LLM |
| `GET` | `/channels` | Channel provider status |
| `POST` | `/api/channels/test` | Test-send a notification |

### Create approval

```bash
curl -X POST http://localhost:8000/api/approvals \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Approve refund for customer 2041",
    "human_summary": "Customer was double-charged. AI recommends approval.",
    "recommended_action": "approve",
    "risk_level": "low",
    "source_system": "langgraph-refund-agent",
    "external_workflow_id": "refund-2041",
    "key_facts": ["Duplicate charge confirmed", "Account in good standing"],
    "raw_payload": {"amount": 120, "currency": "EUR"},
    "callback": {
      "url": "http://your-workflow:9000/resume",
      "method": "POST",
      "headers": {"Authorization": "Bearer token"}
    },
    "preferred_channels": ["ui", "slack"]
  }'
```

### Decide (approve/reject)

```bash
curl -X POST http://localhost:8000/api/approvals/{id}/decision \
  -H "Content-Type: application/json" \
  -d '{
    "decision": "approved",
    "comment": "Verified and safe to proceed.",
    "decided_by": "operations-manager"
  }'
```

### Callback / resume contract

When a decision is made, the backend POSTs this to `callback_url`:

```json
{
  "approval_request_id": "a1b2c3d4-...",
  "external_workflow_id": "refund-2041",
  "decision": "approved",
  "comment": "Verified and safe to proceed.",
  "decided_by": "operations-manager",
  "decided_at": "2026-05-19T10:05:00Z",
  "source_system": "langgraph-refund-agent"
}
```

Your workflow reads this and resumes execution. Callback failure never erases
the stored decision — it's logged as a `callback_failure` audit event.

---

## Project Structure

```
hitl-approval-layer/
├── .env.example
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── database.py
│       ├── routes/             # approvals, channels
│       ├── services/           # approvals, callbacks, audit, notifications
│       ├── schemas/            # Pydantic models
│       └── notifications/      # Slack, Teams, Email adapters
├── frontend/
│   ├── Dockerfile
│   └── app/
│       ├── approvals/          # /approvals (inbox), /approvals/[id] (detail)
│       ├── settings/channels/  # /settings/channels (notification config)
│       ├── components/         # FilterBar, ApprovalCard, DecisionPanel, etc.
│       └── globals.css         # Design system
└── examples/
    ├── client.py               # Generic workflow demo (zero deps)
    └── langgraph_demo.py       # AI agent interrupt/resume pattern
```

---

## Design

- **SQLite** — no database server. Data in `backend/hitl.db`.
- **No auth** — run behind a reverse proxy or VPN. v2 scope.
- **Synchronous callbacks + notifications** — fire inline during decide/create.
- **409 on double-decide** — clear HTTP semantics, not hidden state.
- **HITL_RESET_DB=1** — explicit migration from v1 schema. No silent data loss.

---

## Out of Scope (v3+)

- Full workflow engine / orchestration
- Multi-tenant SaaS control plane
- Enterprise SSO / RBAC
- Complex policy rule engine

## License

MIT
