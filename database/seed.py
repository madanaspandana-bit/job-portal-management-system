"""Idempotent database initializer and sample data seeder."""

import os
import secrets
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from werkzeug.security import generate_password_hash
from backend import create_app
from database.db import execute_query, fetch_one, init_database


SAMPLE_JOBS = [
    {
        "title": "Junior SQL Data Analyst",
        "company": "Deccan Analytics Pvt Ltd",
        "location": "Hyderabad, Telangana",
        "job_type": "Full-Time",
        "category": "Data & Analytics",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "INR 3.5 - 5.0 LPA",
        "skills_required": "SQL, MySQL, Excel, Data Cleaning, Reporting",
        "description": (
            "Join our analytics team to write structured SQL queries, clean operational datasets, "
            "and build recurring business dashboards for retail and fintech clients."
        ),
        "responsibilities": (
            "- Write optimized SQL queries for daily KPI reporting\n"
            "- Validate data quality across MySQL databases\n"
            "- Collaborate with senior analysts on business insights"
        ),
        "requirements": (
            "- B.Com (Computer), B.Sc, or B.Tech graduate\n"
            "- Strong foundational knowledge of SQL joins, aggregations, and subqueries\n"
            "- Good communication skills in English and Telugu"
        ),
        "application_deadline": "2027-03-31",
    },
    {
        "title": "Entry-Level Data Science Associate",
        "company": "Telangana Cloud Insights",
        "location": "Hyderabad, Telangana",
        "job_type": "Full-Time",
        "category": "Data Science",
        "experience_level": "Fresher / 0-1 Years",
        "salary_range": "INR 4.0 - 6.0 LPA",
        "skills_required": "Python, SQL, Pandas, Statistics, Data Visualization",
        "description": (
            "Work alongside experienced data scientists on exploratory data analysis, "
            "feature engineering, and predictive modeling workflows."
        ),
        "responsibilities": (
            "- Perform exploratory data analysis using Python and SQL\n"
            "- Prepare clean training datasets and summary charts\n"
            "- Document findings clearly for product stakeholders"
        ),
        "requirements": (
            "- Graduate with analytical aptitude and willingness to learn\n"
            "- Working knowledge of SQL and basic Python/Data Science concepts\n"
            "- Positive attitude and adaptability in fast-paced teams"
        ),
        "application_deadline": "2027-04-15",
    },
    {
        "title": "Junior Python & Flask Developer",
        "company": "NizamTech Solutions",
        "location": "Remote",
        "job_type": "Remote",
        "category": "Software & IT",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "INR 4.2 - 6.5 LPA",
        "skills_required": "Python, Flask, MySQL, HTML5, CSS3, Bootstrap, Git",
        "description": (
            "Build and maintain modular web applications and RESTful endpoints with Python, Flask, "
            "and MySQL in an agile engineering team."
        ),
        "responsibilities": (
            "- Develop backend Flask routes and Jinja2 templates\n"
            "- Design normalized MySQL schemas and parameterized queries\n"
            "- Maintain clean Git commits and peer-reviewed pull requests"
        ),
        "requirements": (
            "- Strong grasp of Python fundamentals and relational databases\n"
            "- Familiarity with HTML5, CSS3, Bootstrap, and JavaScript\n"
            "- Portfolio project demonstrating full-stack CRUD workflows"
        ),
        "application_deadline": "2027-04-30",
    },
    {
        "title": "Database & MIS Executive",
        "company": "Charminar FinServe",
        "location": "Hyderabad, Telangana",
        "job_type": "Full-Time",
        "category": "Database & Operations",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "INR 3.0 - 4.2 LPA",
        "skills_required": "SQL, MySQL, MS Excel, MIS Reporting, Data Accuracy",
        "description": (
            "Manage daily Management Information System (MIS) reports, database reconciliation, "
            "and financial data audits for regional branches."
        ),
        "responsibilities": (
            "- Reconcile daily transaction tables in MySQL\n"
            "- Generate weekly and monthly management summaries\n"
            "- Assist operations teams with ad-hoc SQL extracts"
        ),
        "requirements": (
            "- B.Com (Computer) or equivalent degree\n"
            "- Solid understanding of SQL queries and spreadsheet formulas\n"
            "- High attention to detail"
        ),
        "application_deadline": "2027-03-20",
    },
    {
        "title": "Data Analytics Intern",
        "company": "Cyberabad Ventures",
        "location": "Bengaluru, Karnataka",
        "job_type": "Internship",
        "category": "Data & Analytics",
        "experience_level": "Fresher / Student",
        "salary_range": "INR 18,000 - 25,000 / month",
        "skills_required": "SQL, Python, Data Visualization, Communication",
        "description": (
            "6-month paid internship designed for fresh graduates eager to gain hands-on experience "
            "in SQL analytics, reporting automation, and business intelligence."
        ),
        "responsibilities": (
            "- Shadow senior data analysts on client reporting projects\n"
            "- Clean and summarize CSV and SQL datasets\n"
            "- Present weekly insights to mentors"
        ),
        "requirements": (
            "- Recent graduate or final-year student (2025/2026 batch)\n"
            "- Enthusiasm for SQL and Data Science\n"
            "- Strong adaptability and eagerness to learn"
        ),
        "application_deadline": "2027-05-01",
    },
    {
        "title": "Business Intelligence Trainee",
        "company": "Kaveri Retail Group",
        "location": "Chennai, Tamil Nadu",
        "job_type": "Part-Time",
        "category": "Business Intelligence",
        "experience_level": "Fresher / Entry-Level",
        "salary_range": "INR 2.8 - 3.8 LPA",
        "skills_required": "SQL, Data Modeling, Excel, Analytical Thinking",
        "description": (
            "Support store performance tracking, inventory forecasting, and SQL-backed reporting "
            "for regional retail operations."
        ),
        "responsibilities": (
            "- Maintain SQL views for sales and inventory metrics\n"
            "- Highlight anomalies in weekly category performance\n"
            "- Support quarterly business reviews"
        ),
        "requirements": (
            "- Commerce or Computer Applications background\n"
            "- Foundational SQL and analytical problem-solving skills"
        ),
        "application_deadline": "2027-04-10",
    },
]


def seed_data() -> None:
    """Create schema and seed initial admin, sample candidate, and jobs."""
    init_database()

    admin_name = os.getenv("SEED_ADMIN_NAME", "Portal Administrator")
    admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@jobportal.local").strip().lower()
    admin_password = os.getenv("SEED_ADMIN_PASSWORD")
    generated_admin_pw = False
    if not admin_password or admin_password.startswith("replace_with"):
        admin_password = secrets.token_urlsafe(12)
        generated_admin_pw = True

    existing_admin = fetch_one("SELECT id FROM admins WHERE email = %s", (admin_email,))
    if existing_admin:
        admin_id = existing_admin["id"]
    else:
        admin_id = execute_query(
            """
            INSERT INTO admins (full_name, email, password_hash, role_title)
            VALUES (%s, %s, %s, %s)
            """,
            (admin_name, admin_email, generate_password_hash(admin_password), "Lead Recruiter & Admin"),
        )
        print(f"[SEED] Created admin account: {admin_email}")
        if generated_admin_pw:
            print(f"[SEED] Generated temporary admin password: {admin_password}")

    user_name = os.getenv("SEED_USER_NAME", "Madana Spandana")
    user_email = os.getenv("SEED_USER_EMAIL", "madanaspandana@gmail.com").strip().lower()
    user_password = os.getenv("SEED_USER_PASSWORD")
    generated_user_pw = False
    if not user_password or user_password.startswith("replace_with"):
        user_password = secrets.token_urlsafe(12)
        generated_user_pw = True

    existing_user = fetch_one("SELECT id FROM users WHERE email = %s", (user_email,))
    if existing_user:
        user_id = existing_user["id"]
    else:
        user_id = execute_query(
            """
            INSERT INTO users (
                full_name, email, password_hash, phone, location,
                education, skills, experience_level, languages, bio
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_name,
                user_email,
                generate_password_hash(user_password),
                "9063293736",
                "Hyderabad",
                "B.Com (Computer) - SBVR Degree College (2026, 70%)",
                "SQL, Data Science (learning), Python, Flask, MySQL",
                "Fresher",
                "Telugu, English",
                (
                    "Motivated B.Com (Computer) graduate seeking an entry-level opportunity "
                    "to begin a career in technology and data-related roles. Currently developing "
                    "skills in SQL and Data Science, with a strong willingness to learn, adapt, "
                    "and contribute in a professional environment."
                ),
            ),
        )
        print(f"[SEED] Created candidate account: {user_email}")
        if generated_user_pw:
            print(f"[SEED] Generated temporary candidate password: {user_password}")

    seeded_job_ids = []
    for job in SAMPLE_JOBS:
        existing_job = fetch_one(
            "SELECT id FROM jobs WHERE title = %s AND company = %s",
            (job["title"], job["company"]),
        )
        if existing_job:
            seeded_job_ids.append(existing_job["id"])
        else:
            job_id = execute_query(
                """
                INSERT INTO jobs (
                    admin_id, title, company, location, job_type, category,
                    experience_level, salary_range, skills_required,
                    description, responsibilities, requirements, application_deadline, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
                """,
                (
                    admin_id,
                    job["title"],
                    job["company"],
                    job["location"],
                    job["job_type"],
                    job["category"],
                    job["experience_level"],
                    job["salary_range"],
                    job["skills_required"],
                    job["description"],
                    job["responsibilities"],
                    job["requirements"],
                    job["application_deadline"],
                ),
            )
            seeded_job_ids.append(job_id)

    if seeded_job_ids:
        first_job_id = seeded_job_ids[0]
        existing_app = fetch_one(
            "SELECT id FROM applications WHERE job_id = %s AND user_id = %s",
            (first_job_id, user_id),
        )
        if not existing_app:
            execute_query(
                """
                INSERT INTO applications (
                    job_id, user_id, cover_letter, expected_salary,
                    availability, status, admin_notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    first_job_id,
                    user_id,
                    (
                        "I am a motivated B.Com (Computer) graduate (2026, 70%) from SBVR Degree College "
                        "with hands-on foundations in SQL and Data Science. I am eager to contribute "
                        "with strong adaptability, willingness to learn, and analytical discipline."
                    ),
                    "INR 4.0 LPA",
                    "Immediate",
                    "Shortlisted",
                    "Strong academic foundation in Computer Commerce and SQL fundamentals.",
                ),
            )

    print("[SEED] Database initialization and sample seeding complete.")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_data()
