"""Public routes: homepage, job browsing, search/filter, job details, and portfolio."""

from flask import Blueprint, abort, render_template, request, session
from database.db import fetch_all, fetch_one
from backend.validators import VALID_JOB_TYPES, clean_str

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    """Render the homepage with portal metrics, featured jobs, and quick search."""
    stats = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM jobs WHERE is_active = 1) AS active_jobs,
            (SELECT COUNT(DISTINCT company) FROM jobs WHERE is_active = 1) AS companies_count,
            (SELECT COUNT(*) FROM users) AS candidates_count,
            (SELECT COUNT(*) FROM applications) AS applications_count
        """
    ) or {"active_jobs": 0, "companies_count": 0, "candidates_count": 0, "applications_count": 0}

    featured_jobs = fetch_all(
        """
        SELECT id, title, company, location, job_type, category,
               experience_level, salary_range, skills_required, created_at
        FROM jobs
        WHERE is_active = 1
        ORDER BY created_at DESC, id DESC
        LIMIT 6
        """
    )

    categories = fetch_all(
        """
        SELECT category, COUNT(*) AS job_count
        FROM jobs
        WHERE is_active = 1
        GROUP BY category
        ORDER BY job_count DESC, category ASC
        LIMIT 6
        """
    )

    return render_template(
        "index.html",
        stats=stats,
        featured_jobs=featured_jobs,
        categories=categories,
        job_types=VALID_JOB_TYPES,
    )


@main_bp.route("/jobs")
def jobs_list():
    """Display all active jobs with keyword search and multi-criteria filtering."""
    q = clean_str(request.args.get("q"))
    location = clean_str(request.args.get("location"))
    job_type = clean_str(request.args.get("job_type"))
    category = clean_str(request.args.get("category"))
    experience = clean_str(request.args.get("experience"))
    sort = clean_str(request.args.get("sort")) or "newest"

    conditions = ["is_active = 1"]
    params: list = []

    if q:
        like_q = f"%{q}%"
        conditions.append(
            "(title LIKE %s OR company LIKE %s OR skills_required LIKE %s OR description LIKE %s)"
        )
        params.extend([like_q, like_q, like_q, like_q])

    if location:
        conditions.append("location LIKE %s")
        params.append(f"%{location}%")

    if job_type and job_type in VALID_JOB_TYPES:
        conditions.append("job_type = %s")
        params.append(job_type)

    if category:
        conditions.append("category = %s")
        params.append(category)

    if experience:
        conditions.append("experience_level LIKE %s")
        params.append(f"%{experience}%")

    order_clause = {
        "newest": "created_at DESC, id DESC",
        "deadline": "COALESCE(application_deadline, '9999-12-31') ASC, id DESC",
        "title": "title ASC",
    }.get(sort, "created_at DESC, id DESC")

    where_sql = " AND ".join(conditions)
    jobs = fetch_all(
        f"""
        SELECT id, title, company, location, job_type, category,
               experience_level, salary_range, skills_required,
               description, application_deadline, created_at
        FROM jobs
        WHERE {where_sql}
        ORDER BY {order_clause}
        """,
        tuple(params),
    )

    filter_categories = fetch_all(
        "SELECT DISTINCT category FROM jobs WHERE is_active = 1 ORDER BY category ASC"
    )
    filter_locations = fetch_all(
        "SELECT DISTINCT location FROM jobs WHERE is_active = 1 ORDER BY location ASC"
    )

    applied_job_ids: set[int] = set()
    if session.get("role") == "user" and session.get("user_id"):
        rows = fetch_all(
            "SELECT job_id FROM applications WHERE user_id = %s",
            (session["user_id"],),
        )
        applied_job_ids = {row["job_id"] for row in rows}

    return render_template(
        "jobs.html",
        jobs=jobs,
        applied_job_ids=applied_job_ids,
        filter_categories=[r["category"] for r in filter_categories],
        filter_locations=[r["location"] for r in filter_locations],
        job_types=VALID_JOB_TYPES,
        filters={
            "q": q,
            "location": location,
            "job_type": job_type,
            "category": category,
            "experience": experience,
            "sort": sort,
        },
    )


@main_bp.route("/jobs/<int:job_id>")
def job_detail(job_id: int):
    """Display full job details and application form/status for candidates."""
    job = fetch_one(
        """
        SELECT j.*, a.full_name AS posted_by_name
        FROM jobs j
        LEFT JOIN admins a ON j.admin_id = a.id
        WHERE j.id = %s
        """,
        (job_id,),
    )
    if not job:
        abort(404)

    if not job["is_active"] and session.get("role") != "admin":
        abort(404)

    existing_application = None
    user_profile = None
    if session.get("role") == "user" and session.get("user_id"):
        existing_application = fetch_one(
            "SELECT * FROM applications WHERE job_id = %s AND user_id = %s",
            (job_id, session["user_id"]),
        )
        user_profile = fetch_one(
            "SELECT full_name, email, phone, location, education, skills, resume_url FROM users WHERE id = %s",
            (session["user_id"],),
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

    return render_template(
        "job_detail.html",
        job=job,
        existing_application=existing_application,
        user_profile=user_profile,
        related_jobs=related_jobs,
        form_data={},
        errors={},
    )


@main_bp.route("/portfolio")
def portfolio():
    """Render the developer portfolio & resume showcase page."""
    return render_template("about_portfolio.html")
