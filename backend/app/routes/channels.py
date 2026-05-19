import os
import smtplib

import httpx
from fastapi import APIRouter, HTTPException

from app.schemas.channels import (
    ChannelsStatusResponse,
    ChannelProviderStatus,
    TestNotificationRequest,
    TestNotificationResponse,
)

router = APIRouter(prefix="/api/channels", tags=["channels"])


@router.get("", response_model=ChannelsStatusResponse)
def list_channels():
    return ChannelsStatusResponse(
        providers=[
            ChannelProviderStatus(provider="ui", enabled=True, configured=True),
            ChannelProviderStatus(
                provider="slack",
                enabled=bool(os.environ.get("HITL_SLACK_WEBHOOK_URL")),
                configured=bool(os.environ.get("HITL_SLACK_WEBHOOK_URL")),
            ),
            ChannelProviderStatus(
                provider="teams",
                enabled=bool(os.environ.get("HITL_TEAMS_WEBHOOK_URL")),
                configured=bool(os.environ.get("HITL_TEAMS_WEBHOOK_URL")),
            ),
            ChannelProviderStatus(
                provider="email",
                enabled=all([os.environ.get("HITL_SMTP_HOST"), os.environ.get("HITL_SMTP_PORT")]),
                configured=all([os.environ.get("HITL_SMTP_HOST"), os.environ.get("HITL_SMTP_PORT")]),
            ),
        ]
    )


@router.post("/test", response_model=TestNotificationResponse)
def test_notification(req: TestNotificationRequest):
    try:
        from app.notifications.base import send_notification
        send_notification(req.provider, None, req.message)
        return TestNotificationResponse(status="sent")
    except ValueError as e:
        return TestNotificationResponse(status="failed", error=str(e))
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        return TestNotificationResponse(status="failed", error=str(e))


@router.post("/slack/test", response_model=TestNotificationResponse)
def test_slack():
    webhook_url = os.environ.get("HITL_SLACK_WEBHOOK_URL")
    if not webhook_url:
        raise HTTPException(status_code=400, detail="Slack webhook not configured. Set HITL_SLACK_WEBHOOK_URL.")
    
    message = "HITL test notification: this is only a test."
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": message}}]
    
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(webhook_url, json={"blocks": blocks})
            if resp.is_success:
                return TestNotificationResponse(status="sent")
            else:
                return TestNotificationResponse(status="failed", error=f"Slack API returned {resp.status_code}")
    except httpx.RequestError as e:
        return TestNotificationResponse(status="failed", error=str(e))
    except Exception as e:
        return TestNotificationResponse(status="failed", error=str(e))


@router.post("/teams/test", response_model=TestNotificationResponse)
def test_teams():
    webhook_url = os.environ.get("HITL_TEAMS_WEBHOOK_URL")
    if not webhook_url:
        raise HTTPException(status_code=400, detail="Teams webhook not configured. Set HITL_TEAMS_WEBHOOK_URL.")
    
    message = "HITL test notification: this is only a test."
    payload = {"text": message}
    
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(webhook_url, json=payload)
            if resp.is_success:
                return TestNotificationResponse(status="sent")
            else:
                return TestNotificationResponse(status="failed", error=f"Teams API returned {resp.status_code}")
    except httpx.RequestError as e:
        return TestNotificationResponse(status="failed", error=str(e))
    except Exception as e:
        return TestNotificationResponse(status="failed", error=str(e))


@router.post("/email/test", response_model=TestNotificationResponse)
def test_email():
    smtp_host = os.environ.get("HITL_SMTP_HOST")
    smtp_port = os.environ.get("HITL_SMTP_PORT", "587")
    smtp_user = os.environ.get("HITL_SMTP_USER", "")
    smtp_pass = os.environ.get("HITL_SMTP_PASS", "")
    from_addr = os.environ.get("HITL_EMAIL_FROM", "approvals@localhost")
    to_addr = os.environ.get("HITL_EMAIL_TO", from_addr)
    
    missing = []
    if not smtp_host:
        missing.append("HITL_SMTP_HOST")
    if not smtp_user:
        missing.append("HITL_SMTP_USER")
    if not smtp_pass:
        missing.append("HITL_SMTP_PASS")
    if not from_addr:
        missing.append("HITL_EMAIL_FROM")
    
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Email not configured. Missing: {', '.join(missing)}."
        )
    
    try:
        from app.notifications.email import EmailProvider
        provider = EmailProvider()
        provider.send(None, "HITL test notification: this is only a test.")
        return TestNotificationResponse(status="sent")
    except smtplib.SMTPException as e:
        return TestNotificationResponse(status="failed", error=f"SMTP error: {str(e)}")
    except Exception as e:
        return TestNotificationResponse(status="failed", error=str(e))
