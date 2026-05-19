from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routes.approvals import router as approvals_router
from app.routes.channels import router as channels_router

app = FastAPI(title="HITL Approval Layer", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(approvals_router)
app.include_router(channels_router)


@app.on_event("startup")
def on_startup():
    init_db()
    _register_notification_providers()


def _register_notification_providers():
    from app.notifications.base import register_provider
    from app.notifications.slack import SlackProvider
    from app.notifications.teams import TeamsProvider
    from app.notifications.email import EmailProvider

    register_provider("slack", SlackProvider())
    register_provider("teams", TeamsProvider())
    register_provider("email", EmailProvider())


@app.get("/health")
def health():
    return {"status": "ok"}
