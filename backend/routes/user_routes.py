"""Candidate routes: dashboard, profile management, job application, and status tracking."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from backend.auth import login_required
from backend.validators import (
    VALID_APPLICATION_STATUSES,
    clean_str,
    validate_application_form,
    validate_profile_form,
)
from database.db import DatabaseError, execute_query, fetch_all, fetch_one

user_bp = Blueprint("user", __name__)


@user_bp.route("/user/dashboard")
@login_required
def dashboard():
    """Display candidate dashboard with KPI cards, recent applications, and matching jobs."""
    user_id = session["user_id"]
    user = fetch_one(
        """
        SELECT id, full_name, email, phone, location, education,
               skills, experience_level, languages, bio, resume_url, created_at
        FROM users
        WHERE id = %s
        """,
        (user_id,),
    )
    if not user:
        session.clear()
        flash("Your account session is no longer valid.", "warning")
        return redirect(url_for("auth.login"))

    stats = fetch_one(
        """
        SELECT
            COUNT(*) AS total_applied,
            SUM(CASE WHEN status IN ('Pending', 'Reviewed') THEN 1 ELSE 0 END) AS in_review,
            SUM(CASE WHEN status IN ('Shortlisted', 'Interview') THEN 1 ELSE 0 END) AS shortlisted,
            SUM(CASE WHEN status = 'Accepted' THEN 1 ELSE 0 END) AS accepted,
            SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected
        FROM applications
        WHERE user_id = %s
        """,
        (user_id,),
    ) or {
        "total_applied": 0,
        "in_review": 0,
        "shortlisted": 0,
        "accepted": 0,
        "rejected": 0,
    }

    recent_applications = fetch_all(
        """
        SELECT a.id, a.job_id, a.status, a.applied_at, a.updated_at, a.admin_notes,
               j.title AS job_title, j.company, j.location, j.job_type, j.salary_range
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.user_id = %s
        ORDER BY a.applied_at DESC
        LIMIT 5
        """,
        (user_id,),
    )

    recommended_jobs = fetch_all(
        """
        SELECT j.id, j.title, j.company, j.location, j.job_type, j.salary_range, j.skills_required
        FROM jobs j
        WHERE j.is_active = 1
          AND j.id NOT IN (SELECT job_id FROM applications WHERE user_id = %s)
        ORDER BY j.created_at DESC
        LIMIT 4
        """,
        (user_id,),
    )

    profile_fields = [
        user.get("phone"),
        user.get("location"),
        user.get("education"),
        user.get("skills"),
        user.get("languages"),
        user.get("bio"),
    ]
    completed_count = sum(1 for item in profile_fields if item)
    profile_completion = int((completed_count / len(profile_fields)) * 100)

    return render_template(
        "user/dashboard.html",
        user=user,
        stats=stats,
        recent_applications=recent_applications,
        recommended_jobs=recommended_jobs,
        profile_completion=profile_completion,
    )


@user_bp.route("/user/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update candidate profile and resume summary."""
    user_id = session["user_id"]
    user = fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))
    if not user:
        abort(404)

    errors = {}
    form_data = user

    if request.method == "POST":
        cleaned, errors = validate_profile_form(request.form)
        form_data = {**user, **cleaned}

        if not errors:
            execute_query(
                """
                UPDATE users
                SET full_name = %s, phone = %s, location = %s, education = %s,
                    skills = %s, experience_level = %s, languages = %s,
                    bio = %s, resume_url = %s
                WHERE id = %s
                """,
                (
                    cleaned["full_name"],
                    cleaned["phone"] or None,
                    cleaned["location"] or None,
                    cleaned["education"] or None,
                    cleaned["skills"] or None,
                    cleaned["experience_level"],
                    cleaned["languages"] or None,
                    cleaned["bio"] or None,
                    cleaned["resume_url"] or None,
                    user_id,
                ),
            )
            session["user_name"] = cleaned["full_name"]
            flash("Your profile has been updated.", "success")
            return redirect(url_for("user.profile"))

        flash("Please fix the errors in your profile form.", "danger")

    return render_template("user/profile.html", user=form_data, errors=errors)


@user_bp.route("/user/applications")
@login_required
def applications():
    """List all job applications submitted by the logged-in candidate."""
    user_id = session["user_id"]
    status_filter = clean_str(request.args.get("status"))

    query = """
        SELECT a.*, j.title AS job_title, j.company, j.location, j.job_type, j.salary_range
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.user_id = %s
    """
    params: list = [user_id]
    if status_filter and status_filter in VALID_APPLICATION_STATUSES:
        query += " AND a.status = %s"
        params.append(status_filter)

    query += " ORDER BY a.applied_at DESC"
    apps = fetch_all(query, tuple(params))

    return render_template(
        "user/applications.html",
        applications=apps,
        status_filter=status_filter,
        statuses=VALID_APPLICATION_STATUSES,
    )


@user_bp.route("/jobs/<int:job_id>/apply", methods=["POST"])
@login_required
def apply_job(job_id: int):
    """Submit a job application for the logged-in candidate."""
    user_id = session["user_id"]
    job = fetch_one("SELECT * FROM jobs WHERE id = %s AND is_active = 1", (job_id,))
    if not job:
        abort(404)

    existing = fetch_one(
        "SELECT id FROM applications WHERE job_id = %s AND user_id = %s",
        (job_id, user_id),
    )
    if existing:
        flash("You have already applied for this position.", "info")
        return redirect(url_for("main.job_detail", job_id=job_id))

    cleaned, errors = validate_application_form(request.form)
    if errors:
        user_profile = fetch_one(
            "SELECT full_name, email, phone, location, education, skills, resume_url FROM users WHERE id = %s",
            (user_id,),
        )
        related_jobs = fetch_all(
            """
            SELECT id, title, company, location, job_type, salary_range
            FROM jobs
            WHERE is_active = 1 AND category = %s AND id != %s
            ORDER BY created_at DESC
            LIMIT 3
            """,
            (job["category"], job_id),
        )
        flash("Please review your application details and fix the highlighted errors.", "danger")
        return (
            render_template(
                "job_detail.html",
                job=job,
                existing_application=None,
                user_profile=user_profile,
                related_jobs=related_jobs,
                form_data=cleaned,
                errors=errors,
            ),
            400,
        )

    try:
        execute_query(
            """
            INSERT INTO applications (
                job_id, user_id, cover_letter, expected_salary, availability, portfolio_link
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                job_id,
                user_id,
                cleaned["cover_letter"],
                cleaned["expected_salary"] or None,
                cleaned["availability"],
                cleaned["portfolio_link"] or None,
            ),
        )
    except DatabaseError:
        flash("You have already applied for this job.", "info")
        return redirect(url_for("main.job_detail", job_id=job_id))

    flash(f"Application submitted for {job['title']} at {job['company']}!", "success")
    return redirect(url_for("user.applications"))
