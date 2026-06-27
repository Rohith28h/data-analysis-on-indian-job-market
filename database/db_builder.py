"""
SQL Store — Structured job database with city, role, company, skills columns
"""

import sqlite3
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from scraper.data_generator import generate_dataset

DB_PATH = os.path.join(os.path.dirname(__file__), "jobs.db")

CREATE_JOBS_TABLE = """
CREATE TABLE IF NOT EXISTS jobs (
    job_id          INTEGER PRIMARY KEY,
    title           TEXT NOT NULL,
    company         TEXT NOT NULL,
    company_tier    TEXT,
    city            TEXT NOT NULL,
    experience_min  REAL,
    experience_max  REAL,
    experience_label TEXT,
    salary_min_lpa  REAL,
    salary_max_lpa  REAL,
    salary_avg_lpa  REAL,
    skills          TEXT,          -- JSON array
    skills_raw      TEXT,          -- comma-separated (for FTS)
    description     TEXT,
    work_mode       TEXT,
    posted_date     TEXT,
    source          TEXT
);
"""

CREATE_SKILLS_TABLE = """
CREATE TABLE IF NOT EXISTS skill_occurrences (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id      INTEGER REFERENCES jobs(job_id),
    skill       TEXT NOT NULL,
    role        TEXT NOT NULL,
    city        TEXT NOT NULL,
    company_tier TEXT,
    salary_avg  REAL,
    posted_date TEXT
);
"""

CREATE_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_jobs_city ON jobs(city);",
    "CREATE INDEX IF NOT EXISTS idx_jobs_title ON jobs(title);",
    "CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company);",
    "CREATE INDEX IF NOT EXISTS idx_jobs_salary ON jobs(salary_avg_lpa);",
    "CREATE INDEX IF NOT EXISTS idx_jobs_date ON jobs(posted_date);",
    "CREATE INDEX IF NOT EXISTS idx_skills_skill ON skill_occurrences(skill);",
    "CREATE INDEX IF NOT EXISTS idx_skills_role ON skill_occurrences(role);",
    "CREATE INDEX IF NOT EXISTS idx_skills_city ON skill_occurrences(city);",
]

ANALYTICS_VIEWS = """
CREATE VIEW IF NOT EXISTS v_city_demand AS
SELECT city, title AS role,
       COUNT(*) AS job_count,
       ROUND(AVG(salary_avg_lpa), 1) AS avg_salary,
       ROUND(MIN(salary_min_lpa), 1) AS min_salary,
       ROUND(MAX(salary_max_lpa), 1) AS max_salary
FROM jobs
GROUP BY city, title
ORDER BY city, job_count DESC;

CREATE VIEW IF NOT EXISTS v_skill_demand AS
SELECT skill,
       COUNT(*) AS total_jobs,
       ROUND(AVG(salary_avg), 1) AS avg_salary,
       COUNT(DISTINCT city) AS cities_present
FROM skill_occurrences
GROUP BY skill
ORDER BY total_jobs DESC;

CREATE VIEW IF NOT EXISTS v_salary_by_role AS
SELECT title AS role,
       company_tier,
       COUNT(*) AS job_count,
       ROUND(AVG(salary_avg_lpa), 1) AS avg_salary,
       ROUND(AVG(salary_min_lpa), 1) AS avg_min_salary,
       ROUND(AVG(salary_max_lpa), 1) AS avg_max_salary
FROM jobs
GROUP BY title, company_tier
ORDER BY avg_salary DESC;

CREATE VIEW IF NOT EXISTS v_remote_trends AS
SELECT work_mode,
       title AS role,
       city,
       COUNT(*) AS job_count,
       ROUND(AVG(salary_avg_lpa), 1) AS avg_salary
FROM jobs
GROUP BY work_mode, title, city
ORDER BY job_count DESC;
"""


def build_database(n_jobs=50000):
    """Generate data and build the SQLite database."""
    print(f"\n{'='*55}")
    print("  INDIAN JOB MARKET ANALYZER — Database Builder")
    print(f"{'='*55}\n")

    # Generate data
    listings = generate_dataset(n_jobs)

    # Connect
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")

    # Schema
    print("Creating schema...")
    conn.execute(CREATE_JOBS_TABLE)
    conn.execute(CREATE_SKILLS_TABLE)
    for idx in CREATE_INDEXES:
        conn.execute(idx)

    # Insert jobs
    print("Inserting jobs...")
    job_rows = [
        (r["job_id"], r["title"], r["company"], r["company_tier"],
         r["city"], r["experience_min"], r["experience_max"], r["experience_label"],
         r["salary_min_lpa"], r["salary_max_lpa"], r["salary_avg_lpa"],
         r["skills"], r["skills_raw"], r["description"],
         r["work_mode"], r["posted_date"], r["source"])
        for r in listings
    ]
    conn.executemany("""
        INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, job_rows)

    # Expand skills into skill_occurrences
    print("Building skill occurrence table...")
    skill_rows = []
    for r in listings:
        skills = json.loads(r["skills"])
        for skill in skills:
            skill_rows.append((
                r["job_id"], skill, r["title"], r["city"],
                r["company_tier"], r["salary_avg_lpa"], r["posted_date"]
            ))
    conn.executemany("""
        INSERT INTO skill_occurrences (job_id, skill, role, city, company_tier, salary_avg, posted_date)
        VALUES (?,?,?,?,?,?,?)
    """, skill_rows)

    # Views
    print("Creating analytics views...")
    for stmt in ANALYTICS_VIEWS.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            conn.execute(stmt + ";")

    conn.commit()

    # Verification
    counts = {
        "jobs": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
        "skill_occurrences": conn.execute("SELECT COUNT(*) FROM skill_occurrences").fetchone()[0],
    }
    conn.close()

    print(f"\n✓ Database built: {DB_PATH}")
    print(f"  • Jobs:              {counts['jobs']:,}")
    print(f"  • Skill occurrences: {counts['skill_occurrences']:,}")
    db_size = os.path.getsize(DB_PATH) / (1024 * 1024)
    print(f"  • Database size:     {db_size:.1f} MB")
    return DB_PATH


def run_sample_queries(db_path=DB_PATH):
    """Run sample analytics queries to validate the database."""
    conn = sqlite3.connect(db_path)
    print("\n" + "─"*50)
    print("SAMPLE ANALYTICS QUERIES")
    print("─"*50)

    # Top 10 skills
    print("\n▶ Top 10 In-Demand Skills:")
    rows = conn.execute("""
        SELECT skill, total_jobs, avg_salary
        FROM v_skill_demand LIMIT 10
    """).fetchall()
    for r in rows:
        print(f"   {r[0]:<25} {r[1]:>6,} jobs   ₹{r[2]} LPA avg")

    # Salary by role
    print("\n▶ Average Salary by Role (MNC tier):")
    rows = conn.execute("""
        SELECT role, avg_salary, job_count
        FROM v_salary_by_role
        WHERE company_tier = 'Tier 1 MNC'
        ORDER BY avg_salary DESC LIMIT 8
    """).fetchall()
    for r in rows:
        print(f"   {r[0]:<30} ₹{r[1]} LPA  ({r[2]} jobs)")

    # City demand
    print("\n▶ Top Cities by Job Volume:")
    rows = conn.execute("""
        SELECT city, COUNT(*) as jobs, ROUND(AVG(salary_avg_lpa),1) as avg_sal
        FROM jobs GROUP BY city ORDER BY jobs DESC LIMIT 8
    """).fetchall()
    for r in rows:
        print(f"   {r[0]:<15} {r[1]:>5,} jobs   ₹{r[2]} LPA avg")

    # Work mode
    print("\n▶ Work Mode Distribution:")
    rows = conn.execute("""
        SELECT work_mode, COUNT(*) as cnt,
               ROUND(100.0*COUNT(*)/50000, 1) as pct
        FROM jobs GROUP BY work_mode ORDER BY cnt DESC
    """).fetchall()
    for r in rows:
        print(f"   {r[0]:<12} {r[1]:>6,} ({r[2]}%)")

    conn.close()


if __name__ == "__main__":
    db = build_database(50000)
    run_sample_queries(db)
