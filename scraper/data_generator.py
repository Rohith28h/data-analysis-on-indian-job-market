"""
Indian Job Market Data Generator
Simulates realistic job listing data representative of Indian job boards
(Naukri, LinkedIn, Indeed India) for analysis pipeline demonstration.
"""

import random
import sqlite3
import json
from datetime import datetime, timedelta
from faker import Faker

fake = Faker('en_IN')
random.seed(42)

# ── Realistic Indian job market data ──────────────────────────────────────────

CITIES = {
    "Bengaluru": 0.22, "Mumbai": 0.18, "Hyderabad": 0.14, "Delhi NCR": 0.13,
    "Pune": 0.10, "Chennai": 0.08, "Kolkata": 0.04, "Ahmedabad": 0.03,
    "Jaipur": 0.02, "Kochi": 0.02, "Chandigarh": 0.01, "Indore": 0.01,
    "Noida": 0.01, "Gurugram": 0.01,
}

ROLES = {
    "Software Engineer": {"weight": 0.14, "base_salary": (8, 25)},
    "Data Scientist": {"weight": 0.09, "base_salary": (10, 30)},
    "Data Analyst": {"weight": 0.08, "base_salary": (5, 18)},
    "Backend Developer": {"weight": 0.10, "base_salary": (8, 22)},
    "Frontend Developer": {"weight": 0.08, "base_salary": (6, 20)},
    "Full Stack Developer": {"weight": 0.09, "base_salary": (8, 24)},
    "DevOps Engineer": {"weight": 0.06, "base_salary": (10, 28)},
    "ML Engineer": {"weight": 0.07, "base_salary": (12, 35)},
    "Cloud Architect": {"weight": 0.04, "base_salary": (20, 50)},
    "Product Manager": {"weight": 0.05, "base_salary": (15, 40)},
    "QA Engineer": {"weight": 0.06, "base_salary": (4, 15)},
    "UI/UX Designer": {"weight": 0.05, "base_salary": (5, 18)},
    "Business Analyst": {"weight": 0.05, "base_salary": (6, 20)},
    "Cybersecurity Analyst": {"weight": 0.04, "base_salary": (8, 25)},
}

SKILLS_BY_ROLE = {
    "Software Engineer": ["Python", "Java", "C++", "Git", "REST APIs", "SQL", "Agile", "Docker", "Microservices", "Spring Boot"],
    "Data Scientist": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "SQL", "Pandas", "NumPy", "Statistics", "Scikit-learn", "Jupyter", "R", "Deep Learning"],
    "Data Analyst": ["SQL", "Excel", "Python", "Tableau", "Power BI", "Pandas", "Statistics", "Data Visualization", "Excel VBA", "Google Analytics"],
    "Backend Developer": ["Python", "Java", "Node.js", "Django", "FastAPI", "SQL", "PostgreSQL", "Redis", "Docker", "REST APIs", "MongoDB", "Spring Boot"],
    "Frontend Developer": ["JavaScript", "React", "Vue.js", "HTML/CSS", "TypeScript", "Redux", "Webpack", "Next.js", "Tailwind CSS", "Figma"],
    "Full Stack Developer": ["React", "Node.js", "Python", "JavaScript", "SQL", "MongoDB", "Docker", "REST APIs", "TypeScript", "AWS"],
    "DevOps Engineer": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Linux", "Python", "Ansible", "Jenkins", "Azure", "GitOps"],
    "ML Engineer": ["Python", "TensorFlow", "PyTorch", "Kubernetes", "MLflow", "AWS", "Docker", "Spark", "Kafka", "Deep Learning", "NLP"],
    "Cloud Architect": ["AWS", "Azure", "GCP", "Terraform", "Kubernetes", "Microservices", "Docker", "Security", "Networking", "Cost Optimization"],
    "Product Manager": ["Agile", "Scrum", "JIRA", "Roadmapping", "Analytics", "SQL", "Figma", "A/B Testing", "Stakeholder Management", "OKRs"],
    "QA Engineer": ["Selenium", "Python", "JIRA", "TestNG", "Postman", "SQL", "Agile", "Cypress", "JMeter", "Manual Testing"],
    "UI/UX Designer": ["Figma", "Adobe XD", "Sketch", "User Research", "Prototyping", "Wireframing", "CSS", "Design Systems", "Usability Testing"],
    "Business Analyst": ["SQL", "Excel", "Power BI", "Tableau", "JIRA", "Agile", "Requirements Analysis", "Visio", "Python", "Data Analysis"],
    "Cybersecurity Analyst": ["Network Security", "Python", "SIEM", "Penetration Testing", "Ethical Hacking", "Linux", "Firewalls", "ISO 27001", "Cloud Security"],
}

COMPANIES = {
    "Tier 1 MNC": {
        "names": ["Google India", "Microsoft India", "Amazon India", "Meta India", "Apple India", "Salesforce", "Adobe Systems", "Oracle India"],
        "salary_multiplier": 1.8, "weight": 0.08
    },
    "Indian IT Giant": {
        "names": ["TCS", "Infosys", "Wipro", "HCL Technologies", "Tech Mahindra", "LTIMindtree", "Mphasis"],
        "salary_multiplier": 0.85, "weight": 0.22
    },
    "Indian Unicorn": {
        "names": ["Flipkart", "Swiggy", "Zomato", "Razorpay", "CRED", "Meesho", "Dream11", "PhonePe", "Groww", "BrowserStack"],
        "salary_multiplier": 1.4, "weight": 0.15
    },
    "Mid-size Product": {
        "names": ["Freshworks", "Zoho", "Postman", "CleverTap", "MoEngage", "Chargebee", "Browserstack", "Hasura"],
        "salary_multiplier": 1.2, "weight": 0.12
    },
    "Global Captive": {
        "names": ["Goldman Sachs Technology", "JP Morgan Tech", "Deutsche Bank IT", "Citi Technology", "HSBC Tech", "Barclays Tech"],
        "salary_multiplier": 1.5, "weight": 0.10
    },
    "Startup": {
        "names": ["Lenskart", "Urban Company", "Cars24", "Ola Electric", "Slice", "Fi Money", "Jar", "Leadsquared"],
        "salary_multiplier": 1.1, "weight": 0.18
    },
    "SME/Services": {
        "names": ["Cybage", "Persistent Systems", "Mastech Digital", "Hexaware", "Niit Technologies", "Sonata Software"],
        "salary_multiplier": 0.75, "weight": 0.15
    },
}

EXPERIENCE_BANDS = [
    ("Fresher", 0, 1, 0.15),
    ("Junior", 1, 3, 0.28),
    ("Mid-level", 3, 6, 0.30),
    ("Senior", 6, 10, 0.18),
    ("Lead/Principal", 10, 18, 0.07),
    ("Director/VP", 15, 25, 0.02),
]

JOB_DESCRIPTION_TEMPLATES = [
    "We are looking for a talented {role} to join our growing team. You will work on {project_type} projects using {primary_skills}. Strong experience in {secondary_skills} is required. The ideal candidate should have {exp_years}+ years of experience.",
    "Exciting opportunity for a {role} at {company}. Responsibilities include designing and implementing {project_type} solutions, collaborating with cross-functional teams, and ensuring high code quality. Must-have: {primary_skills}. Good to have: {secondary_skills}.",
    "Join our dynamic team as a {role}. You'll be responsible for building scalable {project_type} systems. Key requirements: proficiency in {primary_skills}, experience with {secondary_skills}, and {exp_years} years of relevant experience.",
    "We are hiring a {role} to strengthen our engineering team. This role involves end-to-end ownership of {project_type} features. Technical stack includes {primary_skills}. Familiarity with {secondary_skills} will be an added advantage.",
]

PROJECT_TYPES = [
    "enterprise SaaS", "fintech", "e-commerce", "data platform", "cloud migration",
    "microservices", "real-time analytics", "mobile-first", "AI/ML", "cybersecurity",
    "ERP", "CRM", "healthcare tech", "edtech", "logistics"
]


def generate_salary(role_info, company_tier, exp_band):
    base_min, base_max = role_info["base_salary"]
    multiplier = company_tier["salary_multiplier"]
    exp_factor = 1 + (exp_band[1] * 0.08)

    salary_min = round(base_min * multiplier * exp_factor * random.uniform(0.9, 1.0), 1)
    salary_max = round(base_max * multiplier * exp_factor * random.uniform(1.0, 1.15), 1)
    salary_min = max(2.0, salary_min)
    salary_max = max(salary_min + 2, salary_max)
    return salary_min, salary_max


def generate_job_listing(job_id):
    # Pick role
    roles = list(ROLES.keys())
    role_weights = [ROLES[r]["weight"] for r in roles]
    role = random.choices(roles, weights=role_weights)[0]
    role_info = ROLES[role]

    # Pick company tier
    tiers = list(COMPANIES.keys())
    tier_weights = [COMPANIES[t]["weight"] for t in tiers]
    tier_name = random.choices(tiers, weights=tier_weights)[0]
    company_tier = COMPANIES[tier_name]
    company = random.choice(company_tier["names"])

    # Pick city
    cities = list(CITIES.keys())
    city_weights = list(CITIES.values())
    city = random.choices(cities, weights=city_weights)[0]

    # Experience band
    exp_band = random.choices(
        EXPERIENCE_BANDS, weights=[b[3] for b in EXPERIENCE_BANDS]
    )[0]
    exp_years = random.randint(exp_band[1], max(exp_band[1], exp_band[2]))

    # Skills
    all_skills = SKILLS_BY_ROLE[role]
    num_skills = random.randint(4, min(8, len(all_skills)))
    selected_skills = random.sample(all_skills, num_skills)
    primary_skills = ", ".join(selected_skills[:3])
    secondary_skills = ", ".join(selected_skills[3:])

    # Salary
    salary_min, salary_max = generate_salary(role_info, company_tier, exp_band)

    # Job description
    template = random.choice(JOB_DESCRIPTION_TEMPLATES)
    description = template.format(
        role=role, company=company,
        project_type=random.choice(PROJECT_TYPES),
        primary_skills=primary_skills,
        secondary_skills=secondary_skills,
        exp_years=exp_years
    )

    # Date
    days_ago = random.randint(0, 90)
    posted_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

    # Work mode
    work_mode = random.choices(
        ["Remote", "Hybrid", "On-site"],
        weights=[0.25, 0.45, 0.30]
    )[0]

    return {
        "job_id": job_id,
        "title": role,
        "company": company,
        "company_tier": tier_name,
        "city": city,
        "experience_min": exp_band[1],
        "experience_max": exp_band[2],
        "experience_label": exp_band[0],
        "salary_min_lpa": salary_min,
        "salary_max_lpa": salary_max,
        "salary_avg_lpa": round((salary_min + salary_max) / 2, 1),
        "skills": json.dumps(selected_skills),
        "skills_raw": ", ".join(selected_skills),
        "description": description,
        "work_mode": work_mode,
        "posted_date": posted_date,
        "source": random.choice(["Naukri", "LinkedIn", "Indeed India", "Glassdoor"]),
    }


def generate_dataset(n=50000, db_path="../database/jobs.db"):
    print(f"Generating {n:,} job listings...")
    listings = [generate_job_listing(i + 1) for i in range(n)]
    print(f"✓ Generated {len(listings):,} listings")
    return listings


if __name__ == "__main__":
    data = generate_dataset(50000)
    print(f"Sample: {data[0]['title']} @ {data[0]['company']} | {data[0]['city']} | ₹{data[0]['salary_min_lpa']}-{data[0]['salary_max_lpa']} LPA")
    print(f"Skills: {data[0]['skills_raw']}")
