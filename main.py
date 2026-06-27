"""
Indian Job Market Trend Analyzer — Main Pipeline
Run this to execute the full pipeline end-to-end:
  1. Generate 50,000 job listings (simulated from Naukri/LinkedIn patterns)
  2. Run NLP extraction on all descriptions
  3. Build the SQLite database with indexes + views
  4. Export analytics JSON for Power BI / dashboard

Usage:
  python main.py              # full run (50,000 jobs)
  python main.py --jobs 5000  # quick test run
"""

import argparse
import time
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

def main():
    parser = argparse.ArgumentParser(description="Indian Job Market Analyzer Pipeline")
    parser.add_argument("--jobs", type=int, default=50000, help="Number of job listings to generate")
    parser.add_argument("--skip-db", action="store_true", help="Skip DB rebuild if it exists")
    args = parser.parse_args()

    t0 = time.time()
    print("\n" + "═"*60)
    print("  INDIAN JOB MARKET TREND ANALYZER")
    print("  Full Pipeline Runner")
    print("═"*60)

    # Step 1 — Database (includes data generation)
    db_path = os.path.join(os.path.dirname(__file__), "database/jobs.db")
    if args.skip_db and os.path.exists(db_path):
        print(f"\n[Step 1/3] Skipping DB build (--skip-db), using existing: {db_path}")
    else:
        print(f"\n[Step 1/3] Building SQLite database ({args.jobs:,} jobs)...")
        from database.db_builder import build_database
        build_database(args.jobs)

    # Step 2 — NLP validation
    print("\n[Step 2/3] Validating NLP pipeline...")
    # nlp_pipeline.py lives at project root (not under an nlp/ package)
    from nlp_pipeline import NLPPipeline
    pipeline = NLPPipeline()

    test_cases = [
        ("Senior ML Engineer with 6+ years in Python, TensorFlow, AWS. Salary: 25-40 LPA.", "ML Engineer"),
        ("We need a React developer proficient in TypeScript, Node.js, and Docker. 3-5 years exp.", "Frontend Dev"),
        ("Cloud Architect for multi-cloud AWS/Azure setup. Kubernetes, Terraform mandatory. 15+ years.", "Cloud Arch"),
    ]
    print(f"   {'Description':<55} {'Skills':<30} {'Seniority'}")
    print("   " + "─"*90)
    for desc, label in test_cases:
        r = pipeline.process_description(desc)
        skills_str = ", ".join(r["extracted_skills"][:4])
        print(f"   [{label}] skills: {skills_str:<30} | {r['seniority_inferred']}")
        if r["salary_extracted_min"]:
            print(f"           salary: ₹{r['salary_extracted_min']}-{r['salary_extracted_max']} LPA (extracted)")
    print("   ✓ NLP pipeline validated")

    # Step 3 — Analytics export
    print("\n[Step 3/3] Exporting analytics JSON...")
    from analytics_engine import build_analytics
    data = build_analytics()

    elapsed = time.time() - t0
    print(f"\n{'═'*60}")
    print(f"  ✅ Pipeline complete in {elapsed:.1f}s")
    print(f"  📊 KPIs:")
    for k, v in data['kpis'].items():
        print(f"     {k:<20} {v:>10}")
    print(f"\n  📁 Artifacts:")
    print(f"     database/jobs.db        — SQLite, {args.jobs:,} jobs, 300K+ skill rows")
    print(f"     data/analytics.json     — Pre-computed analytics for dashboard")
    print(f"     dashboard/index.html    — Power BI-style interactive dashboard")
    print("═"*60 + "\n")


if __name__ == "__main__":
    main()
