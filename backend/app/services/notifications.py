import json
import logging
import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.database import get_db
from app.services.audit import record_event

logger = logging.getLogger("hitl.notifications")


def _send_email(approval: dict, base_url: str = "http://localhost:3000") -> bool:
    """Send email notification for a new approval. Reuses SMTP config from email test feature."""
    smtp_host = os.environ.get("HITL_SMTP_HOST")
    smtp_port = int(os.environ.get("HITL_SMTP_PORT", "587"))
    smtp_user = os.environ.get("HITL_SMTP_USER", "")
    smtp_pass = os.environ.get("HITL_SMTP_PASS", "")
    from_addr = os.environ.get("HITL_EMAIL_FROM", "approvals@localhost")
    to_addr = os.environ.get("HITL_EMAIL_TO", from_addr)

    if not smtp_host:
        raise ValueError("HITL_SMTP_HOST is not configured")

    approval_id = approval["id"]
    detail_url = f"{base_url.rstrip('/')}/approvals/{approval_id}"
    subject = f"New approval request: {approval['title']}"
    
    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:20px;color:#10121a;">
  <div style="background:#fff;border:1px solid #e5e7ee;border-radius:10px;padding:28px;">
    <h1 style="font-size:1.2rem;margin:0 0 12px;color:#10121a;">{approval['title']}</h1>
    <p style="font-size:0.95rem;color:#6b7086;line-height:1.6;margin:0 0 16px;">{approval['human_summary']}</p>
    <div style="margin-bottom:16px;">
      <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;background:#f3f4f8;color:#6b7086;margin-right:8px;">
        Status: {approval['status']}
      </span>
      <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;background:#eaf7ef;color:#0f8044;margin-right:8px;">
        Risk: {approval.get('risk_level', 'N/A').upper()}
      </span>
    </div>
    <p style="font-size:0.83rem;color:#9ca0b3;margin:16px 0;">Created: {approval['created_at']}</p>
    <p style="font-size:0.83rem;color:#9ca0b3;margin:16px 0;">Source: {approval.get('source_system', 'N/A')}</p>
    <a href="{detail_url}" style="display:inline-block;padding:10px 22px;background:#2752e7;color:#fff;border-radius:6px;text-decoration:none;font-weight:600;font-size:0.88rem;">
      Review in HITL
    </a>
  </div>
  <p style="font-size:0.75rem;color:#9ca0b3;margin-top:16px;text-align:center;">
    Sent by HITL Approval Layer
  </p>
</body>
</html>"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.attach(MIMEText(html, "html"))

    logger.info(f"Sending email: host={smtp_host}, port={smtp_port}, from={from_addr}, to={to_addr}")

    if smtp_port == 465:
        logger.info("Using SMTP SSL (port 465)")
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10, context=context) as server:
            if smtp_user and smtp_pass:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
    else:
        logger.info(f"Using SMTP + STARTTLS (port {smtp_port})")
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls(context=context)
            if smtp_user and smtp_pass:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)

    logger.info(f"Email sent successfully to {to_addr}")
    return True


def dispatch_notifications(approval: dict, base_url: str = "http://localhost:3000"):
    """Send notifications for all configured channels when a new approval is created."""
    channels_raw = approval.get("preferred_channels", '["ui"]')
    try:
        channels = json.loads(channels_raw) if isinstance(channels_raw, str) else channels_raw
    except (json.JSONDecodeError, TypeError):
        channels = ["ui"]

    for channel in channels:
        if channel == "ui":
            continue

        if channel == "email":
            _handle_email_notification(approval, base_url)
        else:
            _handle_other_notification(channel, approval, base_url)


def _handle_email_notification(approval: dict, base_url: str):
    """Handle email notification with proper error handling and audit logging."""
    try:
        _send_email(approval, base_url)
        record_event(
            approval_id=approval["id"],
            event_type="email_notification_sent",
            actor="system",
            detail=f"Email notification sent for '{approval['title']}'",
            metadata=json.dumps({"status": "success", "channel": "email"}),
        )
        logger.info(f"Email notification sent for approval {approval['id']}")
    except Exception as e:
        error_detail = str(e)
        logger.warning(f"Failed to send email notification for {approval['id']}: {error_detail}")
        record_event(
            approval_id=approval["id"],
            event_type="email_notification_failure",
            actor="system",
            detail=f"Failed to send email notification: {error_detail}",
            metadata=json.dumps({"status": "failure", "channel": "email", "error": error_detail}),
        )


def _handle_other_notification(channel: str, approval: dict, base_url: str):
    """Handle non-email notifications (slack, teams, etc.) using the base provider."""
    try:
        from app.notifications.base import send_notification
        send_notification(channel, approval, f"New approval: {approval['title']}", base_url)
        record_event(
            approval_id=approval["id"],
            event_type=f"notified_{channel}",
            actor="system",
            detail=f"Sent {channel} notification for '{approval['title']}'",
            metadata=json.dumps({"status": "success", "channel": channel}),
        )
    except Exception as e:
        logger.warning(f"Failed to send {channel} notification for {approval['id']}: {e}")
        record_event(
            approval_id=approval["id"],
            event_type=f"notified_{channel}_failure",
            actor="system",
            detail=f"Failed to send {channel} notification: {e}",
            metadata=json.dumps({"status": "failure", "channel": channel, "error": str(e)}),
        )
