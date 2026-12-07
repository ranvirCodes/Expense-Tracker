import hashlib
import hmac
import os
import secrets
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

def get_config(key, default=None):
    """Read Streamlit Cloud Secrets, falling back to local .env."""
    try:
        value = st.secrets.get(key)
    except Exception:
        value = None

    if value is not None and value != "":
        return value

    return os.getenv(key, default)


DEBUG = str(get_config("DEBUG", "false")).lower() == "true"

MAX_OTP_ATTEMPTS = 3
EMAIL_OTP_VALID_MINUTES = 5
RESET_OTP_VALID_MINUTES = 10

HASH_SCHEME = "pbkdf2_sha256"
HASH_ITERATIONS = 600_000


def hash_password(password):
    """Return a salted PBKDF2 hash in the form scheme$iterations$salt$digest."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, HASH_ITERATIONS)
    return f"{HASH_SCHEME}${HASH_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    if stored_hash.startswith(f"{HASH_SCHEME}$"):
        _, iterations, salt_hex, digest_hex = stored_hash.split("$")
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(candidate.hex(), digest_hex)

    # Accounts created before salting stored a bare SHA-256 hex digest.
    legacy_digest = hashlib.sha256(password.encode()).hexdigest()
    return hmac.compare_digest(legacy_digest, stored_hash)


def generate_otp():
    return secrets.randbelow(900_000) + 100_000


def _send_mail(to_address, subject, body):
    """Send a plain-text email. Returns (sent, error_message)."""

    sender = get_config("EMAIL_SENDER")
    password = get_config("EMAIL_PASSWORD")

    if not sender or not password:
        return False, (
            "Email is not configured. "
            "Set EMAIL_SENDER and EMAIL_PASSWORD in Streamlit Secrets or .env."
        )

    message = MIMEText(body, "plain", "utf-8")
    message["From"] = sender
    message["To"] = to_address
    message["Subject"] = subject

    host = get_config("SMTP_SERVER", "smtp.gmail.com")
    port = int(get_config("SMTP_PORT", 587))

    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(message)

    except (smtplib.SMTPException, OSError) as error:
        return False, f"Failed to send email: {error}"

    return True, None


def _otp_email_body(intro, otp, valid_minutes):
    return (
        "Hello,\n\n"
        f"{intro}\n\n"
        f"Your OTP is: {otp}\n\n"
        f"This OTP is valid for {valid_minutes} minutes.\n\n"
        "If you didn't request this, please ignore this email.\n\n"
        "Regards,\n"
        "Expense Tracker Team"
    )


def _deliver_otp(email, otp, subject, body):
    """Email the OTP and report the outcome in the UI.

    Returns True if the user can continue (sent, or shown on screen in debug mode).
    """
    sent, error = _send_mail(email, subject, body)
    if sent:
        st.success(f"OTP sent to {email}.")
        return True

    st.error(error)
    if DEBUG:
        st.info(f"Debug mode - OTP: {otp}")
        return True
    return False


def send_email_otp(email):
    otp = generate_otp()
    st.session_state.generated_email_otp = otp
    st.session_state.otp_timestamp = datetime.now()
    st.session_state.otp_sent = True

    body = _otp_email_body(
        "Use this code to verify your email address for Expense Tracker.",
        otp,
        EMAIL_OTP_VALID_MINUTES,
    )
    return _deliver_otp(email, otp, "Your OTP for Expense Tracker", body)


def send_password_reset_email(email):
    otp = generate_otp()
    st.session_state.reset_otp = otp
    st.session_state.reset_otp_timestamp = datetime.now()
    st.session_state.reset_otp_verified = False
    st.session_state.reset_email = email

    body = _otp_email_body(
        "We received a request to reset your Expense Tracker password.",
        otp,
        RESET_OTP_VALID_MINUTES,
    )
    return _deliver_otp(email, otp, "Password reset - Expense Tracker", body)


def _check_otp(entered, *, otp_key, time_key, attempts_key, verified_key,
               valid_minutes, success_message):
    """Shared OTP check. The session keys say which flow (signup or reset) is verified."""
    state = st.session_state
    expected = state.get(otp_key)

    if expected is None:
        return False, "No OTP has been sent. Please request a new OTP."

    if state.get(attempts_key, 0) >= MAX_OTP_ATTEMPTS:
        return False, "Too many failed attempts. Please request a new OTP."

    sent_at = state.get(time_key)
    if sent_at and datetime.now() - sent_at > timedelta(minutes=valid_minutes):
        state[otp_key] = None
        return False, "OTP has expired. Please request a new OTP."

    try:
        entered_value = int(entered)
    except (TypeError, ValueError):
        return False, "Please enter a valid numeric OTP."

    if entered_value == expected:
        state[verified_key] = True
        return True, success_message

    state[attempts_key] = state.get(attempts_key, 0) + 1
    remaining = MAX_OTP_ATTEMPTS - state[attempts_key]
    return False, f"Invalid OTP. {remaining} attempts remaining."


def verify_email_otp(user_otp):
    return _check_otp(
        user_otp,
        otp_key="generated_email_otp",
        time_key="otp_timestamp",
        attempts_key="otp_attempts",
        verified_key="email_otp_verified",
        valid_minutes=EMAIL_OTP_VALID_MINUTES,
        success_message="Email verified successfully!",
    )


def verify_reset_otp(user_otp):
    return _check_otp(
        user_otp,
        otp_key="reset_otp",
        time_key="reset_otp_timestamp",
        attempts_key="reset_otp_attempts",
        verified_key="reset_otp_verified",
        valid_minutes=RESET_OTP_VALID_MINUTES,
        success_message="OTP verified successfully!",
    )