import os
import secrets
import smtplib
from email.message import EmailMessage
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_SERVICE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
SELAR_WEBHOOK_SECRET = os.environ.get("SELAR_WEBHOOK_SECRET", "")

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ["SMTP_USER"]
SMTP_PASS = os.environ["SMTP_PASS"]
FROM_EMAIL = os.environ.get("FROM_EMAIL", SMTP_USER)


def generate_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    part1 = "".join(secrets.choice(alphabet) for _ in range(4))
    part2 = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"INVPRO-{part1}-{part2}"


def insert_pro_code(code: str) -> None:
    url = f"{SUPABASE_URL}/rest/v1/pro_codes"
    headers = {
        "apikey": SUPABASE_SERVICE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }
    payload = {"code": code, "is_used": False, "used_by_email": None}
    resp = requests.post(url, headers=headers, json=payload, timeout=15)
    resp.raise_for_status()


def send_code_email(buyer_email: str, code: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Your InvoicePro Activation Code"
    msg["From"] = FROM_EMAIL
    msg["To"] = buyer_email
    msg.set_content(
        f"Thanks for upgrading to InvoicePro!\n\n"
        f"Your one-time Pro activation code is:\n{code}\n\n"
        f"1. Log in at https://invoicepro-smoky.vercel.app\n"
        f"2. Paste the code under 'Have a Pro Access Code?'\n"
        f"3. Tap 'Activate Pro'\n\n"
        f"This code is single-use and tied to your account."
    )
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)


@app.route("/api/selar", methods=["POST"])
def selar_webhook():
    if SELAR_WEBHOOK_SECRET:
        provided = request.headers.get("x-selar-signature") or request.args.get("secret", "")
        if provided != SELAR_WEBHOOK_SECRET:
            return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    event = str(data.get("event") or "").lower()
    payload = data.get("data") if isinstance(data.get("data"), dict) else data
    
