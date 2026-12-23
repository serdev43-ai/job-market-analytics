"""Free replacement of the LLM: rules that understand simple English and German postings."""

import re
from typing import Any

from jobmarket.extraction.taxonomy import find_skills

VERSION = "mock:2"

_DIRECTIONS = [
    # "Software Engineer, Marketing Technology" is still an engineer.
    ("not_it", r"^(?!.*(?:software engineer|entwickler|developer)).*(?:account manager|sales|recruit|nurse|pflege|driver|fahrer|civil|mechani|accountant|buchhalt|marketing|copywriter|attorney|verkäufer)"),
    ("management", r"product manager|project manager|projektmanager|scrum master|engineering manager|delivery manager|product owner"),
    ("security", r"security|sicherheit|penetration|\bsoc\b"),
    ("qa", r"\bqa\b|test(er|ing|\b)|quality assurance|\bsdet\b"),
    ("ai_ml", r"machine learning|\bml\b|\bai\b|\bki\b|\bllm|\bmlops\b|data scientist|computer vision"),
    ("data", r"\bdata\b|\bdaten|analytics|\bbi\b"),
    ("devops", r"devops|devsecops|\bsre\b|site reliability|platform|cloud|infrastructure|infrastruktur|kubernetes"),
    ("mobile", r"mobile|android|\bios\b|flutter|react native"),
    ("fullstack", r"full[\s-]?stack"),
    ("frontend", r"front[\s-]?end|\breact\b|\bvue\b|angular|\bui\b"),
    ("backend", r"back[\s-]?end|python|java\b|\bphp\b|golang|\bgo\b|\.net|ruby|node|c\+\+|c#|software|entwickler|developer"),
    ("other_it", r"\bit\b|system|support|administrator|engineer|\bsap\b"),
]  # fmt: skip

_SENIORITY = [
    ("intern", r"\bintern(ship)?\b|praktik|werkstudent|working student"),
    ("lead", r"\blead\b|principal|\bstaff\b|head of|architect|architekt|leiter"),
    ("junior", r"junior|\bjr\b|entry[\s-]level|berufseinstieg|graduate"),
    ("senior", r"senior|\bsr\b"),
    ("middle", r"\bmid(dle)?\b|mid-level|intermediate developer"),
]

_ENGLISH = [
    ("fluent", r"fluent (?:in )?english|english \(?fluent\)?|flie(?:ß|ss)end(?:e)? englisch\w*|english \(?c2\)?|verhandlungssicher\w* englisch\w*"),
    ("advanced", r"advanced english|english \(?c1\)?|englisch\w* \(?c1\)?|c1 english|sehr gute englisch\w*"),
    ("upper_intermediate", r"upper[\s-]intermediate english|english \(?(?:level )?b2\+?\)?|englisch\w* \(?b2\)?|b2 english"),
    ("intermediate", r"(?<!upper )(?<!upper-)intermediate english|english \(?b1\)?|englisch\w* \(?b1\)?"),
    ("basic", r"basic english|english \(?a2\)?|grundkenntnisse in englisch"),
    ("unspecified", r"(?:good|strong|excellent) (?:command of |written and spoken )?english|gute englisch\w*|english is required"),
]  # fmt: skip

_CURRENCY = {"$": "USD", "€": "EUR", "£": "GBP", "usd": "USD", "eur": "EUR", "gbp": "GBP", "pln": "PLN", "chf": "CHF"}
# Cents are allowed and ignored: "$210,800.00".
_AMOUNT = r"(\d{1,3}(?:[.,'’ ]\d{3})+|\d+)(?:[.,]\d{2}(?!\d))?\s?(k)?"
_MARK = r"([$€£]|usd|eur|gbp|pln|chf)"
_RANGE = re.compile(rf"{_MARK}?\s?{_AMOUNT}\s?{_MARK}?\s?(?:-|–|—|to|bis)\s?{_MARK}?\s?{_AMOUNT}\s?{_MARK}?", re.I)
_PERIOD = [
    ("hour", r"^.{0,12}(?:per hour|/\s?h\b|/\s?hour|an hour|pro stunde)"),
    ("day", r"^.{0,12}(?:per day|/\s?day|pro tag|a day)"),
    ("month", r"^.{0,16}(?:per month|/\s?month|/\s?mo\b|pro monat|monthly|im monat)"),
]


def _first(rules: list[tuple[str, str]], text: str) -> str | None:
    return next((name for name, pattern in rules if re.search(pattern, text, re.IGNORECASE)), None)


def _salary(text: str) -> dict[str, Any]:
    for match in _RANGE.finditer(text):
        mark1, low, low_k, mark2, mark3, high, high_k, mark4 = match.groups()
        mark = mark1 or mark2 or mark3 or mark4
        if not mark:
            continue
        thousands = 1000 if high_k else 1
        minimum = float(re.sub(r"\D", "", low)) * (1000 if low_k else thousands)
        maximum = float(re.sub(r"\D", "", high)) * thousands
        period = _first(_PERIOD, text[match.end() : match.end() + 40])
        # Without a period only a large amount is clearly a yearly one. A typo is not a salary either.
        if not 0 < minimum <= maximum or (period is None and minimum < 15_000):
            continue
        return {
            "salary_min": minimum,
            "salary_max": maximum,
            "salary_currency": _CURRENCY[mark.lower()],
            "salary_period": period or "year",
        }
    return dict.fromkeys(("salary_min", "salary_max", "salary_currency", "salary_period"))


def _seniority(title: str, text: str) -> str | None:
    if found := _first(_SENIORITY, title):
        return found
    if years := re.search(r"(\d+)\+?\s?(?:years|jahre)", text, re.IGNORECASE):
        number = int(years[1])
        return "junior" if number < 2 else "middle" if number < 5 else "senior"
    return None


class MockExtractor:
    version = VERSION

    def extract(self, text: str, feedback: str | None = None) -> tuple[dict[str, Any], int, int]:
        title = text.partition("\n")[0]
        english = next(
            ((level, found[0]) for level, pattern in _ENGLISH if (found := re.search(pattern, text, re.IGNORECASE))),
            (None, None),
        )
        answer = {
            "direction": _first(_DIRECTIONS, title) or "not_it",
            "seniority": _seniority(title, text),
            "skills": find_skills(text),
            **_salary(text),
            "work_format": _first(
                [
                    ("hybrid", r"hybrid|days (?:a|per) week in the office|tage (?:pro woche )?im büro"),
                    ("remote", r"\bremote\b|work from anywhere|homeoffice"),
                    ("office", r"on[\s-]?site|in our office|vor ort|in unserem büro"),
                ],
                text,
            ),
            "english_level": english[0],
            "english_quote": english[1],
        }
        return answer, 0, 0
