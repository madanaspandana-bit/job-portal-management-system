"""Authentication, password hashing, CSRF protection, and route access decorators."""

import hmac
import secrets
from functools import wraps
from flask import abort, flash, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Werkzeug's secure salted algorithm."""
    return generate_password_hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a plaintext password against a stored password hash."""
    if not password_hash or not plain_password:
        return False
    return check_password_hash(password_hash, plain_password)


def generate_csrf_token() -> str:
    """Return the session's CSRF token, creating one if absent."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token(submitted_token: str | None) -> bool:
    """Constant-time validation of submitted CSRF token against session token."""
    expected = session.get("_csrf_token")
    if not expected or not submitted_token:
        return False
    return hmac.compare_digest(expected, submitted_token)


def login_required(view_func):
    """Require an authenticated candidate user in session."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("role") != "user" or not session.get("user_id"):
            flash("Please log in as a candidate to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    """Require an authenticated administrator in session."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin" or not session.get("admin_id"):
            flash("Administrator login is required to access that section.", "warning")
            return redirect(url_for("auth.admin_login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def require_csrf():
    """Abort with 403 if CSRF validation fails on state-changing requests."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not validate_csrf_token(token):
            abort(403)
