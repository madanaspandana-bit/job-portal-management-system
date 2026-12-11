
# CareerBridge — Job Portal Management System

A full-stack, responsive **Job Portal Management System** built with **Python**, **Flask**, **MySQL**, **HTML5**, **CSS3**, **Bootstrap 5**, and **JavaScript**.

Designed as a complete portfolio project by **Madana Spandana** (B.Com (Computer), Hyderabad), showcasing relational database design (`job_portal_db`), secure authentication, role-based dashboards, full job CRUD, multi-criteria job search/filtering, and end-to-end application tracking.

---

## Features

### Candidate Features
- **Secure Registration & Login:** Password hashing with Werkzeug (`PBKDF2`) and session-based authentication with CSRF protection.
- **Candidate Dashboard:** Personalized KPI summary cards (Total Applied, In Review, Shortlisted/Interview, Accepted), profile readiness meter, recent applications, and recommended openings.
- **Profile & Resume Management:** Update education, technical skills, languages, bio, experience level, and resume/portfolio URL.
- **Browse, Search & Filter Jobs:** Filter active listings by keyword (title, company, skills, description), location, job type (`Full-Time`, `Part-Time`, `Internship`, `Remote`, `Contract`), category, experience level, and sort order.
- **Apply for Jobs:** Submit applications with cover letter, expected salary, availability, and optional portfolio link. Duplicate applications for the same job are prevented both in application logic and via a MySQL `UNIQUE` constraint.
- **Application Status Tracking:** Track live status updates (`Pending`, `Reviewed`, `Shortlisted`, `Interview`, `Accepted`, `Rejected`) along with recruiter feedback notes.

### Administrator Features
- **Dedicated Admin Login:** Separate `/admin/login` authentication against the `admins` table.
- **Admin Dashboard:** Live system metrics (Total Jobs, Active Jobs, Registered Candidates, Total Applications, Pending, Shortlisted) plus recent activity tables.
- **Full Job CRUD:** Add, update, publish/close (`is_active`), and delete job postings with client-side and server-side validation.
- **Application Management:** Filter all candidate applications by keyword, job, or status; inspect candidate profiles; update application status and record recruiter notes.

### Portfolio & UI Highlights
- **Developer Portfolio Page (`/portfolio`):** Dedicated resume & project showcase page.
- **Responsive Modern Design:** Mobile-friendly Bootstrap 5 layout with clean navigation, KPI cards, status badges, and accessible forms.
- **Error Handling & Validation:** Custom `403`, `404`, and `500` error pages, graceful MySQL error handling, and strict form validation.

---

## Project Structure

```text
job portal management  system/
├── app.py                      # Application entry point
├── config.py                   # Environment-driven configuration
├── requirements.txt            # Python dependencies
├── .env.example                # Example environment variables (no real secrets)
├── .gitignore                  # Excludes .venv, .env, caches, logs
├── README.md                   # Project documentation
├── backend/
│   ├── __init__.py             # Flask app factory, CSRF hook, error handlers
│   ├── auth.py                 # Password hashing, CSRF helpers, role decorators
│   ├── validators.py           # Server-side input validation
│   └── routes/
│       ├── __init__.py
│       ├── main_routes.py      # Home, job listings, search/filter, job detail, portfolio
│       ├── auth_routes.py      # Candidate & admin auth routes
│       ├── user_routes.py      # Candidate dashboard, profile, apply, applications
│       └── admin_routes.py     # Admin dashboard, job CRUD, application review
├── database/
│   ├── __init__.py
│   ├── db.py                   # MySQL connection & query helpers
│   ├── schema.sql              # MySQL schema for job_portal_db
│   └── seed.py                 # Idempotent DB initializer & sample data seeder
├── static/
│   ├── css/style.css           # Custom styling & dashboard components
│   └── js/main.js              # Validation, modals, password toggle, char counter
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── jobs.html
│   ├── job_detail.html
│   ├── about_portfolio.html
│   ├── auth/
│   │   ├── register.html
│   │   ├── login.html
│   │   └── admin_login.html
│   ├── user/
│   │   ├── dashboard.html
│   │   ├── profile.html
│   │   └── applications.html
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── jobs.html
│   │   ├── job_form.html
│   │   └── applications.html
│   └── errors/
│       ├── 403.html
│       ├── 404.html
│       └── 500.html
└── tests/
    └── test_app.py             # Automated unit & integration tests
```

---

## Database Schema (`job_portal_db`)

1. **`users`**: Candidate accounts, hashed passwords, contact info, education, skills, languages, bio, resume URL.
2. **`admins`**: Administrator accounts and role titles.
3. **`jobs`**: Job postings linked to `admins(id)` with `ON DELETE SET NULL`.
4. **`applications`**: Candidate applications linked to `jobs(id)` and `users(id)` (`ON DELETE CASCADE`) with a `UNIQUE (job_id, user_id)` constraint to prevent duplicate applications.

---

## Installation & Setup

### 1. Clone the Repository
```bash
git clone <your-github-repo-url>
cd "job portal management  system"
```

### 2. Create & Activate a Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your local MySQL credentials and secret key:
```powershell
Copy-Item .env.example .env
```
Edit `.env`:
```env
SECRET_KEY=your-long-random-secret-key
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=job_portal_db
```

### 5. Initialize the MySQL Database & Seed Sample Data
Option A — Using MySQL CLI directly:
```bash
mysql -u root -p < database/schema.sql
```

Option B — Using the Python initializer & seeder (creates `job_portal_db`, tables, sample jobs, and demo accounts):
```bash
python database/seed.py
```
> Note: If `SEED_ADMIN_PASSWORD` or `SEED_USER_PASSWORD` are not customized in `.env`, `seed.py` generates secure temporary passwords and prints them once to your terminal.

---

## Running the Application

```bash
python app.py
```
Open your browser and visit:
- **Homepage:** `http://127.0.0.1:5000/`
- **Browse Jobs:** `http://127.0.0.1:5000/jobs`
- **Candidate Login:** `http://127.0.0.1:5000/login`
- **Admin Login:** `http://127.0.0.1:5000/admin/login`
- **Developer Portfolio:** `http://127.0.0.1:5000/portfolio`

---

## Running Automated Tests

```bash
pytest -v
```

---

## Author

**Madana Spandana**  
Hyderabad, India | `madanaspandana@gmail.com`  
B.Com (Computer), SBVR Degree College (2026)  
Skills: SQL, Data Science, Python, Flask, MySQL, HTML5, CSS3, Bootstrap, JavaScript, Git

