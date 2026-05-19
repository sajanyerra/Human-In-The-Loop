import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.notifications.base import AbstractChannelProvider


class EmailProvider(AbstractChannelProvider):
    def send(self, approval: dict | None, message: str, base_url: str = "http://localhost:3000") -> bool:
        smtp_host = os.environ.get("HITL_SMTP_HOST")
        smtp_port = int(os.environ.get("HITL_SMTP_PORT", "587"))
        smtp_user = os.environ.get("HITL_SMTP_USER", "")
        smtp_pass = os.environ.get("HITL_SMTP_PASS", "")
        from_addr = os.environ.get("HITL_EMAIL_FROM", "approvals@localhost")

        if not smtp_host:
            raise ValueError("HITL_SMTP_HOST is not configured")

        to_addr = os.environ.get("HITL_EMAIL_TO", from_addr)

        if approval is not None:
            subject = f"[HITL] New Approval: {approval['title']}"
            html = self._build_approval_html(approval, base_url)
        else:
            subject = "[HITL] Test Notification"
            html = f"<p>{message}</p>"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = to_addr
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            return True

    def _build_approval_html(self, approval: dict, base_url: str) -> str:
        approval_id = approval["id"]
        detail_url = f"{base_url.rstrip('/')}/approvals/{approval_id}"

        risk_color = {"low": "#0f8044", "medium": "#b45b0e", "high": "#d62e3f"}.get(
            approval.get("risk_level", ""), "#6b7086"
        )

        facts = []
        try:
            raw = approval.get("key_facts", "[]")
            facts = json.loads(raw) if isinstance(raw, str) else raw
        except (json.JSONDecodeError, TypeError):
            pass

        facts_html = ""
        if facts:
            facts_html = "<ul>" + "".join([f"<li>{f}</li>" for f in facts[:5]]) + "</ul>"

        return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:20px;color:#10121a;">
  <div style="background:#fff;border:1px solid #e5e7ee;border-radius:10px;padding:28px;">
    <h1 style="font-size:1.2rem;margin:0 0 12px;color:#10121a;">{approval['title']}</h1>
    <p style="font-size:0.95rem;color:#6b7086;line-height:1.6;margin:0 0 16px;">{approval['human_summary']}</p>
    <div style="margin-bottom:16px;">
      <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;background:#eaf7ef;color:{risk_color};margin-right:8px;">
        {approval.get('risk_level', 'N/A').upper()}
      </span>
      <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:0.72rem;font-weight:600;background:#f3f4f8;color:#6b7086;">
        {approval.get('recommended_action', 'N/A')}
      </span>
    </div>
    {facts_html}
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
