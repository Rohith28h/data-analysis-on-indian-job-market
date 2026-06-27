"""
Analytics Engine — Queries SQLite and exports structured JSON for the dashboard
"""

import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "database/jobs.db")
OUT_PATH = os.path.join(os.path.dirname(__file__), "data/analytics.json")


def fetch(conn, query, params=()):
    rows = conn.execute(query, params).fetchall()
    cols = [d[0] for d in conn.execute(query, params).description] if rows else []
    # Re-execute to get description
    cur = conn.execute(query, params)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return [dict(zip(cols, row)) for row in rows]


def build_analytics(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    out = {}

    # 1. KPI Summary
    kpi = conn.execute("""
        SELECT COUNT(*) as total_jobs,
               COUNT(DISTINCT company) as companies,
               COUNT(DISTINCT city) as cities,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary,
               ROUND(MAX(salary_max_lpa),1) as max_salary,
               COUNT(DISTINCT title) as roles
        FROM jobs
    """).fetchone()
    out["kpis"] = {
        "total_jobs": kpi[0], "companies": kpi[1], "cities": kpi[2],
        "avg_salary": kpi[3], "max_salary": kpi[4], "roles": kpi[5]
    }

    # 2. Top 25 skills by demand + avg salary
    out["top_skills"] = fetch(conn, """
        SELECT skill, total_jobs, avg_salary, cities_present
        FROM v_skill_demand LIMIT 25
    """)

    # 3. Salary by role + company tier (heatmap data)
    out["salary_heatmap"] = fetch(conn, """
        SELECT role, company_tier,
               ROUND(AVG(avg_salary),1) as salary,
               SUM(job_count) as jobs
        FROM v_salary_by_role
        GROUP BY role, company_tier
        ORDER BY role, company_tier
    """)

    # 4. City-wise job demand
    out["city_demand"] = fetch(conn, """
        SELECT city,
               COUNT(*) as total_jobs,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary,
               COUNT(DISTINCT title) as roles_available
        FROM jobs
        GROUP BY city
        ORDER BY total_jobs DESC
    """)

    # 5. Role distribution (pie)
    out["role_distribution"] = fetch(conn, """
        SELECT title as role, COUNT(*) as count,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary
        FROM jobs
        GROUP BY title
        ORDER BY count DESC
    """)

    # 6. Work mode by city
    out["work_mode"] = fetch(conn, """
        SELECT work_mode, COUNT(*) as count,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary
        FROM jobs
        GROUP BY work_mode
        ORDER BY count DESC
    """)

    # 7. Salary distribution (histogram bins)
    bins = [(0,10),(10,20),(20,30),(30,40),(40,60),(60,100),(100,999)]
    salary_dist = []
    for lo, hi in bins:
        cnt = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE salary_avg_lpa >= ? AND salary_avg_lpa < ?",
            (lo, hi)
        ).fetchone()[0]
        label = f"₹{lo}-{hi}L" if hi < 999 else f"₹{lo}L+"
        salary_dist.append({"range": label, "count": cnt, "lo": lo, "hi": hi})
    out["salary_distribution"] = salary_dist

    # 8. Experience band vs salary
    out["exp_salary"] = fetch(conn, """
        SELECT experience_label,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary,
               COUNT(*) as job_count,
               ROUND(AVG(experience_min),1) as avg_exp
        FROM jobs
        WHERE experience_label != 'Unknown'
        GROUP BY experience_label
        ORDER BY avg_exp
    """)

    # 9. Monthly trend (jobs posted per week over last 90 days)
    out["posting_trend"] = fetch(conn, """
        SELECT substr(posted_date, 1, 7) as month,
               COUNT(*) as jobs_posted,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary
        FROM jobs
        GROUP BY month
        ORDER BY month
    """)

    # 10. Top skills per city (top 5 per city)
    city_skills_raw = fetch(conn, """
        SELECT city, skill, COUNT(*) as cnt,
               ROUND(AVG(salary_avg),1) as avg_sal
        FROM skill_occurrences
        GROUP BY city, skill
        ORDER BY city, cnt DESC
    """)
    city_skills = {}
    for row in city_skills_raw:
        c = row["city"]
        if c not in city_skills:
            city_skills[c] = []
        if len(city_skills[c]) < 8:
            city_skills[c].append({"skill": row["skill"], "count": row["cnt"], "avg_salary": row["avg_sal"]})
    out["city_top_skills"] = city_skills

    # 11. Company tier salary comparison
    out["tier_salary"] = fetch(conn, """
        SELECT company_tier,
               ROUND(AVG(salary_avg_lpa),1) as avg_salary,
               ROUND(MIN(salary_min_lpa),1) as min_salary,
               ROUND(MAX(salary_max_lpa),1) as max_salary,
               COUNT(*) as job_count
        FROM jobs
        GROUP BY company_tier
        ORDER BY avg_salary DESC
    """)

    # 12. Skill co-occurrence — which skills appear together most
    out["skill_cooccurrence"] = fetch(conn, """
        SELECT a.skill as skill1, b.skill as skill2, COUNT(*) as co_count
        FROM skill_occurrences a
        JOIN skill_occurrences b ON a.job_id = b.job_id AND a.skill < b.skill
        GROUP BY a.skill, b.skill
        HAVING co_count > 500
        ORDER BY co_count DESC
        LIMIT 30
    """)

    conn.close()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(out, f, indent=2)
    print(f"✓ Analytics exported → {OUT_PATH}")
    return out


if __name__ == "__main__":
    data = build_analytics()
    print(f"\nKPIs: {data['kpis']}")
    print(f"Top skill: {data['top_skills'][0]}")
