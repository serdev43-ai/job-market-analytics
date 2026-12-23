"""Skills with one spelling. "k8s", "Kubernetes" and "kubernetes" have to be one bar in the chart."""

import re

# Canonical name -> other spellings. The search ignores case, except for the names in CASE_SENSITIVE.
SKILLS: dict[str, tuple[str, ...]] = {
    "Python": (), "Java": (), "JavaScript": (), "TypeScript": (), "Go": ("Golang",), "Rust": (), "C++": (),
    "C#": (), ".NET": ("dotnet", ".NET Core", "ASP.NET"), "PHP": (), "Ruby": (), "Kotlin": (), "Swift": (),
    "Scala": (), "SQL": (), "Bash": (), "R": (),
    "React": ("React.js", "ReactJS"), "Vue": ("Vue.js", "VueJS", "Vue 3"), "Angular": (), "Svelte": (),
    "Next.js": ("NextJS",), "Node.js": ("NodeJS",), "NestJS": ("Nest.js",), "HTML": ("HTML5",), "CSS": ("CSS3",),
    "GraphQL": (), "React Native": (), "Flutter": (), "Android": (), "iOS": (),
    "Django": (), "FastAPI": (), "Flask": (), "Spring": ("Spring Boot",), "Laravel": (), "Symfony": (),
    "Ruby on Rails": ("Rails",),
    "PostgreSQL": ("Postgres",), "MySQL": (), "MongoDB": (), "Redis": (), "Elasticsearch": (), "ClickHouse": (),
    "Kafka": (), "RabbitMQ": (), "Snowflake": (), "BigQuery": (), "Databricks": (), "Spark": ("PySpark",),
    "Airflow": (), "Dagster": (), "dbt": (), "Power BI": ("PowerBI",), "Tableau": (), "Looker": (), "Excel": (),
    "Pandas": (), "PyTorch": (), "TensorFlow": (), "scikit-learn": ("sklearn",), "LLM": ("LLMs", "large language models"),
    "RAG": (), "LangChain": (), "MLOps": (), "Machine Learning": ("maschinelles Lernen",),
    "AWS": ("Amazon Web Services",), "Azure": (), "GCP": ("Google Cloud",), "Docker": (), "Kubernetes": ("k8s",),
    "Terraform": (), "Ansible": (), "Helm": (), "Linux": (), "CI/CD": (), "GitHub Actions": (), "GitLab CI": (),
    "Jenkins": (), "Prometheus": (), "Grafana": (), "Git": (),
    "Cypress": (), "Playwright": (), "Selenium": (), "Jest": (), "Postman": (),
    "SIEM": (), "OWASP": (), "ISO 27001": (), "Penetration testing": ("pentesting", "Penetrationstests"),
    "Figma": (), "Jira": (), "Scrum": (), "REST": ("RESTful", "REST API", "REST APIs"), "Microservices": ("microservice",),
}  # fmt: skip

# Ordinary words in other cases: "go", "excel at", "rest of the team", "spring 2026".
CASE_SENSITIVE = {
    "Go",
    "R",
    "Swift",
    "Rust",
    "Spring",
    "Excel",
    "REST",
    "Spark",
    "Helm",
    "Looker",
    "RAG",
    "Flask",
    "Git",
}
# One or two letters prove nothing on their own: "Go to market", "R&D". They count only inside a list of skills.
IN_LISTS = {"Go", "R"}

_BY_SPELLING = {
    spelling.lower(): name for name, others in SKILLS.items() for spelling in (name, *others)
}  # fmt: skip


def canonical(skill: str) -> str:
    skill = " ".join(skill.split())
    return _BY_SPELLING.get(skill.lower(), skill)


def _pattern(spelling: str, name: str) -> re.Pattern[str]:
    # "\b" does not work next to "+", "#" and ".".
    word = rf"(?<![\w.+#]){re.escape(spelling)}(?![\w+#])"
    if spelling in IN_LISTS:
        word = rf"(?:(?<=[,/(] )|(?<=[,/(])|(?<=\n)){re.escape(spelling)}(?=\s*[,/);.\n]|\s+(?:and|or|und|oder)\b|$)"
    if spelling == "React":
        word += "(?! Native)"
    return re.compile(word, 0 if name in CASE_SENSITIVE else re.IGNORECASE)


_PATTERNS = {
    name: [_pattern(spelling, name) for spelling in (name, *others)] for name, others in SKILLS.items()
}  # fmt: skip


def find_skills(text: str) -> list[str]:
    return [name for name, patterns in _PATTERNS.items() if any(pattern.search(text) for pattern in patterns)]


def is_mentioned(skill: str, text: str) -> bool:
    """Whether the text names the skill in any known spelling."""
    name = canonical(skill)
    spellings = (name, skill, *SKILLS.get(name, ()))
    return any(re.search(rf"(?<![\w+#]){re.escape(spelling)}(?![\w+#])", text, re.IGNORECASE) for spelling in spellings)
