"""Controlled vocabulary used for explainable matching.

Free text (CVs, startup descriptions, founder bios) is mapped onto a small set of named
*concepts* via synonym lists. Matching then compares concept sets, so every point of a score
can be traced back to a concrete keyword that appeared in stored data.
"""
from __future__ import annotations

import re
from functools import lru_cache

# concept -> (kind, synonyms).  kind is "skill" or "domain".
CONCEPTS: dict[str, tuple[str, list[str]]] = {
    # ---------------------------------------------------------------- technical skills
    "Python": ("skill", ["python", "django", "flask", "fastapi", "pandas", "numpy"]),
    "JavaScript/TypeScript": ("skill", ["javascript", "typescript", "node.js", "nodejs", "node js"]),
    "React/Frontend": ("skill", ["react", "next.js", "nextjs", "frontend", "front-end", "vue", "angular", "ui engineering"]),
    "Java/JVM": ("skill", ["java", "kotlin", "spring boot", "scala"]),
    "Go": ("skill", ["golang", r"\bgo\b(?= (?:lang|developer|services|microservices))"]),
    "Rust/C++": ("skill", ["rust", "c\\+\\+", "cpp"]),
    "Machine Learning": ("skill", ["machine learning", r"\bml\b", "deep learning", "pytorch", "tensorflow", "scikit-learn", "model training", "neural network"]),
    "LLMs / GenAI": ("skill", ["llm", "llms", "large language model", "generative ai", "genai", "gpt", "rag", "retrieval-augmented", "foundation model", "language model", "prompt engineering", "fine-tuning", "fine tuning"]),
    "NLP": ("skill", ["nlp", "natural language", "text classification", "named entity"]),
    "Speech / Voice AI": ("skill", ["speech", "voice", "asr", "text-to-speech", "tts", "speech recognition", "voicebot", "voice bot"]),
    "Computer Vision": ("skill", ["computer vision", "image recognition", "opencv", "medical imaging", "radiology", "visual ai"]),
    "Data Engineering": ("skill", ["data engineering", "etl", "elt", "data pipeline", "data pipelines", "spark", "kafka", "airflow", "data warehouse", "snowflake", "bigquery", "data integration"]),
    "Analytics": ("skill", ["analytics", "business intelligence", "dashboards", "data analysis", "insights"]),
    "Databases / SQL": ("skill", ["sql", "postgres", "postgresql", "mysql", "mongodb", "database", "databases", "graphql"]),
    "Cloud & DevOps": ("skill", ["aws", "gcp", "azure", "cloud", "devops", "terraform", "ci/cd", "ci cd", "infrastructure"]),
    "Kubernetes / Containers": ("skill", ["kubernetes", "k8s", "docker", "containers", "container"]),
    "GPU / ML Infrastructure": ("skill", ["gpu", "gpus", "inference", "mlops", "model serving", "model deployment", "ai infrastructure", "ai cloud", "compute"]),
    "Distributed Systems": ("skill", ["distributed systems", "microservices", "scalability", "high availability", "low latency"]),
    "Observability": ("skill", ["observability", "monitoring", "opentelemetry", "tracing", "logs", "apm"]),
    "Testing / QA": ("skill", ["testing", "test automation", r"\bqa\b", "selenium", "cypress", "playwright", "unit tests", "test cases", "quality assurance"]),
    "APIs": ("skill", [r"\bapi\b", r"\bapis\b", "rest api", "api platform", "sdk", "sdks", "webhooks"]),
    "Security": ("skill", ["security", "cybersecurity", "authentication", "encryption", "fraud", "compliance"]),
    "Mobile": ("skill", ["android", r"\bios\b", "mobile app", "react native", "flutter"]),
    "Low-code / Internal tools": ("skill", ["low-code", "low code", "no-code", "no code", "internal tools", "internal apps", "workflow automation"]),
    "Product Management": ("skill", ["product management", "product manager", "roadmap", "user research", "product strategy"]),
    "Design / UX": ("skill", [r"\bux\b", "user experience", "ui/ux", "figma", "product design"]),
    "Growth / Marketing": ("skill", ["growth", "marketing", "seo", "campaigns", "customer engagement", "retention", "experimentation", "a/b testing", "conversion"]),
    "Sales / GTM": ("skill", ["sales", "go-to-market", "business development", "partnerships", "enterprise sales"]),
    "Open Source": ("skill", ["open source", "open-source", "github"]),
    "Hardware / Embedded": ("skill", ["embedded", "hardware", "firmware", "robotics", "iot", "electronics"]),
    "Aerospace / Propulsion": ("skill", ["aerospace", "rocket", "rockets", "launch vehicle", "propulsion", "satellite", "space"]),
    # ---------------------------------------------------------------- domains / industries
    "Artificial Intelligence": ("domain", ["artificial intelligence", r"\bai\b", "ai-first", "ai-powered", "ai startup", "ai/ml", "ai / ml"]),
    "Conversational AI": ("domain", ["conversational ai", "chatbot", "chatbots", "virtual assistant", "customer support automation", "ai agents", "agentic", "contact center", "contact centre"]),
    "Developer Tools": ("domain", ["developer tools", "developer platform", "developers", "devtools", "developer experience", "software development", "engineering teams"]),
    "SaaS": ("domain", [r"\bsaas\b", "software-as-a-service", "b2b software", "b2b saas", "subscription"]),
    "Enterprise Software": ("domain", ["enterprise", "enterprises", "it service management", "workflow", "digital adoption", "employee experience"]),
    "Fintech": ("domain", ["fintech", "payments", "payment", "banking", "lending", "credit", "upi", "financial services", "card issuance", "neobank", "kyc", "billing", "subscription billing", "invoicing"]),
    "Identity / RegTech": ("domain", ["kyc", "identity verification", "onboarding verification", "regtech", "background verification", "fraud prevention", "risk"]),
    "HR Tech": ("domain", ["hr tech", "hrms", "payroll", "human resources", "talent", "hiring", "recruitment", "employee"]),
    "Marketing Tech": ("domain", ["martech", "marketing automation", "customer engagement", "omnichannel", "personalization", "personalisation", "user engagement", "conversion optimization", "experimentation platform"]),
    "E-commerce / Retail": ("domain", ["e-commerce", "ecommerce", "retail", "fashion", "shopping"]),
    "Healthcare": ("domain", ["healthcare", "health", "medical", "radiology", "hospital", "diagnostics"]),
    "Indian Languages / Bharat": ("domain", ["indic", "indian languages", "vernacular", "multilingual", "bharat", "hindi"]),
    "Deep Tech / Space": ("domain", ["deep tech", "deeptech", "space tech", "spacetech", "space", "launch vehicle", "satellite"]),
    "Data & Analytics": ("domain", ["data platform", "analytics", "business intelligence", "decision sciences", "data science"]),
    "Cloud Infrastructure": ("domain", ["cloud infrastructure", "ai cloud", "data center", "data centre", "gpu cloud", "infrastructure"]),
    "Education": ("domain", ["edtech", "education", r"(?<!machine )(?<!deep )(?<!reinforcement )(?<!federated )\blearning\b", "students"]),
}

# Implied concepts per sector. A startup in "Fintech Infrastructure" is assumed to work with APIs
# even if its one-line description does not literally say so. These are shown separately in
# explanations ("implied by sector") so the user can see what came from text and what from category.
SECTOR_CONCEPTS: dict[str, list[str]] = {
    "AI / ML": ["Artificial Intelligence", "Machine Learning", "Python", "Data & Analytics"],
    "AI Infrastructure": ["Artificial Intelligence", "GPU / ML Infrastructure", "Machine Learning", "Cloud & DevOps", "Kubernetes / Containers", "Cloud Infrastructure"],
    "Conversational AI": ["Conversational AI", "Artificial Intelligence", "NLP", "LLMs / GenAI"],
    "Developer Tools": ["Developer Tools", "APIs", "Open Source", "Cloud & DevOps"],
    "B2B SaaS": ["SaaS", "Product Management", "APIs"],
    "Enterprise Software": ["Enterprise Software", "SaaS", "Product Management"],
    "Fintech Infrastructure": ["Fintech", "APIs", "Security", "Distributed Systems"],
    "HR Tech": ["HR Tech", "SaaS", "Enterprise Software"],
    "Marketing Tech": ["Marketing Tech", "Growth / Marketing", "Analytics", "SaaS"],
    "Deep Tech": ["Deep Tech / Space", "Hardware / Embedded"],
}

SECTORS = list(SECTOR_CONCEPTS)
STAGES = ["Seed", "Series A", "Series B", "Series C+", "Late stage", "Public", "Bootstrapped", "Unknown"]

# Map common free-text interests ("fintech", "AI") to sectors for the domain component.
INTEREST_TO_SECTORS: dict[str, list[str]] = {
    "ai": ["AI / ML", "AI Infrastructure", "Conversational AI"],
    "artificial intelligence": ["AI / ML", "AI Infrastructure", "Conversational AI"],
    "machine learning": ["AI / ML", "AI Infrastructure"],
    "genai": ["AI / ML", "Conversational AI", "AI Infrastructure"],
    "ai infrastructure": ["AI Infrastructure"],
    "mlops": ["AI Infrastructure"],
    "conversational ai": ["Conversational AI"],
    "developer tools": ["Developer Tools"],
    "devtools": ["Developer Tools"],
    "saas": ["B2B SaaS", "Enterprise Software", "HR Tech", "Marketing Tech"],
    "b2b saas": ["B2B SaaS", "Enterprise Software"],
    "enterprise software": ["Enterprise Software"],
    "fintech": ["Fintech Infrastructure"],
    "payments": ["Fintech Infrastructure"],
    "hr tech": ["HR Tech"],
    "martech": ["Marketing Tech"],
    "marketing tech": ["Marketing Tech"],
    "deep tech": ["Deep Tech"],
    "space": ["Deep Tech"],
}

CITY_ALIASES: dict[str, str] = {
    "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "delhi": "Delhi NCR", "new delhi": "Delhi NCR", "gurgaon": "Delhi NCR", "gurugram": "Delhi NCR",
    "noida": "Delhi NCR", "delhi ncr": "Delhi NCR", "ncr": "Delhi NCR",
    "bombay": "Mumbai", "mumbai": "Mumbai", "navi mumbai": "Mumbai", "thane": "Mumbai",
    "madras": "Chennai", "chennai": "Chennai",
    "hyderabad": "Hyderabad", "secunderabad": "Hyderabad",
    "pune": "Pune", "kochi": "Kochi", "cochin": "Kochi", "ahmedabad": "Ahmedabad", "jaipur": "Jaipur",
    "kolkata": "Kolkata", "calcutta": "Kolkata",
}
ANYWHERE = {"any", "anywhere", "remote", "india", "all", "no preference"}


def normalize_city(value: str | None) -> str | None:
    if not value:
        return None
    v = value.strip().lower()
    best: tuple[int, str] | None = None   # earliest Indian city mentioned wins
    for alias, canonical in CITY_ALIASES.items():
        m = re.search(rf"\b{re.escape(alias)}\b", v)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), canonical)
    return best[1] if best else value.strip().title()


@lru_cache(maxsize=1)
def _patterns() -> list[tuple[str, str, re.Pattern[str]]]:
    out = []
    for concept, (kind, synonyms) in CONCEPTS.items():
        parts = []
        for s in synonyms:
            if s.startswith("\\b") or "(?" in s or "\\+" in s:
                parts.append(s)
            else:
                parts.append(rf"(?<![\w-]){re.escape(s)}(?![\w-])")
        out.append((concept, kind, re.compile("|".join(parts), re.IGNORECASE)))
    return out


def extract_concepts(text: str | None, kind: str | None = None) -> dict[str, str]:
    """Return {concept: first matched keyword} found in text."""
    found: dict[str, str] = {}
    if not text:
        return found
    for concept, k, pat in _patterns():
        if kind and k != kind:
            continue
        m = pat.search(text)
        if m:
            found[concept] = m.group(0).strip()
    return found


def concept_kind(concept: str) -> str:
    return CONCEPTS[concept][0] if concept in CONCEPTS else "domain"
