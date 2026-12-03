import copy
import sqlite3
import time

import streamlit as st

from auth_guard import is_logged_in
from db_utils import (
    get_user_by_email,
    get_user_by_username,
    init_database,
    update_password,
)
from modules.add_expense import render_add_expense
from modules.categories import render_categories
from modules.charts import render_charts
from modules.dashboard import render_home
from modules.expenses import render_expenses
from modules.profile import render_profile
from modules.register import (
    render_otp_verification,
    render_signup,
    render_success,
)
from utils import send_password_reset_email, verify_password, verify_reset_otp

# set_page_config has to be the first Streamlit call in the script.
st.set_page_config(page_title="Expense Tracker", page_icon="💰", layout="wide")

# The lockout lives in session state, so refreshing the page resets it.
# It slows down casual guessing but is not a substitute for server-side limits.
MAX_LOGIN_ATTEMPTS = 3
LOCKOUT_SECONDS = 60
MIN_PASSWORD_LENGTH = 6

CUSTOM_CSS = """
<style>
    /* Hide the default Streamlit menu and footer */
    #MainMenu, footer { visibility: hidden; }

    .stApp, .stApp > header, .stApp > section, .main, .main > div {
        background: transparent !important;
    }

    .main > div { padding: 1rem 1rem 3rem 1rem !important; }

    .auth-title {
        text-align: center;
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
    }

    .auth-subtitle {
        text-align: center;
        opacity: 0.7;
        font-size: 0.95rem;
        margin-bottom: 1.5rem;
    }

    div[data-testid="stMetric"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        box-shadow: none !important;
    }

    div[data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 600 !important;
    }

    .stAlert { border-radius: 8px !important; }

    @media (max-width: 768px) {
        .main > div { padding: 0.5rem 0.5rem 2rem 0.5rem !important; }
    }
</style>
"""

# Every key the pages read from session state. Values are deep-copied per session
# so mutable defaults (form_data, selected_categories) are never shared.
SESSION_DEFAULTS = {
    "auth_mode": "login",
    "logged_in": False,
    "current_user": None,
    "login_attempts": 0,
    "locked_until": 0.0,
    "flash_message": None,
    "current_page": "home",
    "current_step": "registration",
    "username_input": "",
    "username_valid": None,
    "username_message": "",
    "email_input": "",
    "email_valid": None,
    "email_message": "",
    "form_data": {"username": "", "email": "", "password": ""},
    "selected_categories": [],
    "otp_input": "",
    "otp_attempts": 0,
    "otp_timestamp": None,
    "otp_sent": False,
    "generated_email_otp": None,
    "email_otp_verified": False,
    "edit_mode": False,
    "editing_expense_id": None,
    "forgot_password_mode": False,
    "reset_step": "enter_email",
    "reset_otp": None,
    "reset_otp_timestamp": None,
    "reset_otp_attempts": 0,
    "reset_otp_verified": False,
    "reset_user_id": None,
    "reset_username": None,
    "reset_email": None,
    "pending_new_email": None,
    "new_email_step": "enter_email",
    "email_otp_attempts": 0,
}

NAV_ITEMS = [
    ("📊 Dashboard", "home"),
    ("💳 Expenses", "expenses"),
    ("➕ Add Expense", "add"),
    ("📁 Categories", "categories"),
    ("📈 Analytics", "charts"),
    ("⚙️ Settings", "profile"),
]

PAGES = {
    "home": render_home,
    "expenses": render_expenses,
    "add": render_add_expense,
    "categories": render_categories,
    "charts": render_charts,
    "profile": render_profile,
}


# Create the tables once per server process instead of on every rerun.
@st.cache_resource
def setup_database():
    return init_database()


def init_session_state():
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = copy.deepcopy(value)


def inject_custom_css():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def login_user(username, password):
    """Check credentials and apply the lockout. Returns (success, message)."""
    seconds_left = st.session_state.locked_until - time.time()
    if seconds_left > 0:
        return False, f"Too many failed attempts. Try again in {int(seconds_left) + 1} seconds."

    try:
        user = get_user_by_username(username)
    except sqlite3.Error:
        return False, "Could not reach the database. Please try again."

    if user and verify_password(password, user["password"]):
        st.session_state.logged_in = True
        st.session_state.current_user = {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
        }
        st.session_state.login_attempts = 0
        st.session_state.locked_until = 0.0
        return True, "Login successful."

    st.session_state.login_attempts += 1
    if st.session_state.login_attempts >= MAX_LOGIN_ATTEMPTS:
        st.session_state.login_attempts = 0
        st.session_state.locked_until = time.time() + LOCKOUT_SECONDS
        return False, f"Too many failed attempts. Try again in {LOCKOUT_SECONDS} seconds."
    return False, "Invalid username or password."


def logout_user():
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.auth_mode = "login"
    st.session_state.current_page = "home"
    st.rerun()


def exit_password_reset(message=None):
    """Leave the reset flow, clear its state and optionally flash a message on the login form."""
    st.session_state.forgot_password_mode = False
    st.session_state.reset_step = "enter_email"
    st.session_state.reset_otp = None
    st.session_state.reset_otp_verified = False
    st.session_state.flash_message = message
    st.rerun()


def render_reset_email_step():
    with st.form("forgot_form"):
        email = st.text_input("Email", placeholder="Enter your registered email")
        send_col, back_col = st.columns(2)
        send = send_col.form_submit_button("Send OTP", type="primary", use_container_width=True)
        back = back_col.form_submit_button("Back", use_container_width=True)

    if back:
        exit_password_reset()

    if not send:
        return

    email = email.strip()
    if not email:
        st.warning("Please enter your email.")
        return

    user = get_user_by_email(email)
    if not user:
        st.error("No account found with this email.")
        return

    st.session_state.reset_user_id = user["id"]
    st.session_state.reset_username = user["username"]
    st.session_state.reset_otp_attempts = 0
    st.session_state.reset_otp_verified = False
    send_password_reset_email(email)
    st.session_state.reset_step = "verify_otp"
    st.rerun()


def render_reset_otp_step():
    st.info("An OTP has been sent to your email.")

    otp_col, verify_col, resend_col = st.columns([2, 1, 1])
    otp = otp_col.text_input("Enter OTP", type="password", placeholder="6-digit OTP")

    if verify_col.button("Verify", use_container_width=True):
        if not otp:
            st.warning("Enter the OTP.")
        else:
            verified, message = verify_reset_otp(otp)
            if verified:
                st.session_state.reset_step = "set_new_password"
                st.rerun()
            else:
                st.error(message)

    if resend_col.button("Resend", use_container_width=True):
        st.session_state.reset_otp_attempts = 0
        send_password_reset_email(st.session_state.reset_email)
        st.rerun()

    if st.button("Back"):
        exit_password_reset()


def render_reset_password_step():
    # Stops anyone reaching this step without having verified the OTP.
    if not st.session_state.reset_otp_verified:
        st.session_state.reset_step = "enter_email"
        st.rerun()

    st.write(f"Set a new password for **{st.session_state.reset_username}**")

    with st.form("reset_form"):
        new_password = st.text_input(
            "New Password",
            type="password",
            placeholder=f"Min {MIN_PASSWORD_LENGTH} characters",
        )
        confirm = st.text_input("Confirm Password", type="password")
        save_col, cancel_col = st.columns(2)
        save = save_col.form_submit_button("Reset Password", type="primary", use_container_width=True)
        cancel = cancel_col.form_submit_button("Cancel", use_container_width=True)

    if cancel:
        exit_password_reset()

    if not save:
        return

    if len(new_password) < MIN_PASSWORD_LENGTH:
        st.error(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    elif new_password != confirm:
        st.error("Passwords don't match.")
    elif update_password(st.session_state.reset_user_id, new_password):
        exit_password_reset("Password reset successfully. You can log in now.")
    else:
        st.error("Failed to reset password.")


def render_forgot_password():
    st.markdown('<p class="auth-subtitle">Reset your password</p>', unsafe_allow_html=True)

    step = st.session_state.reset_step
    if step == "verify_otp":
        render_reset_otp_step()
    elif step == "set_new_password":
        render_reset_password_step()
    else:
        render_reset_email_step()


def render_login_form():
    st.markdown(
        '<p class="auth-subtitle">Welcome back. Please log in to your account.</p>',
        unsafe_allow_html=True,
    )

    if st.session_state.flash_message:
        st.success(st.session_state.flash_message)
        st.session_state.flash_message = None

    with st.form("login_form"):
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        login_col, signup_col = st.columns(2)
        submitted = login_col.form_submit_button("Login", type="primary", use_container_width=True)
        go_to_signup = signup_col.form_submit_button("Sign Up", use_container_width=True)

    if go_to_signup:
        st.session_state.auth_mode = "signup"
        st.rerun()

    if submitted:
        if not (username and password):
            st.warning("Please fill in all fields.")
        else:
            success, message = login_user(username, password)
            if success:
                st.rerun()
            else:
                st.error(message)

    if st.button("Forgot Password?"):
        st.session_state.forgot_password_mode = True
        st.session_state.reset_step = "enter_email"
        st.rerun()


def render_auth_form():
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown('<h1 class="auth-title">💰 Expense Tracker</h1>', unsafe_allow_html=True)
        if st.session_state.forgot_password_mode:
            render_forgot_password()
        else:
            render_login_form()


def render_sidebar():
    user = st.session_state.current_user

    with st.sidebar:
        st.markdown("### 💰 Expense Tracker")
        st.divider()

        st.caption("USER")
        st.write(f"**{user['username']}**")
        st.caption(user["email"])
        st.divider()

        st.caption("NAVIGATION")
        for label, page in NAV_ITEMS:
            is_active = st.session_state.current_page == page
            if st.button(
                label,
                key=f"nav_{page}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.current_page = page
                # Leaving the Expenses page cancels any edit in progress.
                if page != "expenses":
                    st.session_state.edit_mode = False
                    st.session_state.editing_expense_id = None
                st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            logout_user()


def main():
    init_session_state()
    inject_custom_css()
    setup_database()

    if is_logged_in():
        render_sidebar()
        PAGES.get(st.session_state.current_page, render_home)()
        return

    if st.session_state.auth_mode == "login":
        render_auth_form()
        return

    # Signup flow: registration -> email OTP -> success.
    signup_steps = {
        "registration": render_signup,
        "email_otp": render_otp_verification,
        "success": render_success,
    }
    signup_steps.get(st.session_state.current_step, render_signup)()


if __name__ == "__main__":
    main()