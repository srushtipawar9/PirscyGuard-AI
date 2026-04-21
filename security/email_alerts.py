# ============================================================
# PiracyGuard AI - Email Alert System
# File: security/email_alerts.py
# Purpose: Send email alerts for security events
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

import smtplib
import json
import os
import sqlite3
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta

CONFIG_FILE = "../email_config.json"
DB_PATH     = "../piracyguard.db"

DEFAULT_CONFIG = {
    "smtp_server"  : "smtp.gmail.com",
    "smtp_port"    : 587,
    "sender_email" : "your_email@gmail.com",
    "sender_password": "your_app_password",
    "alert_email"  : "admin@yourcompany.com",
    "alerts_enabled": True,
    "alert_on_block"   : True,
    "alert_on_restrict": True,
    "alert_on_expiry"  : True
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    with open(CONFIG_FILE, "w") as f:
        json.dump(DEFAULT_CONFIG, f, indent=2)
    print(f"Created {CONFIG_FILE}")
    print("Edit it with your email settings")
    return DEFAULT_CONFIG

def send_email(subject, body, config=None):
    if config is None:
        config = load_config()
    if not config.get("alerts_enabled"):
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = config["sender_email"]
        msg["To"]      = config["alert_email"]
        html_body = f"""
        <html><body>
        <div style="font-family:Arial;padding:20px;
                    background:#0d1117;color:#c9d1d9">
            <h2 style="color:#58a6ff">
                PiracyGuard AI Alert
            </h2>
            <div style="background:#161b22;
                        padding:16px;
                        border-radius:8px;
                        border:1px solid #30363d">
                {body}
            </div>
            <p style="color:#8b949e;font-size:12px">
                Sent by PiracyGuard AI v2.0<br>
                {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            </p>
        </div>
        </body></html>
        """
        msg.attach(MIMEText(html_body, "html"))
        with smtplib.SMTP(
            config["smtp_server"],
            config["smtp_port"]
        ) as server:
            server.starttls()
            server.login(
                config["sender_email"],
                config["sender_password"]
            )
            server.sendmail(
                config["sender_email"],
                config["alert_email"],
                msg.as_string()
            )
        print(f"Alert sent: {subject}")
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_piracy_alert(detection_result):
    config = load_config()
    action = detection_result.get("action","UNKNOWN")
    if action == "BLOCK" and not config.get(
        "alert_on_block"
    ):
        return
    if action == "RESTRICT" and not config.get(
        "alert_on_restrict"
    ):
        return
    score = detection_result.get("piracy_score", 0)
    color = "#f85149" if action == "BLOCK" else "#ffa657"
    body = f"""
        <h3 style="color:{color}">
            {action}: Piracy Detected
        </h3>
        <p>Piracy Score: <strong>{score}%</strong></p>
        <p>Action Taken: <strong>{action}</strong></p>
        <p>Time: {datetime.now().strftime(
            '%Y-%m-%d %H:%M:%S'
        )}</p>
        <p>Details: {json.dumps(
            detection_result.get('details', {}),
            indent=2
        )}</p>
    """
    send_email(
        f"PiracyGuard ALERT: {action} - "
        f"Piracy Score {score}%",
        body,
        config
    )

def check_expiring_licenses():
    config = load_config()
    if not config.get("alert_on_expiry"):
        return
    try:
        conn   = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        week_later = (
            datetime.now() + timedelta(days=7)
        ).isoformat()
        cursor.execute("""
            SELECT id, email, license_type, expires_at
            FROM licenses
            WHERE expires_at <= ?
            AND is_active=1 AND is_revoked=0
        """, (week_later,))
        expiring = cursor.fetchall()
        conn.close()
        for lic in expiring:
            lid, email, ltype, expires = lic
            body = f"""
                <h3 style="color:#e3b341">
                    License Expiring Soon
                </h3>
                <p>Email: <strong>{email}</strong></p>
                <p>Type: <strong>{ltype}</strong></p>
                <p>License ID: <strong>{lid}</strong></p>
                <p>Expires: <strong>{expires[:10]}</strong></p>
                <p>Please renew to continue protection.</p>
            """
            send_email(
                f"License Expiring: {email}",
                body,
                config
            )
    except Exception as e:
        print(f"Expiry check error: {e}")

if __name__ == "__main__":
    print("Testing email configuration...")
    config = load_config()
    print(f"Config loaded from {CONFIG_FILE}")
    print(f"Alerts enabled: {config['alerts_enabled']}")
    print(f"Sending to: {config['alert_email']}")
    result = send_email(
        "PiracyGuard Test Alert",
        "<h3>Test email from PiracyGuard AI</h3>"
        "<p>Email alerts are working correctly!</p>",
        config
    )
    if result:
        print("Test email sent successfully!")
    else:
        print("Email failed - check email_config.json")

