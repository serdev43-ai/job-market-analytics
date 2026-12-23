from typing import Annotated, Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

Direction = Literal[
    "backend", "frontend", "fullstack", "mobile", "data", "ai_ml", "devops", "qa", "security", "management", "other_it",
    "not_it",
]  # fmt: skip
Seniority = Literal["intern", "junior", "middle", "senior", "lead"]
Period = Literal["hour", "day", "month", "year"]
WorkFormat = Literal["remote", "hybrid", "office"]
English = Literal["basic", "intermediate", "upper_intermediate", "advanced", "fluent", "unspecified"]


class JobFacts(BaseModel):
    """What the model has to find in one posting. null means that the posting does not say it."""

    model_config = ConfigDict(extra="forbid")

    direction: Direction
    seniority: Seniority | None
    skills: Annotated[list[Annotated[str, Field(min_length=1, max_length=60)]], Field(max_length=40)]
    salary_min: Annotated[float, Field(gt=0)] | None
    salary_max: Annotated[float, Field(gt=0)] | None
    salary_currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] | None
    salary_period: Period | None
    work_format: WorkFormat | None
    english_level: English | None
    # The exact words that ask for English. Code checks that they are really in the text.
    english_quote: str | None


def _nullable(kind: dict[str, Any]) -> dict[str, Any]:
    return {"anyOf": [kind, {"type": "null"}]}


def _choice(kind: Any) -> dict[str, Any]:
    return {"type": "string", "enum": list(get_args(kind))}


_PROPERTIES: dict[str, Any] = {
    "direction": _choice(Direction),
    "seniority": _nullable(_choice(Seniority)),
    "skills": {"type": "array", "items": {"type": "string"}},
    "salary_min": _nullable({"type": "number"}),
    "salary_max": _nullable({"type": "number"}),
    "salary_currency": _nullable({"type": "string"}),
    "salary_period": _nullable(_choice(Period)),
    "work_format": _nullable(_choice(WorkFormat)),
    "english_level": _nullable(_choice(English)),
    "english_quote": _nullable({"type": "string"}),
}
# Structured outputs do not support length and range limits, so JobFacts checks them afterwards.
LLM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": _PROPERTIES,
    "required": list(_PROPERTIES),
    "additionalProperties": False,
}
