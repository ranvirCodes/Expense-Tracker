import re

USERNAME_MIN_LENGTH = 5
USERNAME_MAX_LENGTH = 50
USERNAME_MIN_LETTERS = 3
PASSWORD_MIN_LENGTH = 6
MIN_CATEGORIES = 3

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_username_format(username):
    """Return an error message, or None if the username follows the rules."""
    if len(re.findall(r"[A-Za-z]", username)) < USERNAME_MIN_LETTERS:
        return f"Username must contain at least {USERNAME_MIN_LETTERS} letters (A-Z or a-z)."
    if len(username) < USERNAME_MIN_LENGTH:
        return f"Username must be at least {USERNAME_MIN_LENGTH} characters."
    if len(username) > USERNAME_MAX_LENGTH:
        return f"Username cannot exceed {USERNAME_MAX_LENGTH} characters."
    return None


def validate_email_format(email):
    if not EMAIL_PATTERN.match(email):
        return "Please enter a valid email address."
    return None


def validate_password(password, confirm=None):
    """Pass confirm to also check that both entries match."""
    if not password:
        return "Please enter a password."
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"Password must be at least {PASSWORD_MIN_LENGTH} characters."
    if confirm is not None and password != confirm:
        return "Passwords do not match."
    return None