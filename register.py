import copy
from datetime import datetime

import streamlit as st

from db_utils import check_email_exists, check_username_exists, save_user_to_database
from utils import DEBUG, send_email_otp, verify_email_otp
from validators import (
    MIN_CATEGORIES,
    validate_email_format,
    validate_password,
    validate_username_format,
)

RESEND_COOLDOWN_SECONDS = 30

AVAILABLE_CATEGORIES = [
    "Food", "Transport", "Shopping", "Entertainment", "Bills",
    "Healthcare", "Education", "Travel", "Groceries", "Rent",
    "Utilities", "Insurance", "Other",
]

# Everything the signup flow keeps in session state. app.py merges this into its own defaults.
# Widget keys (the *_input entries and category_input) are dropped by Streamlit whenever their
# widget is not on screen, so the values that must survive a page change are also kept in
# form_data and selected_categories.
SIGNUP_STATE_DEFAULTS = {
    "current_step": "registration",
    "username_input": "",
    "username_valid": None,
    "username_message": "",
    "email_input": "",
    "email_valid": None,
    "email_message": "",
    "password_input": "",
    "confirm_password": "",
    "category_input": [],
    "selected_categories": [],
    "form_data": {"username": "", "email": "", "password": ""},
    "otp_input": "",
    "otp_attempts": 0,
    "otp_timestamp": None,
    "otp_sent": False,
    "generated_email_otp": None,
    "email_otp_verified": False,
}


def reset_signup_state():
    for key, value in SIGNUP_STATE_DEFAULTS.items():
        st.session_state[key] = copy.deepcopy(value)


def go_to_login():
    reset_signup_state()
    st.session_state.auth_mode = "login"


def back_to_signup():
    """Return to the form with the username and email already filled in."""
    data = st.session_state.form_data
    st.session_state.username_input = data["username"]
    st.session_state.email_input = data["email"]
    st.session_state.category_input = list(st.session_state.selected_categories)
    st.session_state.current_step = "registration"
    st.session_state.email_otp_verified = False
    st.session_state.otp_attempts = 0
    st.session_state.otp_input = ""
    st.session_state.generated_email_otp = None
    st.session_state.otp_sent = False


def validate_username():
    username = st.session_state.username_input.strip()
    if not username:
        st.session_state.username_valid = None
        st.session_state.username_message = ""
        return

    error = validate_username_format(username)
    if error is None and check_username_exists(username):
        error = "Username already taken."

    st.session_state.username_valid = error is None
    st.session_state.username_message = error or "Username available."


def validate_email():
    email = st.session_state.email_input.strip()
    if not email:
        st.session_state.email_valid = None
        st.session_state.email_message = ""
        return

    error = validate_email_format(email)
    if error is None and check_email_exists(email):
        error = "Email already registered."

    st.session_state.email_valid = error is None
    st.session_state.email_message = error or "Email looks good."


def show_field_status(field):
    message = st.session_state[f"{field}_message"]
    if not message:
        return
    if st.session_state[f"{field}_valid"]:
        st.success(message)
    else:
        st.error(message)


def collect_signup_errors(password, confirm_password, selected):
    errors = []
    if not st.session_state.username_valid:
        errors.append("Please enter a valid, unique username.")
    if not st.session_state.email_valid:
        errors.append("Please enter a valid email address.")

    password_error = validate_password(password, confirm_password)
    if password_error:
        errors.append(password_error)

    if len(selected) < MIN_CATEGORIES:
        errors.append(f"Please select at least {MIN_CATEGORIES} categories.")
    return errors


def render_signup():
    st.title("Create Account")
    st.write("Join us today!")

    _, back_col = st.columns([4, 1])
    back_col.button("Back to Login", use_container_width=True, on_click=go_to_login)

    st.divider()

    st.text_input(
        "Username",
        key="username_input",
        on_change=validate_username,
        placeholder="Enter username",
        help="5-50 characters, with at least 3 letters.",
    )
    show_field_status("username")

    st.text_input(
        "Email",
        key="email_input",
        on_change=validate_email,
        placeholder="Enter email address",
    )
    show_field_status("email")

    password = st.text_input(
        "Password", type="password", key="password_input", placeholder="Min 6 characters"
    )
    confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")

    if password and confirm_password:
        problem = validate_password(password, confirm_password)
        if problem:
            st.warning(problem)

    st.subheader(f"Select at least {MIN_CATEGORIES} categories")
    st.caption("These are the categories you can track expenses against. You can change them later.")
    selected = st.multiselect(
        "Categories", options=AVAILABLE_CATEGORIES, key="category_input"
    )

    if not st.button("Create Account", type="primary", use_container_width=True):
        return

    errors = collect_signup_errors(password, confirm_password, selected)
    if errors:
        for error in errors:
            st.error(error)
        return

    st.session_state.selected_categories = list(selected)
    st.session_state.form_data = {
        "username": st.session_state.username_input.strip(),
        "email": st.session_state.email_input.strip().lower(),
        "password": password,
    }

    if send_email_otp(st.session_state.form_data["email"]):
        st.session_state.current_step = "email_otp"
        st.rerun()


def resend_otp():
    sent_at = st.session_state.otp_timestamp
    if sent_at:
        wait = RESEND_COOLDOWN_SECONDS - (datetime.now() - sent_at).total_seconds()
        if wait > 0:
            st.warning(f"Please wait {int(wait) + 1} seconds before requesting another OTP.")
            return

    st.session_state.otp_attempts = 0
    send_email_otp(st.session_state.form_data["email"])


def render_otp_verification():
    data = st.session_state.form_data

    st.title("Verify Your Email")
    st.write(f"An OTP has been sent to: **{data['email']}**")
    st.info("Check your inbox (and spam folder) for the code.")

    # The "OTP sent" message from send_email_otp disappears on rerun, so debug mode shows it here.
    if DEBUG:
        st.info(f"Debug mode - OTP: {st.session_state.generated_email_otp}")

    if st.session_state.email_otp_verified:
        render_registration_summary(data)
        return

    otp_col, verify_col, resend_col = st.columns([2, 1, 1])
    otp_col.text_input(
        "Enter OTP", key="otp_input", placeholder="Enter 6-digit OTP", type="password"
    )
    verify_clicked = verify_col.button("Verify", use_container_width=True)
    resend_clicked = resend_col.button("Resend OTP", use_container_width=True)

    if verify_clicked:
        otp = st.session_state.otp_input.strip()
        if not otp:
            st.warning("Please enter the OTP.")
        else:
            verified, message = verify_email_otp(otp)
            if verified:
                st.rerun()
            else:
                st.error(message)

    if resend_clicked:
        resend_otp()

    st.button("Back to Sign Up", on_click=back_to_signup)


def render_registration_summary(data):
    st.success("Email verified successfully!")
    st.info(f"Username: {data['username']}")
    st.info(f"Selected categories: {', '.join(st.session_state.selected_categories)}")

    if not st.button("Complete Registration", type="primary", use_container_width=True):
        return

    created = save_user_to_database(
        data["username"],
        data["email"],
        data["password"],
        st.session_state.selected_categories,
    )
    if created:
        data["password"] = ""
        st.session_state.current_step = "success"
        st.rerun()
    else:
        st.error("Could not create the account. The username or email may have just been taken.")


def render_success():
    data = st.session_state.form_data

    st.balloons()
    st.title("Registration Successful!")
    st.success(f"Welcome, **{data['username']}**!")
    st.info(f"Account created with email: {data['email']}")
    st.info(f"Selected categories: {', '.join(st.session_state.selected_categories)}")

    st.divider()
    st.write("You can now log in to your account.")
    st.button("Go to Login", type="primary", use_container_width=True, on_click=go_to_login)