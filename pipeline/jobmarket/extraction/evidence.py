"""Removes what the model could not have read in the posting."""

import re

from jobmarket.extraction.schema import JobFacts
from jobmarket.extraction.taxonomy import canonical, is_mentioned

_NUMBER = re.compile(r"(\d{1,3}(?:[.,'’\s]\d{3})+|\d+(?:[.,]\d{1,2})?)\s?([kK]\b)?")


def numbers_in(text: str) -> set[float]:
    found = set()
    for digits, thousands in _NUMBER.findall(text):
        if re.fullmatch(r"\d{1,3}(?:[.,'’\s]\d{3})+", digits):
            value = float(re.sub(r"\D", "", digits))
        else:
            value = float(digits.replace(",", "."))
        found.add(value)
        if thousands:
            found.add(value * 1000)
    # "60-80k": the first number has no "k" of its own.
    for low in re.findall(r"(\d{2,3})\s?[-–—]\s?\d{2,3}\s?[kK]\b", text):
        found.add(float(low) * 1000)
    return found


def _plain(text: str) -> str:
    return " ".join(text.lower().split())


def verify(facts: JobFacts, text: str) -> tuple[JobFacts, list[str]]:
    """Returns the facts that the text confirms and the names of the removed ones."""
    removed: list[str] = []
    changes: dict[str, object] = {}

    skills: dict[str, None] = {}
    for skill in facts.skills:
        if is_mentioned(skill, text):
            skills[canonical(skill)] = None
        else:
            removed.append(f"skill: {skill}")
    changes["skills"] = list(skills)

    amounts = [amount for amount in (facts.salary_min, facts.salary_max) if amount is not None]
    if amounts and not (set(amounts) <= numbers_in(text) and facts.salary_currency):
        removed.append("salary")
        amounts = []
    if not amounts:
        changes |= dict.fromkeys(("salary_min", "salary_max", "salary_currency", "salary_period"))

    if facts.english_level is None:
        changes["english_quote"] = None
    elif not facts.english_quote or _plain(facts.english_quote) not in _plain(text):
        removed.append("english")
        changes |= {"english_level": None, "english_quote": None}

    return facts.model_copy(update=changes), removed
