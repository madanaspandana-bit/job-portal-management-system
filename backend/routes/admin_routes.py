"""Administrator routes: dashboard, job CRUD, and application management."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from backend.auth import admin_required
from backend.validators import (
    VALID_APPLICATION_STATUSES,
    VALID_JOB_TYPES,
    clean_str,
    validate_application_status_update,
    validate_job_form,
)
from database.db import execute_query, fetch_all, fetch_one

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render administrator dashboard with system KPIs and recent activity."""
    stats = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM jobs) AS total_jobs,
            (SELECT COUNT(*) FROM jobs WHERE is_active = 1) AS active_jobs,
            (SELECT COUNT(*) FROM users) AS total_users,
            (SELECT COUNT(*) FROM applications) AS total_applications,
            (SELECT COUNT(*) FROM applications WHERE status = 'Pending') AS pending_applications,
            (SELECT COUNT(*) FROM applications WHERE status IN ('Shortlisted', 'Interview')) AS shortlisted_applications,
            (SELECT COUNT(*) FROM applications WHERE status = 'Accepted') AS accepted_applications
        """
    ) or {
        "total_jobs": 0,
        "active_jobs": 0,
        "total_users": 0,
        "total_applications": 0,
        "pending_applications": 0,
        "shortlisted_applications": 0,
        "accepted_applications": 0,
    }

    recent_applications = fetch_all(
        """
        SELECT a.id, a.status, a.applied_at,
               u.full_name AS candidate_name, u.email AS candidate_email,
               j.title AS job_title, j.company
        FROM applications a
        JOIN users u ON a.user_id = u.id
        JOIN jobs j ON a.job_id = j.id
        ORDER BY a.applied_at DESC
        LIMIT 6
        """
    )

    recent_jobs = fetch_all(
        """
        SELECT j.id, j.title, j.company, j.location, j.job_type, j.is_active, j.created_at,
               COUNT(a.id) AS applicant_count
        FROM jobs j
        LEFT JOIN applications a ON j.id = a.job_id
        GROUP BY j.id
        ORDER BY j.created_at DESC
        LIMIT 6
        """
    )

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_applications=recent_applications,
        recent_jobs=recent_jobs,
    )


@admin_bp.route("/jobs")
@admin_required
def jobs():
    """List all jobs with applicant counts for administration."""
    q = clean_str(request.args.get("q"))
    status = clean_str(request.args.get("status"))

    conditions = ["1=1"]
    params: list = []

    if q:
        like_q = f"%{q}%"
        conditions.append("(j.title LIKE %s OR j.company LIKE %s OR j.location LIKE %s)")
        params.extend([like_q, like_q, like_q])

    if status == "active":
        conditions.append("j.is_active = 1")
    elif status == "closed":
        conditions.append("j.is_active = 0")

    where_sql = " AND ".join(conditions)
    jobs_data = fetch_all(
        f"""
        SELECT j.*, COUNT(a.id) AS applicant_count
        FROM jobs j
        LEFT JOIN applications a ON j.id = a.job_id
        WHERE {where_sql}
        GROUP BY j.id
        ORDER BY j.created_at DESC, j.id DESC
        """,
        tuple(params),
    )

    return render_template(
        "admin/jobs.html",
        jobs=jobs_data,
        q=q,
        status=status,
    )


@admin_bp.route("/jobs/new", methods=["GET", "POST"])
@admin_required
def create_job():
    """Create a new job posting."""
    form_data = {"is_active": 1, "job_type": "Full-Time"}
    errors = {}

    if request.method == "POST":
        cleaned, errors = validate_job_form(request.form)
        form_data = cleaned

        if not errors:
            execute_query(
                """
                INSERT INTO jobs (
                    admin_id, title, company, location, job_type, category,
                    experience_level, salary_range, skills_required,
                    description, responsibilities, requirements, application_deadline, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    session["admin_id"],
                    cleaned["title"],
                    cleaned["company"],
                    cleaned["location"],
                    cleaned["job_type"],
                    cleaned["category"],
                    cleaned["experience_level"],
                    cleaned["salary_range"],
                    cleaned["skills_required"],
                    cleaned["description"],
                    cleaned["responsibilities"] or None,
                    cleaned["requirements"] or None,
                    cleaned["application_deadline"],
                    cleaned["is_active"],
                ),
            )
            flash(f"Job '{cleaned['title']}' published successfully.", "success")
            return redirect(url_for("admin.jobs"))

        flash("Please fix the errors in the job posting form.", "danger")

    return render_template(
        "admin/job_form.html",
        mode="create",
        job=form_data,
        errors=errors,
        job_types=VALID_JOB_TYPES,
    )


@admin_bp.route("/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_job(job_id: int):
    """Edit an existing job posting."""
    job = fetch_one("SELECT * FROM jobs WHERE id = %s", (job_id,))
    if not job:
        abort(404)

    form_data = dict(job)
    if form_data.get("application_deadline"):
        form_data["application_deadline"] = str(form_data["application_deadline"])
    errors = {}

    if request.method == "POST":
        cleaned, errors = validate_job_form(request.form)
        form_data = {**form_data, **cleaned}

        if not errors:
            execute_query(
                """
                UPDATE jobs
                SET title = %s, company = %s, location = %s, job_type = %s,
                    category = %s, experience_level = %s, salary_range = %s,
                    skills_required = %s, description = %s, responsibilities = %s,
                    requirements = %s, application_deadline = %s, is_active = %s
                WHERE id = %s
                """,
                (
                    cleaned["title"],
                    cleaned["company"],
                    cleaned["location"],
                    cleaned["job_type"],
                    cleaned["category"],
                    cleaned["experience_level"],
                    cleaned["salary_range"],
                    cleaned["skills_required"],
                    cleaned["description"],
                    cleaned["responsibilities"] or None,
                    cleaned["requirements"] or None,
                    cleaned["application_deadline"],
                    cleaned["is_active"],
                    job_id,
                ),
            )
            flash(f"Job '{cleaned['title']}' updated successfully.", "success")
            return redirect(url_for("admin.jobs"))

        flash("Please fix the errors in the job posting form.", "danger")

    return render_template(
        "admin/job_form.html",
        mode="edit",
        job=form_data,
        errors=errors,
        job_types=VALID_JOB_TYPES,
    )


@admin_bp.route("/jobs/<int:job_id>/toggle", methods=["POST"])
@admin_required
def toggle_job(job_id: int):
    """Toggle a job between active and closed."""
    job = fetch_one("SELECT id, title, is_active FROM jobs WHERE id = %s", (job_id,))
    if not job:
        abort(404)

    new_state = 0 if job["is_active"] else 1
    execute_query("UPDATE jobs SET is_active = %s WHERE id = %s", (new_state, job_id))
    label = "activated" if new_state else "closed"
    flash(f"Job '{job['title']}' has been {label}.", "info")
    return redirect(url_for("admin.jobs"))


@admin_bp.route("/jobs/<int:job_id>/delete", methods=["POST"])
@admin_required
def delete_job(job_id: int):
    """Delete a job posting."""
    job = fetch_one("SELECT id, title FROM jobs WHERE id = %s", (job_id,))
    if not job:
        abort(404)

    execute_query("DELETE FROM jobs WHERE id = %s", (job_id,))
    flash(f"Job '{job['title']}' was deleted.", "success")
    return redirect(url_for("admin.jobs"))


@admin_bp.route("/applications")
@admin_required
def applications():
    """View and filter all candidate applications."""
    status_filter = clean_str(request.args.get("status"))
    job_filter = clean_str(request.args.get("job_id"))
    q = clean_str(request.args.get("q"))

    conditions = ["1=1"]
    params: list = []

    if status_filter and status_filter in VALID_APPLICATION_STATUSES:
        conditions.append("a.status = %s")
        params.append(status_filter)

    if job_filter.isdigit():
        conditions.append("a.job_id = %s")
        params.append(int(job_filter))

    if q:
        like_q = f"%{q}%"
        conditions.append(
            "(u.full_name LIKE %s OR u.email LIKE %s OR u.skills LIKE %s OR j.title LIKE %s)"
        )
        params.extend([like_q, like_q, like_q, like_q])

    where_sql = " AND ".join(conditions)
    apps = fetch_all(
        f"""
        SELECT a.*,
               u.full_name AS candidate_name, u.email AS candidate_email,
               u.phone AS candidate_phone, u.location AS candidate_location,
               u.education AS candidate_education, u.skills AS candidate_skills,
               u.experience_level AS candidate_experience, u.resume_url AS candidate_resume,
               j.title AS job_title, j.company, j.location AS job_location
        FROM applications a
        JOIN users u ON a.user_id = u.id
        JOIN jobs j ON a.job_id = j.id
        WHERE {where_sql}
        ORDER BY a.applied_at DESC
        """,
        tuple(params),
    )

    jobs_dropdown = fetch_all("SELECT id, title, company FROM jobs ORDER BY title ASC")

    return render_template(
        "admin/applications.html",
        applications=apps,
        jobs_dropdown=jobs_dropdown,
        statuses=VALID_APPLICATION_STATUSES,
        filters={"status": status_filter, "job_id": job_filter, "q": q},
    )


@admin_bp.route("/applications/<int:application_id>/status", methods=["POST"])
@admin_required
def update_application_status(application_id: int):
    """Update an application's status and recruiter notes."""
    application = fetch_one("SELECT id FROM applications WHERE id = %s", (application_id,))
    if not application:
        abort(404)

    cleaned, errors = validate_application_status_update(request.form)
    if errors:
        flash(next(iter(errors.values())), "danger")
        return redirect(url_for("admin.applications"))

    execute_query(
        "UPDATE applications SET status = %s, admin_notes = %s WHERE id = %s",
        (cleaned["status"], cleaned["admin_notes"] or None, application_id),
    )
    flash(f"Application #{application_id} status updated to {cleaned['status']}.", "success")
    return redirect(request.referrer or url_for("admin.applications"))
