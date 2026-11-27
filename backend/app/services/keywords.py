"""Offline keyword matcher, used when no LLM API key is configured
(and as a safety net when the LLM call fails).

It's deliberately simple: a dictionary of skills + aliases, matched with
word-boundary regexes. Good enough to be useful, easy to read and test.
"""

import re

# canonical name -> aliases (lowercase). Extend freely.
SKILLS: dict[str, list[str]] = {
    # Languages
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "es6"],
    "TypeScript": ["typescript"],
    "Go": ["golang", "go lang"],
    "C++": ["c\\+\\+", "cpp"],
    "C#": ["c#", "\\.net", "dotnet"],
    "Rust": ["rust"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift"],
    "Ruby": ["ruby", "rails"],
    "PHP": ["php"],
    "SQL": ["sql"],
    "Bash": ["bash", "shell scripting"],
    "Groovy": ["groovy"],
    # Backend
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Spring": ["spring", "spring boot", "springboot"],
    "Node.js": ["node\\.js", "nodejs", "node"],
    "Express": ["express\\.js", "expressjs"],
    "REST APIs": ["restful", "rest api", "rest apis"],
    "GraphQL": ["graphql"],
    "gRPC": ["grpc"],
    "Microservices": ["microservices", "microservice"],
    # Frontend
    "React": ["react", "react\\.js", "reactjs"],
    "Next.js": ["next\\.js", "nextjs"],
    "Vue": ["vue", "vue\\.js"],
    "Angular": ["angular"],
    "HTML/CSS": ["html", "css", "tailwind"],
    "Redux": ["redux"],
    # Data
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "Kafka": ["kafka"],
    "RabbitMQ": ["rabbitmq"],
    "Elasticsearch": ["elasticsearch"],
    "Spark": ["spark", "pyspark"],
    "Pandas": ["pandas"],
    # Cloud / DevOps
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "GCP": ["gcp", "google cloud"],
    "Azure": ["azure"],
    "Docker": ["docker", "containers", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "CI/CD": ["ci/cd", "continuous integration", "github actions", "jenkins", "gitlab ci"],
    "Linux": ["linux", "unix"],
    "Git": ["git"],
    # Practices
    "Testing": ["unit testing", "unit tests", "pytest", "junit", "jest", "tdd", "testing"],
    "Agile": ["agile", "scrum"],
    "System Design": ["system design", "distributed systems", "scalability"],
    "OOP": ["object-oriented", "object oriented", "oop"],
    "Data Structures & Algorithms": ["data structures", "algorithms"],
    # AI / ML
    "Machine Learning": ["machine learning", "ml"],
    "LLMs": ["llm", "llms", "large language models", "openai", "langchain", "rag", "generative ai", "genai"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow"],
    "NLP": ["nlp", "natural language processing"],
}

_PATTERNS = {
    name: re.compile(r"(?<![\w])(" + "|".join(aliases) + r")(?![\w])", re.IGNORECASE)
    for name, aliases in SKILLS.items()
}


def find_skills(text: str) -> list[str]:
    """Canonical skill names that appear in `text`, in dictionary order."""
    return [name for name, pat in _PATTERNS.items() if pat.search(text or "")]


def keyword_match(job_description: str, resume: str) -> dict:
    wanted = find_skills(job_description)
    have = set(find_skills(resume))
    matched = [k for k in wanted if k in have]
    missing = [k for k in wanted if k not in have]
    score = round(100 * len(matched) / len(wanted)) if wanted else 0

    if not wanted:
        summary = "Couldn't detect specific technical skills in this job description."
    elif score >= 75:
        summary = f"Strong match: you cover {len(matched)} of {len(wanted)} detected skills."
    elif score >= 45:
        summary = (
            f"Decent match: {len(matched)} of {len(wanted)} skills. Close the gaps where you honestly can."
        )
    else:
        summary = f"Weak match: only {len(matched)} of {len(wanted)} skills found on your resume."
    return {
        "score": score,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "summary": summary,
    }
