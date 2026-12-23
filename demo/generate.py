"""Makes the demo postings: fictional, but in exactly the format of the three real APIs.

Run it again after a change: python demo/generate.py. The result is always the same.
expected.json holds the right answers, because the generator knows what it has written.
"""

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
WEEKS = 12
LAST_DAY = datetime(2026, 12, 20, 18, tzinfo=UTC)
rng = random.Random(20261220)

FIRST = ["Amber", "Birch", "Cobalt", "Delta", "Ember", "Fjord", "Granite", "Harbor", "Indigo", "Juniper", "Kestrel", "Lumen", "Maple", "Nimbus", "Orchid", "Pebble", "Quartz", "Raven", "Saffron", "Tundra", "Umber", "Velvet", "Willow", "Zephyr"]  # fmt: skip
SECOND = ["Analytics", "Health", "Logistics", "Pay", "Robotics", "Studio", "Systems", "Travel", "Energy", "Learning", "Commerce", "Security", "Foods", "Mobility"]  # fmt: skip
CITIES = ["Berlin", "Hamburg", "Munich", "Cologne", "Leipzig", "Stuttgart", "Frankfurt am Main"]
COUNTRIES = [["United States"], ["Germany", "Poland"], ["United Kingdom"], ["Ukraine", "Poland", "Romania"], [], ["Canada", "United States"]]  # fmt: skip

# direction: (weight in the first week, weight in the last week, titles, skills from the most to the least common)
DIRECTIONS = {
    "backend": (20, 19, ["Backend Developer", "Python Developer", "Java Developer", "PHP Developer", "Software Engineer, Payments", "Go Engineer"],
                ["PostgreSQL", "Docker", "Python", "AWS", "Kubernetes", "Java", "REST APIs", "Redis", "Kafka", "PHP", "Laravel", "Golang", "CI/CD", "Microservices", "FastAPI", "Spring Boot", "Git"]),
    "frontend": (22, 7, ["Frontend Developer", "React Developer", "Front-End Engineer", "Vue.js Developer"],
                 ["TypeScript", "React", "JavaScript", "CSS", "HTML", "Vue.js", "Next.js", "GraphQL", "Jest", "Figma", "Playwright", "Git"]),
    "fullstack": (14, 14, ["Full Stack Developer", "Full-Stack Engineer"],
                  ["TypeScript", "React", "Node.js", "PostgreSQL", "Docker", "AWS", "Python", "GraphQL", "Laravel", "Vue.js", "CI/CD"]),
    "mobile": (7, 5, ["Android Developer", "iOS Developer", "Mobile Engineer"],
               ["Kotlin", "Swift", "React Native", "Flutter", "REST APIs", "Git", "CI/CD"]),
    "data": (12, 15, ["Data Engineer", "Data Analyst", "Analytics Engineer", "BI Developer"],
             ["SQL", "Python", "dbt", "Airflow", "Snowflake", "Power BI", "Spark", "BigQuery", "Tableau", "Kafka", "Databricks", "Docker"]),
    "ai_ml": (3, 28, ["Machine Learning Engineer", "AI Engineer", "Data Scientist", "LLM Engineer"],
              ["Python", "LLMs", "PyTorch", "RAG", "SQL", "Docker", "AWS", "LangChain", "scikit-learn", "Kubernetes", "MLOps"]),
    "devops": (10, 10, ["DevOps Engineer", "Site Reliability Engineer", "Cloud Engineer", "Platform Engineer"],
               ["Kubernetes", "Terraform", "AWS", "Docker", "Linux", "CI/CD", "Prometheus", "Grafana", "Ansible", "Python", "Azure", "Helm"]),
    "qa": (6, 4, ["QA Engineer", "Test Automation Engineer"],
           ["Playwright", "Cypress", "Selenium", "Python", "Postman", "CI/CD", "SQL", "Jira"]),
    "security": (4, 5, ["Security Engineer", "Penetration Tester"],
                 ["SIEM", "OWASP", "Linux", "Python", "AWS", "ISO 27001"]),
    "management": (4, 4, ["Product Manager, Platform", "IT Project Manager", "Engineering Manager"],
                   ["Scrum", "Jira", "SQL"]),
}  # fmt: skip

CANONICAL = {"REST APIs": "REST", "Golang": "Go", "Spring Boot": "Spring", "Vue.js": "Vue", "LLMs": "LLM"}
# A technology in the title is a required skill too.
IN_TITLE = {
    "Python": "Python",
    "Java": "Java",
    "PHP": "PHP",
    "Go": "Go",
    "React": "React",
    "Vue.js": "Vue",
    "Android": "Android",
    "iOS": "iOS",
    "Machine Learning": "Machine Learning",
    "LLM": "LLM",
}
LEVELS = {"intern": 3, "junior": 11, "middle": 34, "senior": 40, "lead": 12}
TITLE_LEVEL = {"intern": ["{} Intern"], "junior": ["Junior {}"], "middle": ["{}", "{}", "Mid-level {}"], "senior": ["Senior {}", "Sr. {}"], "lead": ["Lead {}", "Staff {}", "Principal {}"]}  # fmt: skip
YEARS = {"junior": "1+ years", "middle": "3+ years", "senior": "5+ years", "lead": "8+ years"}
PAY = {"intern": 28, "junior": 52, "middle": 82, "senior": 122, "lead": 152}
PAY_FACTOR = {"ai_ml": 1.18, "devops": 1.08, "security": 1.08, "data": 1.03, "qa": 0.82, "frontend": 0.95}

ENGLISH = {
    "en": [
        ("upper_intermediate", ["English level B2 or higher", "Upper-intermediate English", "English (B2)"], 5),
        ("advanced", ["Advanced English", "English C1", "You speak and write English at C1 level"], 3),
        ("fluent", ["Fluent English", "fluent in English"], 6),
        ("intermediate", ["Intermediate English"], 2),
        ("unspecified", ["Strong written and spoken English", "Good English"], 3),
    ],
    "de": [
        ("upper_intermediate", ["Englisch B2", "Englischkenntnisse (B2)"], 4),
        ("fluent", ["fließende Englischkenntnisse", "Verhandlungssichere Englischkenntnisse"], 3),
        ("unspecified", ["Gute Englischkenntnisse", "Englisch in Wort und Schrift"], 4),
        ("basic", ["Grundkenntnisse in Englisch"], 1),
    ],
}

NOT_IT = [
    ("Civil Engineer, Bridges", "Construction"), ("Sales Development Representative", "Sales"), ("Mechanical Engineer", "Engineering"),
    ("Account Manager, Software", "Sales"), ("Pflegefachkraft", "Healthcare"), ("Marketing Copywriter", "Marketing"),
    ("Buchhalter", "Finance"), ("Technical Recruiter", "HR"), ("Delivery Driver", "Logistics"),
]  # fmt: skip


def pick(weighted):
    return rng.choices(list(weighted), list(weighted.values()))[0]


def company():
    return f"{rng.choice(FIRST)} {rng.choice(SECOND)}"


def choose_skills(direction):
    pool = DIRECTIONS[direction][3]
    count = rng.randint(4, 8) if len(pool) > 6 else rng.randint(2, len(pool))
    chosen, left = [], list(pool)
    while len(chosen) < count and left:
        # Earlier in the list means more common.
        skill = rng.choices(left, [1 / (3 + pool.index(item)) for item in left])[0]
        left.remove(skill)
        chosen.append(skill)
    return chosen


def salary(direction, level):
    middle = PAY[level] * PAY_FACTOR.get(direction, 1) * rng.uniform(0.82, 1.2)
    return round(middle * 0.88) * 1000, round(middle * 1.12) * 1000


def english_phrase(language, required):
    if not required:
        return None, None
    level, phrases, _ = rng.choices(ENGLISH[language], [weight for *_, weight in ENGLISH[language]])[0]
    return level, rng.choice(phrases)


def describe(language, name, direction, level, skills, work_format, english, pay_text, title):
    must, nice = (skills[:-2], skills[-2:]) if len(skills) > 3 else (skills, [])
    if language == "de":
        about = rng.choice(
            [
                f"{name} entwickelt digitale Produkte, die täglich von tausenden Menschen genutzt werden.",
                f"Bei {name} arbeiten kleine Teams mit viel Verantwortung an langfristigen Projekten.",
            ]
        )
        place = {
            "remote": "Du arbeitest vollständig im Homeoffice.",
            "hybrid": "Wir arbeiten hybrid, zwei Tage pro Woche im Büro.",
            "office": "Du arbeitest vor Ort mit dem Team.",
        }[work_format]
        points = [f"Sehr gute Kenntnisse in {', '.join(must)}"]
        if level in YEARS:
            points.append(f"Mindestens {YEARS[level].split('+')[0]} Jahre Berufserfahrung")
        if nice:
            points.append(f"Von Vorteil: {', '.join(nice)}")
        points.append(rng.choice(["Deutsch auf C1-Niveau", "Freude an der Arbeit im Team"]))
        heads = ("Über uns", "Das bringst du mit", "Das bieten wir")
        offer = ["30 Tage Urlaub", place]
    else:
        about = rng.choice(
            [
                f"{name} builds products that thousands of people rely on every day.",
                f"At {name}, small teams own their work from the first idea to production.",
                f"{name} is growing, and we are looking for a colleague who enjoys solving practical problems.",
            ]
        )
        place = {
            "remote": rng.choice(["This is a fully remote position.", "Work from anywhere in our time zones."]),
            "hybrid": rng.choice(["We work in a hybrid setup.", "You spend 2 days a week in the office and the rest at home."]),
            "office": rng.choice(["The role is on-site.", "You will work in our office with the team."]),
        }[work_format]  # fmt: skip
        points = [
            rng.choice(["Hands-on experience with {}", "Solid knowledge of {}", "You have worked with {}"]).format(
                ", ".join(must)
            )
        ]
        if level in YEARS:
            points.append(f"{YEARS[level]} of professional experience")
        if nice:
            points.append(f"Nice to have: {', '.join(nice)}")
        points.append(rng.choice(["Clear communication", "Attention to detail", "Willingness to learn"]))
        heads = ("About us", "What you bring", "What we offer")
        offer = ["Paid vacation and a learning budget", place]
    if english:
        points.insert(rng.randint(1, len(points)), english)
    if pay_text:
        offer.insert(0, pay_text)
    items = lambda values: "<ul>" + "".join(f"<li>{value}</li>" for value in values) + "</ul>"  # noqa: E731
    return f"<h3>{heads[0]}</h3><p>{about}</p><h3>{heads[1]}</h3>{items(points)}<h3>{heads[2]}</h3>{items(offer)}"


def posting(source, day, week):
    weights = {name: first + (last - first) * week / (WEEKS - 1) for name, (first, last, *_) in DIRECTIONS.items()}
    direction = pick(weights)
    level = pick(LEVELS)
    language = "de" if source == "arbeitnow" and rng.random() < 0.6 else "en"
    name = company()
    title = rng.choice(TITLE_LEVEL[level]).format(rng.choice(DIRECTIONS[direction][2]))
    if direction == "management":
        level, title = "lead", rng.choice(["Lead {}", "Head of Product, {}"]).format(rng.choice(DIRECTIONS[direction][2])) if level == "lead" else title  # fmt: skip
        if not title.startswith(("Lead", "Head")):
            level = next((key for key, forms in TITLE_LEVEL.items() if any(title.startswith(form.split("{")[0]) and form != "{}" for form in forms if form.split("{")[0])), "middle")  # fmt: skip
            level = "intern" if title.endswith("Intern") else level
    work_format = pick(
        {"remote": 55, "hybrid": 30, "office": 15} if source == "arbeitnow" else {"remote": 88, "hybrid": 12}
    )
    skills = choose_skills(direction)
    english_level, english = english_phrase(language, rng.random() < (0.5 if source == "arbeitnow" else 0.38))

    currency = "EUR" if source == "arbeitnow" else rng.choice(["USD", "USD", "USD", "EUR", "GBP"])
    low, high = salary(direction, level)
    where = pick({"field": 45, "text": 15, "none": 40} if source != "arbeitnow" else {"text": 45, "none": 55})
    pay_text = None
    if where == "text":
        sign = {"USD": "$", "EUR": "€", "GBP": "£"}[currency]
        if language == "de":
            pay_text = f"Gehalt: {low:,} – {high:,} € brutto pro Jahr".replace(",", ".")
        else:
            pay_text = rng.choice([f"Salary: {sign}{low:,} - {sign}{high:,} per year", f"{sign}{low // 1000}k–{sign}{high // 1000}k a year"])  # fmt: skip
    body = describe(language, name, direction, level, skills, work_format, english, pay_text, title)
    facts = {
        "direction": direction,
        "seniority": level,
        "skills": sorted(
            {CANONICAL.get(skill, skill) for skill in skills}
            | {name for word, name in IN_TITLE.items() if f" {word} " in f" {title} "}
        ),
        "salary_min": low if where == "text" else None,
        "salary_max": high if where == "text" else None,
        "salary_currency": currency if where == "text" else None,
        "salary_period": "year" if where == "text" else None,
        "work_format": work_format,
        "english_level": english_level,
    }
    return {
        "title": title + (" (m/w/d)" if language == "de" else ""), "company": name, "body": body, "day": day, "facts": facts,
        "currency": currency, "pay": (low, high) if where == "field" else (None, None), "level": level, "period": "year",
        "category": direction, "countries": rng.choice(COUNTRIES), "city": rng.choice(CITIES), "remote": work_format == "remote",
    }  # fmt: skip


def slug(text):
    return "-".join("".join(letter if letter.isalnum() else " " for letter in text.lower()).split())


def as_himalayas(job, number):
    level = {
        "intern": "Entry-level",
        "junior": "Entry-level",
        "middle": "Mid-level",
        "senior": "Senior",
        "lead": "Senior",
    }
    return {
        "title": job["title"], "excerpt": "", "companyName": job["company"], "companySlug": slug(job["company"] or ""),
        "companyLogo": "", "employmentType": "Full Time", "minSalary": job["pay"][0], "maxSalary": job["pay"][1],
        "salaryPeriod": "annual", "seniority": [level[job["level"]]] if job["level"] else [], "currency": job["currency"],
        "locationRestrictions": job["countries"], "timezoneRestrictions": [], "categories": [job["category"]],
        "parentCategories": ["Developer"] if job["facts"]["direction"] != "not_it" else ["Other"], "description": job["body"],
        "pubDate": int(job["day"].timestamp()), "expiryDate": int((job["day"] + timedelta(days=60)).timestamp()),
        "applicationLink": f"https://jobs.example/himalayas/{number}", "guid": f"https://jobs.example/himalayas/{number}",
    }  # fmt: skip


def as_jobicy(job, number):
    level = {"intern": "Entry-Level", "junior": "Junior", "middle": "Midweight", "senior": "Senior", "lead": "Senior"}
    return {
        "id": 900000 + number, "url": f"https://jobs.example/jobicy/{number}", "jobSlug": slug(job["title"] or ""),
        "jobTitle": job["title"], "companyName": job["company"], "jobIndustry": ["Software Engineering" if job["facts"]["direction"] != "not_it" else job["category"]],
        "jobType": ["Full-Time"], "jobGeo": ",  ".join(job["countries"]) or "Anywhere", "jobLevel": level.get(job["level"], "Any"),
        "jobExcerpt": "", "jobDescription": job["body"], "pubDate": job["day"].isoformat(),
        "salaryMin": job["pay"][0], "salaryMax": job["pay"][1], "salaryCurrency": job["currency"], "salaryPeriod": "yearly",
    }  # fmt: skip


def as_arbeitnow(job, number):
    return {
        "slug": f"{slug(job['title'] or 'job')}-{number}", "company_name": job["company"], "title": job["title"],
        "description": job["body"], "remote": job["remote"], "url": f"https://jobs.example/arbeitnow/{number}",
        "tags": [job["category"]], "job_types": ["Vollzeit"], "location": job["city"], "created_at": int(job["day"].timestamp()),
    }  # fmt: skip


def main():
    jobs = {"jobicy": [], "himalayas": [], "arbeitnow": []}
    start = LAST_DAY - timedelta(weeks=WEEKS) + timedelta(days=1)
    for week in range(WEEKS):
        for source, amount in (("jobicy", 28), ("himalayas", 40), ("arbeitnow", 34)):
            for _ in range(amount + rng.randint(-2, 2)):
                day = (start + timedelta(weeks=week, days=rng.randint(0, 6))).replace(
                    hour=rng.randint(6, 17), minute=rng.randint(0, 59)
                )
                jobs[source].append(posting(source, day, week))

    # The same job on two sites, a few days later and with a slightly different title.
    for job in rng.sample(jobs["himalayas"][:200], 28):
        copy = job | {
            "title": f"{job['title']} (Remote)",
            "company": f"{job['company']} Inc.",
            "day": job["day"] + timedelta(days=rng.randint(1, 5)),
            "pay": (None, None),
        }
        jobs["jobicy"].append(copy)
    for title, category in NOT_IT * 3:
        source = rng.choice(list(jobs))
        job = posting(source, LAST_DAY - timedelta(days=rng.randint(1, 80)), 0)
        body = f"<p>{job['company']} is looking for a new colleague: {title}.</p><p>You enjoy working with people and take responsibility. We offer a permanent contract and a friendly team.</p>"
        facts = dict.fromkeys(job["facts"]) | {"direction": "not_it", "skills": []}
        jobs[source].append(
            job
            | {"title": title, "category": category, "body": body, "facts": facts, "level": None, "pay": (None, None)}
        )

    # Mistakes that real feeds contain.
    himalayas, jobicy = jobs["himalayas"], jobs["jobicy"]
    for job, pay in zip(
        himalayas[5:12],
        [
            (4200, 4800),
            (3100, 3600),
            (8_200_000, 9_100_000),
            (120_000, 80_000),
            (1, 2),
            (95, 130),
            (7_000_000, 7_500_000),
        ],
        strict=True,
    ):
        job["pay"] = pay
    for job in jobicy[20:24]:
        job["company"] = ""
    for job in jobs["arbeitnow"][30:34]:
        job["body"] = "<p></p>"

    expected = {}
    makers = {"jobicy": as_jobicy, "himalayas": as_himalayas, "arbeitnow": as_arbeitnow}
    keys = {"jobicy": "id", "himalayas": "guid", "arbeitnow": "slug"}
    for source, rows in jobs.items():
        rows.sort(key=lambda job: job["day"], reverse=True)
        records = [makers[source](job, number) for number, job in enumerate(rows, start=1)]
        for job, record in zip(rows, records, strict=True):
            expected[f"{source}:{record[keys[source]]}"] = job["facts"]
        lines = ",\n".join(json.dumps(record, ensure_ascii=False) for record in records)
        (HERE / f"{source}.json").write_text(f"[\n{lines}\n]\n")
    lines = ",\n".join(f"{json.dumps(key)}: {json.dumps(facts, ensure_ascii=False)}" for key, facts in expected.items())
    (HERE / "expected.json").write_text(f"{{\n{lines}\n}}\n")
    print({source: len(rows) for source, rows in jobs.items()})


if __name__ == "__main__":
    main()
