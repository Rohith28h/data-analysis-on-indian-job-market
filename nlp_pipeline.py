"""
NLP Pipeline — Extract skills, roles, salary bands from raw job descriptions
Uses NLTK + keyword matching + rule-based extraction
"""

import re
import json
import nltk
from collections import Counter
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords

# Download NLTK data quietly
for pkg in ["punkt", "stopwords", "punkt_tab"]:
    try:
        nltk.download(pkg, quiet=True)
    except Exception:
        pass

# ── Master skill taxonomy ─────────────────────────────────────────────────────

SKILL_TAXONOMY = {
    # Languages
    "Python": ["python", "py"], "Java": ["java", "java8", "java11"],
    "JavaScript": ["javascript", "js", "es6", "es2015"],
    "TypeScript": ["typescript", "ts"], "C++": ["c++", "cpp"],
    "R": [r"\br\b", "r language"], "Go": ["golang", r"\bgo\b"],
    "Rust": ["rust"], "Scala": ["scala"], "Kotlin": ["kotlin"],
    "Swift": ["swift"], "PHP": ["php"], "Ruby": ["ruby"],
    "Shell/Bash": ["bash", "shell script", "bash scripting"],

    # Web Frameworks
    "React": ["react", "reactjs", "react.js"],
    "Vue.js": ["vue", "vuejs", "vue.js"], "Angular": ["angular", "angularjs"],
    "Next.js": ["nextjs", "next.js"], "Node.js": ["node.js", "nodejs", "node"],
    "Django": ["django"], "FastAPI": ["fastapi"], "Flask": ["flask"],
    "Spring Boot": ["spring boot", "springboot", "spring framework"],
    "Express.js": ["express", "expressjs"],

    # Data & ML
    "TensorFlow": ["tensorflow", "tf"],
    "PyTorch": ["pytorch", "torch"], "Scikit-learn": ["scikit-learn", "sklearn"],
    "Pandas": ["pandas"], "NumPy": ["numpy"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl", "neural network"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision", "cv", "image recognition"],
    "MLflow": ["mlflow"], "Spark": ["apache spark", "pyspark", "spark"],
    "Kafka": ["kafka", "apache kafka"],
    "Statistics": ["statistics", "statistical analysis", "statistical modeling"],

    # Cloud & Infra
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "Azure": ["azure", "microsoft azure"], "GCP": ["gcp", "google cloud"],
    "Docker": ["docker", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform", "iac", "infrastructure as code"],
    "CI/CD": ["ci/cd", "cicd", "jenkins", "github actions", "gitlab ci"],
    "Ansible": ["ansible"], "Linux": ["linux", "unix"],

    # Databases
    "SQL": ["sql", "mysql", "postgresql", "postgres", "oracle db"],
    "MongoDB": ["mongodb", "mongo"], "Redis": ["redis"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Elasticsearch": ["elasticsearch", "elk stack"],
    "Cassandra": ["cassandra"], "DynamoDB": ["dynamodb"],

    # BI & Analytics
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["excel", "ms excel", "advanced excel", "excel vba"],
    "Google Analytics": ["google analytics", "ga4"],
    "Data Visualization": ["data visualization", "data viz"],
    "Looker": ["looker", "looker studio"],

    # Tools & Practices
    "Git": ["git", "github", "gitlab", "version control"],
    "JIRA": ["jira", "atlassian"], "Agile": ["agile", "scrum", "kanban"],
    "REST APIs": ["rest api", "restful", "api development"],
    "Microservices": ["microservices", "service mesh"],
    "GraphQL": ["graphql"], "Figma": ["figma"],
    "Postman": ["postman"], "Selenium": ["selenium"],
    "Cybersecurity": ["cybersecurity", "information security", "infosec"],
    "Penetration Testing": ["penetration testing", "pen testing", "ethical hacking"],
    "ISO 27001": ["iso 27001", "soc2", "compliance"],
}

SALARY_PATTERNS = [
    r'(\d+(?:\.\d+)?)\s*[-–to]+\s*(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?(?:\s+per\s+annum)?|l\.?p\.?a)',
    r'(?:salary|ctc|package)[\s:]+(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)',
    r'(?:upto|up\s+to|max)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?)',
    r'(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?)',
]


class NLPPipeline:
    def __init__(self):
        try:
            self.stop_words = set(stopwords.words("english"))
        except Exception:
            self.stop_words = set()
        self._compile_patterns()

    def _compile_patterns(self):
        self.skill_patterns = {}
        for skill, patterns in SKILL_TAXONOMY.items():
            compiled = []
            for p in patterns:
                try:
                    compiled.append(re.compile(r'\b' + p + r'\b', re.IGNORECASE))
                except re.error:
                    compiled.append(re.compile(re.escape(p), re.IGNORECASE))
            self.skill_patterns[skill] = compiled

    def extract_skills(self, text):
        """Extract skills from job description text."""
        found = []
        text_lower = text.lower()
        for skill, patterns in self.skill_patterns.items():
            for pattern in patterns:
                if pattern.search(text_lower):
                    found.append(skill)
                    break
        return list(set(found))

    def extract_salary(self, text):
        """Parse salary range from text. Returns (min, max) in LPA or (None, None)."""
        text_lower = text.lower()
        for pattern in SALARY_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    try:
                        return float(groups[0]), float(groups[1])
                    except (ValueError, TypeError):
                        pass
                elif len(groups) == 1:
                    try:
                        val = float(groups[0])
                        return val * 0.8, val
                    except (ValueError, TypeError):
                        pass
        return None, None

    def classify_experience(self, text):
        """Infer seniority from job description text."""
        text_lower = text.lower()
        exp_match = re.search(r'(\d+)\+?\s*(?:to|-)\s*(\d+)\s*years?', text_lower)
        if not exp_match:
            exp_match = re.search(r'(\d+)\+?\s*years?\s+(?:of\s+)?experience', text_lower)

        if exp_match:
            years = int(exp_match.group(1))
            if years <= 1: return "Fresher"
            elif years <= 3: return "Junior"
            elif years <= 6: return "Mid-level"
            elif years <= 10: return "Senior"
            else: return "Lead/Principal"
        return "Unknown"

    def process_description(self, description):
        """Full NLP pass on a job description."""
        skills = self.extract_skills(description)
        sal_min, sal_max = self.extract_salary(description)
        seniority = self.classify_experience(description)
        return {
            "extracted_skills": skills,
            "skill_count": len(skills),
            "salary_extracted_min": sal_min,
            "salary_extracted_max": sal_max,
            "seniority_inferred": seniority,
        }

    def aggregate_skill_stats(self, jobs_data):
        """Compute skill frequency and co-occurrence across all jobs."""
        skill_counter = Counter()
        role_skill_map = {}

        for job in jobs_data:
            skills = json.loads(job.get("skills", "[]")) if isinstance(job.get("skills"), str) else job.get("skills", [])
            for s in skills:
                skill_counter[s] += 1
            role = job.get("title", "Unknown")
            if role not in role_skill_map:
                role_skill_map[role] = Counter()
            for s in skills:
                role_skill_map[role][s] += 1

        return {
            "top_skills": skill_counter.most_common(30),
            "role_skill_map": {r: dict(c.most_common(10)) for r, c in role_skill_map.items()},
        }


if __name__ == "__main__":
    pipeline = NLPPipeline()
    test_desc = "We need a Senior Data Scientist with 5+ years experience in Python, TensorFlow, and Spark. Salary: 20-35 LPA."
    result = pipeline.process_description(test_desc)
    print("Skills found:", result["extracted_skills"])
    print("Salary:", result["salary_extracted_min"], "-", result["salary_extracted_max"], "LPA")
    print("Seniority:", result["seniority_inferred"])
