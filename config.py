import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

USERS_FILE = DATA_DIR / "users.json"
SEEN_FILE = DATA_DIR / "seen_jobs.json"

PLATFORMS = {
    "wwr": {"name": "WeWorkRemotely", "emoji": "🌍"},
    "remotive": {"name": "Remotive", "emoji": "💼"},
    "remoteok": {"name": "RemoteOK", "emoji": "🟢"},
    "torre": {"name": "Torre.ai (Colombia)", "emoji": "🇨🇴"},
    "linkedin": {"name": "LinkedIn Colombia", "emoji": "🔗"},
    "glassdoor": {"name": "Glassdoor Colombia", "emoji": "🏢"},
    "himalayas": {"name": "Himalayas", "emoji": "🏔️"},
    "getonboard": {"name": "GetOnBoard (LATAM)", "emoji": "🚀"},
}

# ── Áreas profesionales ─────────────────────────────────────

JOB_AREAS = {
    "dev": {"name": "Desarrollo / Programación", "emoji": "💻"},
    "design": {"name": "Diseño UI/UX / Gráfico", "emoji": "🎨"},
    "marketing": {"name": "Marketing / Community Manager", "emoji": "📱"},
    "data": {"name": "Data / Analytics / BI", "emoji": "📊"},
    "devops": {"name": "DevOps / Cloud / SysAdmin", "emoji": "☁️"},
    "product": {"name": "Product Manager / Scrum", "emoji": "📋"},
    "writing": {"name": "Redacción / Copywriting / SEO", "emoji": "✍️"},
    "support": {"name": "Soporte / Customer Success", "emoji": "🎧"},
    "sales": {"name": "Ventas / Business Dev", "emoji": "💰"},
    "other": {"name": "Otro (yo escribo)", "emoji": "✏️"},
}

# Keywords por área para filtrar ofertas
AREA_KEYWORDS = {
    "dev": ["developer", "engineer", "programmer", "frontend", "backend", "full stack",
            "fullstack", "full-stack", "react", "python", "javascript", "typescript",
            "node", "java", "software", "web dev", "mobile dev", "ios", "android"],
    "design": ["designer", "ui/ux", "ux", "ui", "graphic", "figma", "photoshop",
               "illustrator", "creative", "visual", "brand", "design"],
    "marketing": ["marketing", "community manager", "social media", "content",
                  "growth", "seo", "sem", "ads", "campaign", "digital marketing",
                  "email marketing", "influencer"],
    "data": ["data", "analytics", "analyst", "bi ", "business intelligence",
             "data engineer", "data scientist", "machine learning", "sql", "tableau",
             "power bi", "etl", "python"],
    "devops": ["devops", "sre", "cloud", "aws", "azure", "gcp", "kubernetes",
               "docker", "infrastructure", "sysadmin", "platform engineer", "ci/cd"],
    "product": ["product manager", "product owner", "scrum master", "agile",
                "project manager", "program manager", "pm "],
    "writing": ["writer", "copywriter", "editor", "content writer", "seo",
                "copywriting", "redactor", "technical writer", "blog"],
    "support": ["support", "customer success", "help desk", "customer service",
                "account manager", "client", "cx "],
    "sales": ["sales", "business development", "account executive", "bdr", "sdr",
              "revenue", "partnerships"],
    "other": [],
}

# Skills específicos por área (para el segundo paso)
AREA_SKILLS = {
    "dev": {
        "react": "React", "nextjs": "Next.js", "typescript": "TypeScript",
        "nodejs": "Node.js", "python": "Python", "java": "Java",
        "vue": "Vue.js", "angular": "Angular", "flutter": "Flutter",
        "nestjs": "NestJS", "django": "Django", "rails": "Ruby on Rails",
        "fullstack": "Full Stack", "frontend": "Frontend", "backend": "Backend",
        "mobile": "Mobile (iOS/Android)",
    },
    "design": {
        "figma": "Figma", "photoshop": "Photoshop", "illustrator": "Illustrator",
        "ui": "UI Design", "ux": "UX Research", "webdesign": "Web Design",
        "branding": "Branding", "motion": "Motion Graphics", "3d": "3D Design",
    },
    "marketing": {
        "social": "Social Media", "cm": "Community Manager", "seo": "SEO/SEM",
        "content": "Content Marketing", "email": "Email Marketing",
        "ads": "Paid Ads (Google/Meta)", "growth": "Growth Hacking",
        "analytics_mkt": "Analytics", "influencer": "Influencer Marketing",
    },
    "data": {
        "sql": "SQL", "python_data": "Python", "tableau": "Tableau",
        "powerbi": "Power BI", "excel": "Excel avanzado", "ml": "Machine Learning",
        "etl": "ETL/Pipelines", "bigquery": "BigQuery", "spark": "Spark",
    },
    "devops": {
        "aws": "AWS", "azure": "Azure", "gcp": "GCP", "docker": "Docker",
        "kubernetes": "Kubernetes", "terraform": "Terraform", "cicd": "CI/CD",
        "linux": "Linux", "monitoring": "Monitoring",
    },
    "product": {
        "scrum": "Scrum", "kanban": "Kanban", "jira": "Jira",
        "roadmap": "Roadmapping", "discovery": "Product Discovery",
        "okr": "OKRs", "stakeholder": "Stakeholder Management",
    },
    "writing": {
        "blog": "Blog/Artículos", "copy": "Copywriting", "tech_writing": "Technical Writing",
        "seo_writing": "SEO Writing", "social_writing": "Social Media Content",
        "editing": "Editing", "translation": "Traducción",
    },
    "support": {
        "zendesk": "Zendesk", "intercom": "Intercom", "chat": "Live Chat",
        "onboarding": "Onboarding", "retention": "Retención",
        "technical_support": "Soporte Técnico",
    },
    "sales": {
        "b2b": "B2B", "b2c": "B2C", "saas_sales": "SaaS Sales",
        "crm": "CRM (HubSpot/Salesforce)", "cold": "Cold Outreach",
        "closing": "Closing", "partnerships": "Partnerships",
    },
    "other": {},
}

EXPERIENCE_LEVELS = {
    "junior": "Junior (0-2 años)",
    "mid": "Mid-Level (2-5 años)",
    "senior": "Senior (5+ años)",
    "any": "Cualquier nivel",
}

SALARY_RANGES = {
    "0-30k": "$0 - $30K USD/año",
    "30k-50k": "$30K - $50K USD/año",
    "50k-80k": "$50K - $80K USD/año",
    "80k-120k": "$80K - $120K USD/año",
    "120k+": "$120K+ USD/año",
    "any": "Cualquier salario",
}

DEFAULT_USER = {
    "platforms": ["wwr", "remotive", "remoteok", "torre", "linkedin"],
    "area": None,
    "skills": [],
    "custom_keywords": [],
    "experience": "any",
    "salary_range": "any",
    "cv_file_id": None,
    "cv_text": None,
    "name": None,
    "auto_notify": False,
    "notify_interval": 60,
    "onboarded": False,
    "blacklist": [],
}

# Companies known for spam/low quality postings
GLOBAL_SPAM_COMPANIES = [
    "crossover", "crossover for work",
    "confidential", "company confidential",
    "hiring", "we are hiring", "now hiring",
    "staffing", "recruitment agency",
    "n/a", "unknown", "test",
]

# Patterns that indicate spam
SPAM_PATTERNS = [
    "earn money", "work from home easy", "make $", "no experience needed",
    "unlimited income", "be your own boss", "mlm", "network marketing",
    "crypto trading", "forex", "binary options", "investment opportunity",
    "gana dinero", "trabaja desde casa fácil", "sin experiencia",
    "ingresos ilimitados",
]

BLACKLIST_FILE = DATA_DIR / "global_blacklist.json"


def load_global_blacklist() -> list[str]:
    if BLACKLIST_FILE.exists():
        with open(BLACKLIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_global_blacklist(bl: list[str]):
    with open(BLACKLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(bl, f, ensure_ascii=False, indent=2)


def add_to_user_blacklist(chat_id: str, company: str):
    user = get_user(chat_id)
    bl = user.get("blacklist", [])
    company_lower = company.lower().strip()
    if company_lower not in bl:
        bl.append(company_lower)
        update_user(chat_id, {"blacklist": bl})


def is_spam(job: dict, user_blacklist: list[str] = None) -> dict:
    """Check if a job looks like spam. Returns {'is_spam': bool, 'reason': str, 'warning': bool}"""
    title = job.get("title", "").lower()
    company = job.get("company", "").lower().strip()

    # User blacklist
    if user_blacklist:
        for bl in user_blacklist:
            if bl in company:
                return {"is_spam": True, "reason": "Empresa bloqueada por ti", "warning": False}

    # Global spam companies
    for spam in GLOBAL_SPAM_COMPANIES:
        if company == spam or (len(spam) > 5 and spam in company):
            return {"is_spam": True, "reason": "Empresa sospechosa", "warning": False}

    # Global blacklist (reported by users)
    global_bl = load_global_blacklist()
    for bl in global_bl:
        if bl in company:
            return {"is_spam": True, "reason": "Reportada por usuarios", "warning": False}

    # Spam patterns in title
    for pattern in SPAM_PATTERNS:
        if pattern in title:
            return {"is_spam": True, "reason": "Oferta sospechosa", "warning": False}

    # Warning signs (not blocked, just flagged)
    warnings = []
    if not company or company == "n/a":
        warnings.append("Sin nombre de empresa")
    if title.isupper() and len(title) > 10:
        warnings.append("Título en MAYÚSCULAS")
    if any(w in title for w in ["urgent", "urgente", "asap", "immediately"]):
        warnings.append("Urgencia excesiva")
    if "$" in title and any(c.isdigit() for c in title):
        warnings.append("Salario en el título")

    if warnings:
        return {"is_spam": False, "reason": ", ".join(warnings), "warning": True}

    return {"is_spam": False, "reason": "", "warning": False}


def load_users() -> dict:
    if USERS_FILE.exists():
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_users(users: dict):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def get_user(chat_id: str) -> dict:
    users = load_users()
    if chat_id not in users:
        users[chat_id] = DEFAULT_USER.copy()
        save_users(users)
    return users[chat_id]


def update_user(chat_id: str, data: dict):
    users = load_users()
    if chat_id not in users:
        users[chat_id] = DEFAULT_USER.copy()
    users[chat_id].update(data)
    save_users(users)


def toggle_platform(chat_id: str, platform: str) -> bool:
    user = get_user(chat_id)
    platforms = user.get("platforms", [])
    if platform in platforms:
        platforms.remove(platform)
        selected = False
    else:
        platforms.append(platform)
        selected = True
    update_user(chat_id, {"platforms": platforms})
    return selected


def toggle_skill(chat_id: str, skill: str) -> bool:
    user = get_user(chat_id)
    skills = user.get("skills", [])
    if skill in skills:
        skills.remove(skill)
        selected = False
    else:
        skills.append(skill)
        selected = True
    update_user(chat_id, {"skills": skills})
    return selected


def get_user_keywords(chat_id: str) -> list[str]:
    """Get search keywords based on user's selected skills.
    If user selected specific skills, ONLY use those (not generic area keywords).
    This prevents 'Next.js developer' from matching 'C# Software Engineer'."""
    user = get_user(chat_id)
    area = user.get("area", "")
    skills = user.get("skills", [])
    custom = user.get("custom_keywords", [])

    keywords = []

    # If user selected specific skills, use ONLY those as keywords
    if skills and area in AREA_SKILLS:
        for s in skills:
            name = AREA_SKILLS[area].get(s, s)
            keywords.append(name.lower())
            # Add common variations
            if name.lower() == "next.js":
                keywords.extend(["nextjs", "next.js", "next js"])
            elif name.lower() == "node.js":
                keywords.extend(["nodejs", "node.js", "node js"])
            elif name.lower() == "vue.js":
                keywords.extend(["vuejs", "vue.js", "vue js"])
            elif name.lower() == "full stack":
                keywords.extend(["fullstack", "full-stack", "full stack"])
    elif area and area in AREA_KEYWORDS:
        # No specific skills selected, use area keywords as fallback
        keywords.extend(AREA_KEYWORDS[area])

    # Custom keywords always added
    keywords.extend([k.lower() for k in custom])

    # Deduplicate
    return list(dict.fromkeys(keywords))


def get_search_query(chat_id: str) -> str:
    """Get a search query string for APIs that accept a query parameter.
    Builds a specific query from user skills."""
    user = get_user(chat_id)
    area = user.get("area", "")
    skills = user.get("skills", [])

    if skills and area in AREA_SKILLS:
        # Use top 2-3 skills as search query
        names = [AREA_SKILLS[area].get(s, s) for s in skills[:3]]
        return " ".join(names)
    elif area and area in AREA_KEYWORDS:
        return AREA_KEYWORDS[area][0] if AREA_KEYWORDS[area] else "remote"
    return "remote"


def load_seen() -> set:
    if SEEN_FILE.exists():
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen(seen: set):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)
