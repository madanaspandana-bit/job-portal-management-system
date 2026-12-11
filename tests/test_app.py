"""Automated test suite for Job Portal Management System."""

from datetime import datetime
from unittest.mock import patch
import pytest

from config import TestConfig
from backend import create_app
from backend.auth import hash_password, verify_password
from backend.validators import (
    validate_application_form,
    validate_application_status_update,
    validate_job_form,
    validate_registration_form,
)


class InMemoryPortalDB:
    """Lightweight in-memory relational store mimicking MySQL rows for route tests."""

    def __init__(self):
        self.users = []
        self.admins = [
            {
                "id": 1,
                "full_name": "Portal Admin",
                "email": "admin@jobportal.local",
                "password_hash": hash_password("AdminPass123"),
                "role_title": "Lead Recruiter",
            }
        ]
        self.jobs = [
            {
                "id": 1,
                "admin_id": 1,
                "title": "Junior SQL Data Analyst",
                "company": "Deccan Analytics",
                "location": "Hyderabad",
                "job_type": "Full-Time",
                "category": "Data & Analytics",
                "experience_level": "Fresher",
                "salary_range": "INR 4.0 LPA",
                "skills_required": "SQL, MySQL, Excel",
                "description": "Analyze business datasets and build SQL reports.",
                "responsibilities": "Write SQL queries",
                "requirements": "Strong SQL basics",
                "application_deadline": "2027-03-31",
                "is_active": 1,
                "created_at": datetime(2026, 12, 1, 10, 0, 0),
            }
        ]
        self.applications = []
        self._next_ids = {"users": 1, "jobs": 2, "applications": 1}

    def fetch_one(self, query: str, params: tuple = ()):
        q = " ".join(query.split()).lower()
        if "from users where email = %s" in q:
            return next((u for u in self.users if u["email"] == params[0]), None)
        if "from users where id = %s" in q:
            return next((u for u in self.users if u["id"] == params[0]), None)
        if "from admins where email = %s" in q:
            return next((a for a in self.admins if a["email"] == params[0]), None)
        if "from jobs j left join admins a" in q:
            job = next((j for j in self.jobs if j["id"] == params[0]), None)
            return {**job, "posted_by_name": "Portal Admin"} if job else None
        if "from jobs where id = %s and is_active = 1" in q:
            return next((j for j in self.jobs if j["id"] == params[0] and j["is_active"] == 1), None)
        if "from jobs where id = %s" in q:
            return next((j for j in self.jobs if j["id"] == params[0]), None)
        if "from applications where job_id = %s and user_id = %s" in q:
            return next(
                (a for a in self.applications if a["job_id"] == params[0] and a["user_id"] == params[1]),
                None,
            )
        if "from applications where id = %s" in q:
            return next((a for a in self.applications if a["id"] == params[0]), None)
        if "as active_jobs" in q and "as companies_count" in q:
            active = [j for j in self.jobs if j["is_active"] == 1]
            return {
                "active_jobs": len(active),
                "companies_count": len({j["company"] for j in active}),
                "candidates_count": len(self.users),
                "applications_count": len(self.applications),
            }
        if "as total_applied" in q:
            user_apps = [a for a in self.applications if a["user_id"] == params[0]]
            return {
                "total_applied": len(user_apps),
                "in_review": sum(1 for a in user_apps if a["status"] in ("Pending", "Reviewed")),
                "shortlisted": sum(1 for a in user_apps if a["status"] in ("Shortlisted", "Interview")),
                "accepted": sum(1 for a in user_apps if a["status"] == "Accepted"),
                "rejected": sum(1 for a in user_apps if a["status"] == "Rejected"),
            }
        if "as total_jobs" in q and "as total_users" in q:
            return {
                "total_jobs": len(self.jobs),
                "active_jobs": sum(1 for j in self.jobs if j["is_active"] == 1),
                "total_users": len(self.users),
                "total_applications": len(self.applications),
                "pending_applications": sum(1 for a in self.applications if a["status"] == "Pending"),
                "shortlisted_applications": sum(
                    1 for a in self.applications if a["status"] in ("Shortlisted", "Interview")
                ),
                "accepted_applications": sum(1 for a in self.applications if a["status"] == "Accepted"),
            }
        return None

    def fetch_all(self, query: str, params: tuple = ()):
        q = " ".join(query.split()).lower()
        if "select distinct category from jobs" in q:
            return [{"category": c} for c in sorted({j["category"] for j in self.jobs if j["is_active"] == 1})]
        if "select distinct location from jobs" in q:
            return [{"location": l} for l in sorted({j["location"] for j in self.jobs if j["is_active"] == 1})]
        if "select category, count(*) as job_count from jobs" in q:
            counts = {}
            for j in self.jobs:
                if j["is_active"] == 1:
                    counts[j["category"]] = counts.get(j["category"], 0) + 1
            return [{"category": k, "job_count": v} for k, v in counts.items()]
        if "select job_id from applications where user_id = %s" in q:
            return [{"job_id": a["job_id"]} for a in self.applications if a["user_id"] == params[0]]
        if "from jobs where is_active = 1 and category = %s and id != %s" in q:
            return [
                j for j in self.jobs
                if j["is_active"] == 1 and j["category"] == params[0] and j["id"] != params[1]
            ]
        if "from jobs j left join applications a" in q:
            results = []
            for j in self.jobs:
                if "j.is_active = 1" in q and j["is_active"] != 1:
                    continue
                if "j.is_active = 0" in q and j["is_active"] != 0:
                    continue
                count = sum(1 for a in self.applications if a["job_id"] == j["id"])
                results.append({**j, "applicant_count": count})
            return results
        if "from jobs where is_active = 1" in q:
            results = [j for j in self.jobs if j["is_active"] == 1]
            if "title like %s" in q and params:
                kw = params[0].strip("%").lower()
                results = [
                    j for j in results
                    if kw in j["title"].lower()
                    or kw in j["company"].lower()
                    or kw in j["skills_required"].lower()
                    or kw in j["description"].lower()
                ]
            if "job_type = %s" in q:
                for p in params:
                    if p in ("Full-Time", "Part-Time", "Internship", "Remote", "Contract"):
                        results = [j for j in results if j["job_type"] == p]
            return results
        if "from jobs j where j.is_active = 1 and j.id not in" in q:
            applied_ids = {a["job_id"] for a in self.applications if a["user_id"] == params[0]}
            return [j for j in self.jobs if j["is_active"] == 1 and j["id"] not in applied_ids]
        if "from applications a join jobs j on a.job_id = j.id where a.user_id = %s" in q:
            rows = []
            for a in self.applications:
                if a["user_id"] != params[0]:
                    continue
                if "and a.status = %s" in q and len(params) > 1 and a["status"] != params[1]:
                    continue
                job = next(j for j in self.jobs if j["id"] == a["job_id"])
                rows.append({
                    **a,
                    "job_title": job["title"],
                    "company": job["company"],
                    "location": job["location"],
                    "job_type": job["job_type"],
                    "salary_range": job["salary_range"],
                })
            return rows
        if "from applications a join users u on a.user_id = u.id join jobs j on a.job_id = j.id" in q:
            rows = []
            for a in self.applications:
                user = next(u for u in self.users if u["id"] == a["user_id"])
                job = next(j for j in self.jobs if j["id"] == a["job_id"])
                rows.append({
                    **a,
                    "candidate_name": user["full_name"],
                    "candidate_email": user["email"],
                    "candidate_phone": user["phone"],
                    "candidate_location": user["location"],
                    "candidate_education": user["education"],
                    "candidate_skills": user["skills"],
                    "candidate_experience": user["experience_level"],
                    "candidate_resume": user["resume_url"],
                    "job_title": job["title"],
                    "company": job["company"],
                    "job_location": job["location"],
                })
            return rows
        if "select id, title, company from jobs" in q:
            return [{"id": j["id"], "title": j["title"], "company": j["company"]} for j in self.jobs]
        return []

    def execute_query(self, query: str, params: tuple = ()) -> int:
        q = " ".join(query.split()).lower()
        if q.startswith("insert into users"):
            uid = self._next_ids["users"]
            self._next_ids["users"] += 1
            self.users.append({
                "id": uid,
                "full_name": params[0],
                "email": params[1],
                "password_hash": params[2],
                "phone": params[3],
                "location": params[4],
                "education": params[5],
                "skills": params[6],
                "experience_level": params[7],
                "languages": params[8],
                "bio": None,
                "resume_url": None,
                "created_at": datetime.now(),
            })
            return uid
        if q.startswith("update users set"):
            user = next(u for u in self.users if u["id"] == params[9])
            user.update({
                "full_name": params[0],
                "phone": params[1],
                "location": params[2],
                "education": params[3],
                "skills": params[4],
                "experience_level": params[5],
                "languages": params[6],
                "bio": params[7],
                "resume_url": params[8],
            })
            return 1
        if q.startswith("insert into jobs"):
            jid = self._next_ids["jobs"]
            self._next_ids["jobs"] += 1
            self.jobs.append({
                "id": jid,
                "admin_id": params[0],
                "title": params[1],
                "company": params[2],
                "location": params[3],
                "job_type": params[4],
                "category": params[5],
                "experience_level": params[6],
                "salary_range": params[7],
                "skills_required": params[8],
                "description": params[9],
                "responsibilities": params[10],
                "requirements": params[11],
                "application_deadline": params[12],
                "is_active": params[13],
                "created_at": datetime.now(),
            })
            return jid
        if q.startswith("update jobs set title = %s"):
            job = next(j for j in self.jobs if j["id"] == params[13])
            job.update({
                "title": params[0],
                "company": params[1],
                "location": params[2],
                "job_type": params[3],
                "category": params[4],
                "experience_level": params[5],
                "salary_range": params[6],
                "skills_required": params[7],
                "description": params[8],
                "responsibilities": params[9],
                "requirements": params[10],
                "application_deadline": params[11],
                "is_active": params[12],
            })
            return 1
        if q.startswith("update jobs set is_active = %s"):
            job = next(j for j in self.jobs if j["id"] == params[1])
            job["is_active"] = params[0]
            return 1
        if q.startswith("delete from jobs"):
            self.jobs = [j for j in self.jobs if j["id"] != params[0]]
            self.applications = [a for a in self.applications if a["job_id"] != params[0]]
            return 1
        if q.startswith("insert into applications"):
            aid = self._next_ids["applications"]
            self._next_ids["applications"] += 1
            self.applications.append({
                "id": aid,
                "job_id": params[0],
                "user_id": params[1],
                "cover_letter": params[2],
                "expected_salary": params[3],
                "availability": params[4],
                "portfolio_link": params[5],
                "status": "Pending",
                "admin_notes": None,
                "applied_at": datetime.now(),
                "updated_at": datetime.now(),
            })
            return aid
        if q.startswith("update applications set status = %s"):
            app_row = next(a for a in self.applications if a["id"] == params[2])
            app_row["status"] = params[0]
            app_row["admin_notes"] = params[1]
            return 1
        return 0


@pytest.fixture()
def portal_env():
    """Provide Flask test client backed by an in-memory relational store."""
    db = InMemoryPortalDB()
    patches = [
        patch("backend.routes.main_routes.fetch_one", side_effect=db.fetch_one),
        patch("backend.routes.main_routes.fetch_all", side_effect=db.fetch_all),
        patch("backend.routes.auth_routes.fetch_one", side_effect=db.fetch_one),
        patch("backend.routes.auth_routes.execute_query", side_effect=db.execute_query),
        patch("backend.routes.user_routes.fetch_one", side_effect=db.fetch_one),
        patch("backend.routes.user_routes.fetch_all", side_effect=db.fetch_all),
        patch("backend.routes.user_routes.execute_query", side_effect=db.execute_query),
        patch("backend.routes.admin_routes.fetch_one", side_effect=db.fetch_one),
        patch("backend.routes.admin_routes.fetch_all", side_effect=db.fetch_all),
        patch("backend.routes.admin_routes.execute_query", side_effect=db.execute_query),
    ]
    for p in patches:
        p.start()

    class NoCsrfTestConfig(TestConfig):
        WTF_CSRF_ENABLED = False

    app = create_app(NoCsrfTestConfig)
    with app.test_client() as client:
        yield client, db, app

    for p in patches:
        p.stop()


def test_password_hashing_and_verification():
    hashed = hash_password("SecurePass123")
    assert hashed != "SecurePass123"
    assert verify_password(hashed, "SecurePass123") is True
    assert verify_password(hashed, "WrongPass123") is False


def test_validators_reject_invalid_inputs():
    _, reg_errors = validate_registration_form(
        {"full_name": "A", "email": "bad-email", "password": "short", "confirm_password": "diff"}
    )
    assert {"full_name", "email", "password", "confirm_password"} <= set(reg_errors.keys())

    _, job_errors = validate_job_form(
        {"title": "ab", "company": "", "location": "", "job_type": "Invalid", "description": "too short"}
    )
    assert "title" in job_errors
    assert "job_type" in job_errors
    assert "description" in job_errors

    _, app_errors = validate_application_form({"cover_letter": "short", "portfolio_link": "ftp://bad"})
    assert "cover_letter" in app_errors
    assert "portfolio_link" in app_errors

    _, status_errors = validate_application_status_update({"status": "UnknownStatus"})
    assert "status" in status_errors


def test_public_pages_and_job_search(portal_env):
    client, _, _ = portal_env

    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Junior SQL Data Analyst" in resp.data

    resp = client.get("/portfolio")
    assert resp.status_code == 200
    assert b"Madana Spandana" in resp.data

    resp = client.get("/jobs?q=SQL")
    assert resp.status_code == 200
    assert b"Junior SQL Data Analyst" in resp.data

    resp = client.get("/jobs?q=NonExistentRoleXYZ")
    assert resp.status_code == 200
    assert b"No matching jobs found" in resp.data


def test_csrf_protection_enforced_when_enabled(portal_env):
    _, db, _ = portal_env

    class CsrfTestConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(CsrfTestConfig)
    with app.test_client() as csrf_client:
        with patch("backend.routes.auth_routes.fetch_one", side_effect=db.fetch_one):
            resp = csrf_client.post("/login", data={"email": "x@example.com", "password": "abc"})
            assert resp.status_code == 403


def test_full_candidate_and_admin_workflow(portal_env):
    client, db, _ = portal_env

    # 1. Protected routes require authentication
    assert client.get("/user/dashboard").status_code == 302
    assert client.get("/admin/dashboard").status_code == 302

    # 2. Candidate registration
    reg_resp = client.post(
        "/register",
        data={
            "full_name": "Madana Spandana",
            "email": "madanaspandana@gmail.com",
            "phone": "9063293736",
            "location": "Hyderabad",
            "education": "B.Com (Computer)",
            "skills": "SQL, Data Science",
            "experience_level": "Fresher",
            "languages": "Telugu, English",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    assert len(db.users) == 1

    # 3. Candidate login & dashboard
    login_resp = client.post(
        "/login",
        data={"email": "madanaspandana@gmail.com", "password": "Password123"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Madana Spandana" in login_resp.data

    # 4. Candidate profile update
    profile_resp = client.post(
        "/user/profile",
        data={
            "full_name": "Madana Spandana",
            "phone": "9063293736",
            "location": "Hyderabad",
            "education": "B.Com (Computer) - SBVR Degree College (2026, 70%)",
            "skills": "SQL, Data Science, Python, Flask",
            "experience_level": "Fresher",
            "languages": "Telugu, English",
            "bio": "Seeking entry-level data and software opportunities.",
            "resume_url": "https://github.com/madanaspandana",
        },
        follow_redirects=True,
    )
    assert profile_resp.status_code == 200
    assert "Python, Flask" in db.users[0]["skills"]

    # 5. Apply for job & prevent duplicate application
    apply_resp = client.post(
        "/jobs/1/apply",
        data={
            "cover_letter": "I have strong SQL fundamentals and a B.Com (Computer) degree.",
            "expected_salary": "INR 4.0 LPA",
            "availability": "Immediate",
            "portfolio_link": "https://github.com/madanaspandana",
        },
        follow_redirects=True,
    )
    assert apply_resp.status_code == 200
    assert len(db.applications) == 1
    assert b"Junior SQL Data Analyst" in apply_resp.data

    dup_resp = client.post(
        "/jobs/1/apply",
        data={"cover_letter": "Trying to apply a second time for the same job."},
        follow_redirects=True,
    )
    assert dup_resp.status_code == 200
    assert len(db.applications) == 1

    # 6. Logout candidate & login as admin
    client.post("/logout", follow_redirects=True)
    admin_resp = client.post(
        "/admin/login",
        data={"email": "admin@jobportal.local", "password": "AdminPass123"},
        follow_redirects=True,
    )
    assert admin_resp.status_code == 200
    assert b"Administrator Dashboard" in admin_resp.data

    # 7. Admin creates, updates, toggles, and deletes a job
    create_resp = client.post(
        "/admin/jobs/new",
        data={
            "title": "Python Flask Intern",
            "company": "TechFlow Labs",
            "location": "Remote",
            "job_type": "Internship",
            "category": "Software & IT",
            "experience_level": "Fresher",
            "salary_range": "INR 20,000 / month",
            "skills_required": "Python, Flask, MySQL",
            "description": "Build RESTful APIs and Jinja2 templates using Flask and MySQL.",
            "is_active": "1",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert len(db.jobs) == 2

    edit_resp = client.post(
        "/admin/jobs/2/edit",
        data={
            "title": "Junior Python Flask Developer",
            "company": "TechFlow Labs",
            "location": "Hyderabad",
            "job_type": "Full-Time",
            "category": "Software & IT",
            "experience_level": "Fresher",
            "salary_range": "INR 4.5 LPA",
            "skills_required": "Python, Flask, MySQL, Bootstrap",
            "description": "Build full-stack web applications using Flask and MySQL.",
            "is_active": "1",
        },
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert db.jobs[1]["title"] == "Junior Python Flask Developer"

    # 8. Admin updates candidate application status
    status_resp = client.post(
        "/admin/applications/1/status",
        data={"status": "Shortlisted", "admin_notes": "Strong SQL background. Schedule interview."},
        follow_redirects=True,
    )
    assert status_resp.status_code == 200
    assert db.applications[0]["status"] == "Shortlisted"
    assert "Strong SQL background" in db.applications[0]["admin_notes"]

    # 9. Admin deletes created job
    del_resp = client.post("/admin/jobs/2/delete", follow_redirects=True)
    assert del_resp.status_code == 200
    assert len(db.jobs) == 1
