"""Authentication routes: candidate registration, candidate login, admin login, logout."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from backend import _safe_next_url
from backend.auth import hash_password, verify_password
from backend.validators import validate_login_form, validate_registration_form
from database.db import execute_query, fetch_one

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle candidate account registration."""
    if session.get("role") == "user":
        return redirect(url_for("user.dashboard"))

    form_data = {}
    errors = {}

    if request.method == "POST":
        cleaned, errors = validate_registration_form(request.form)
        form_data = {k: v for k, v in cleaned.items() if k not in ("password", "confirm_password")}

        if not errors:
            existing = fetch_one("SELECT id FROM users WHERE email = %s", (cleaned["email"],))
            if existing:
                errors["email"] = "An account with this email already exists."

        if not errors:
            execute_query(
                """
                INSERT INTO users (
                    full_name, email, password_hash, phone, location,
                    education, skills, experience_level, languages
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    cleaned["full_name"],
                    cleaned["email"],
                    hash_password(cleaned["password"]),
                    cleaned["phone"] or None,
                    cleaned["location"] or None,
                    cleaned["education"] or None,
                    cleaned["skills"] or None,
                    cleaned["experience_level"],
                    cleaned["languages"] or None,
                ),
            )
            flash("Account created successfully! Please log in to continue.", "success")
            return redirect(url_for("auth.login"))

        flash("Please fix the highlighted errors below.", "danger")

    return render_template("auth/register.html", form_data=form_data, errors=errors)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle candidate login."""
    if session.get("role") == "user":
        return redirect(url_for("user.dashboard"))

    form_data = {}
    errors = {}

    if request.method == "POST":
        cleaned, errors = validate_login_form(request.form)
        form_data = {"email": cleaned["email"]}

        if not errors:
            user = fetch_one(
                "SELECT id, full_name, email, password_hash FROM users WHERE email = %s",
                (cleaned["email"],),
            )
            if not user or not verify_password(user["password_hash"], cleaned["password"]):
                flash("Invalid email or password.", "danger")
                return render_template("auth/login.html", form_data=form_data, errors=errors), 401

            csrf_token = session.get("_csrf_token")
            session.clear()
            if csrf_token:
                session["_csrf_token"] = csrf_token
            session["role"] = "user"
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]

            flash(f"Welcome back, {user['full_name']}!", "success")
            next_target = _safe_next_url(request.args.get("next") or request.form.get("next"))
            return redirect(next_target or url_for("user.dashboard"))

        flash("Please provide a valid email and password.", "danger")

    return render_template("auth/login.html", form_data=form_data, errors=errors)


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Handle administrator login."""
    if session.get("role") == "admin":
        return redirect(url_for("admin.dashboard"))

    form_data = {}
    errors = {}

    if request.method == "POST":
        cleaned, errors = validate_login_form(request.form)
        form_data = {"email": cleaned["email"]}

        if not errors:
            admin = fetch_one(
                "SELECT id, full_name, email, password_hash, role_title FROM admins WHERE email = %s",
                (cleaned["email"],),
            )
            if not admin or not verify_password(admin["password_hash"], cleaned["password"]):
                flash("Invalid administrator email or password.", "danger")
                return (
                    render_template("auth/admin_login.html", form_data=form_data, errors=errors),
                    401,
                )

            csrf_token = session.get("_csrf_token")
            session.clear()
            if csrf_token:
                session["_csrf_token"] = csrf_token
            session["role"] = "admin"
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["full_name"]
            session["admin_email"] = admin["email"]
            session["admin_title"] = admin["role_title"]

            flash(f"Welcome, {admin['full_name']}!", "success")
            next_target = _safe_next_url(request.args.get("next") or request.form.get("next"))
            return redirect(next_target or url_for("admin.dashboard"))

        flash("Please provide valid administrator credentials.", "danger")

    return render_template("auth/admin_login.html", form_data=form_data, errors=errors)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Log out current candidate or administrator."""
    role = session.get("role")
    session.clear()
    flash("You have been logged out securely.", "info")
    if role == "admin":
        return redirect(url_for("auth.admin_login"))
    return redirect(url_for("main.home"))
