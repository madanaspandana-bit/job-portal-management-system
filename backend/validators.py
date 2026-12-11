"""Server-side validation helpers for forms and inputs."""

import re
from datetime import date

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)

VALID_JOB_TYPES = ("Full-Time", "Part-Time", "Internship", "Remote", "Contract")
VALID_APPLICATION_STATUSES = (
    "Pending",
    "Reviewed",
    "Shortlisted",
    "Interview",
    "Accepted",
    "Rejected",
)


def clean_str(value: str | None) -> str:
    """Strip surrounding whitespace from optional form string."""
    return (value or "").strip()


def validate_registration_form(form_data: dict) -> tuple[dict, dict]:
    """Validate candidate registration inputs and return (cleaned_data, errors)."""
    cleaned = {
        "full_name": clean_str(form_data.get("full_name")),
        "email": clean_str(form_data.get("email")).lower(),
        "phone": clean_str(form_data.get("phone")),
        "location": clean_str(form_data.get("location")),
        "education": clean_str(form_data.get("education")),
        "skills": clean_str(form_data.get("skills")),
        "experience_level": clean_str(form_data.get("experience_level")) or "Fresher",
        "languages": clean_str(form_data.get("languages")),
        "password": form_data.get("password") or "",
        "confirm_password": form_data.get("confirm_password") or "",
    }
    errors: dict[str, str] = {}

    if len(cleaned["full_name"]) < 2 or len(cleaned["full_name"]) > 120:
        errors["full_name"] = "Full name must be between 2 and 120 characters."

    if not EMAIL_RE.match(cleaned["email"]) or len(cleaned["email"]) > 150:
        errors["email"] = "Please enter a valid email address."

    if cleaned["phone"] and not PHONE_RE.match(cleaned["phone"]):
        errors["phone"] = "Phone number must be 7 to 20 valid digits/characters."

    if len(cleaned["password"]) < 8:
        errors["password"] = "Password must be at least 8 characters long."
    elif not re.search(r"[A-Za-z]", cleaned["password"]) or not re.search(
        r"\d", cleaned["password"]
    ):
        errors["password"] = "Password must include at least one letter and one number."

    if cleaned["password"] != cleaned["confirm_password"]:
        errors["confirm_password"] = "Passwords do not match."

    return cleaned, errors


def validate_profile_form(form_data: dict) -> tuple[dict, dict]:
    """Validate candidate profile update inputs."""
    cleaned = {
        "full_name": clean_str(form_data.get("full_name")),
        "phone": clean_str(form_data.get("phone")),
        "location": clean_str(form_data.get("location")),
        "education": clean_str(form_data.get("education")),
        "skills": clean_str(form_data.get("skills")),
        "experience_level": clean_str(form_data.get("experience_level")) or "Fresher",
        "languages": clean_str(form_data.get("languages")),
        "bio": clean_str(form_data.get("bio")),
        "resume_url": clean_str(form_data.get("resume_url")),
    }
    errors: dict[str, str] = {}

    if len(cleaned["full_name"]) < 2 or len(cleaned["full_name"]) > 120:
        errors["full_name"] = "Full name must be between 2 and 120 characters."

    if cleaned["phone"] and not PHONE_RE.match(cleaned["phone"]):
        errors["phone"] = "Phone number must be 7 to 20 valid digits/characters."

    if cleaned["resume_url"] and not URL_RE.match(cleaned["resume_url"]):
        errors["resume_url"] = "Resume/portfolio URL must start with http:// or https://."

    return cleaned, errors


def validate_login_form(form_data: dict) -> tuple[dict, dict]:
    """Validate login form credentials."""
    cleaned = {
        "email": clean_str(form_data.get("email")).lower(),
        "password": form_data.get("password") or "",
    }
    errors: dict[str, str] = {}

    if not EMAIL_RE.match(cleaned["email"]):
        errors["email"] = "Please enter a valid email address."
    if not cleaned["password"]:
        errors["password"] = "Password is required."

    return cleaned, errors


def validate_job_form(form_data: dict) -> tuple[dict, dict]:
    """Validate admin job creation/editing inputs."""
    cleaned = {
        "title": clean_str(form_data.get("title")),
        "company": clean_str(form_data.get("company")),
        "location": clean_str(form_data.get("location")),
        "job_type": clean_str(form_data.get("job_type")),
        "category": clean_str(form_data.get("category")),
        "experience_level": clean_str(form_data.get("experience_level")),
        "salary_range": clean_str(form_data.get("salary_range")),
        "skills_required": clean_str(form_data.get("skills_required")),
        "description": clean_str(form_data.get("description")),
        "responsibilities": clean_str(form_data.get("responsibilities")),
        "requirements": clean_str(form_data.get("requirements")),
        "application_deadline": clean_str(form_data.get("application_deadline")),
        "is_active": 1 if form_data.get("is_active") in ("1", "on", "true", "True") else 0,
    }
    errors: dict[str, str] = {}

    if len(cleaned["title"]) < 3 or len(cleaned["title"]) > 150:
        errors["title"] = "Job title must be between 3 and 150 characters."
    if len(cleaned["company"]) < 2 or len(cleaned["company"]) > 150:
        errors["company"] = "Company name must be between 2 and 150 characters."
    if len(cleaned["location"]) < 2 or len(cleaned["location"]) > 120:
        errors["location"] = "Location must be between 2 and 120 characters."
    if cleaned["job_type"] not in VALID_JOB_TYPES:
        errors["job_type"] = "Please select a valid job type."
    if len(cleaned["category"]) < 2 or len(cleaned["category"]) > 100:
        errors["category"] = "Category is required (2-100 characters)."
    if len(cleaned["experience_level"]) < 2 or len(cleaned["experience_level"]) > 60:
        errors["experience_level"] = "Experience level is required."
    if len(cleaned["salary_range"]) < 2 or len(cleaned["salary_range"]) > 100:
        errors["salary_range"] = "Salary range is required."
    if len(cleaned["skills_required"]) < 2 or len(cleaned["skills_required"]) > 300:
        errors["skills_required"] = "Please list key required skills."
    if len(cleaned["description"]) < 20:
        errors["description"] = "Job description must be at least 20 characters."

    if cleaned["application_deadline"]:
        try:
            date.fromisoformat(cleaned["application_deadline"])
        except ValueError:
            errors["application_deadline"] = "Deadline must be in YYYY-MM-DD format."
    else:
        cleaned["application_deadline"] = None

    return cleaned, errors


def validate_application_form(form_data: dict) -> tuple[dict, dict]:
    """Validate candidate job application form inputs."""
    cleaned = {
        "cover_letter": clean_str(form_data.get("cover_letter")),
        "expected_salary": clean_str(form_data.get("expected_salary")),
        "availability": clean_str(form_data.get("availability")) or "Immediate",
        "portfolio_link": clean_str(form_data.get("portfolio_link")),
    }
    errors: dict[str, str] = {}

    if len(cleaned["cover_letter"]) < 20:
        errors["cover_letter"] = "Please write at least 20 characters explaining your fit for this role."
    if len(cleaned["cover_letter"]) > 3000:
        errors["cover_letter"] = "Cover letter must not exceed 3000 characters."
    if cleaned["portfolio_link"] and not URL_RE.match(cleaned["portfolio_link"]):
        errors["portfolio_link"] = "Portfolio/Resume link must start with http:// or https://."

    return cleaned, errors


def validate_application_status_update(form_data: dict) -> tuple[dict, dict]:
    """Validate admin application status update."""
    cleaned = {
        "status": clean_str(form_data.get("status")),
        "admin_notes": clean_str(form_data.get("admin_notes")),
    }
    errors: dict[str, str] = {}

    if cleaned["status"] not in VALID_APPLICATION_STATUSES:
        errors["status"] = "Invalid application status selected."
    if len(cleaned["admin_notes"]) > 2000:
        errors["admin_notes"] = "Notes must not exceed 2000 characters."

    return cleaned, errors
