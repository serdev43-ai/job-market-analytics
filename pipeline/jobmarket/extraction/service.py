from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import ValidationError

from jobmarket.config import Settings
from jobmarket.extraction.claude import ClaudeExtractor, UnusableAnswer
from jobmarket.extraction.evidence import verify
from jobmarket.extraction.mock import MockExtractor
from jobmarket.extraction.schema import JobFacts

MAX_ATTEMPTS = 2


class Extractor(Protocol):
    # Model and prompt version. Results of another version are never mixed in or reused.
    version: str

    def extract(self, text: str, feedback: str | None = None) -> tuple[dict[str, Any], int, int]: ...


@dataclass
class Extraction:
    facts: JobFacts | None
    input_tokens: int = 0
    output_tokens: int = 0
    # Facts that the model reported, but the text does not contain.
    removed: list[str] = field(default_factory=list)
    error: str | None = None


def make_extractor(config: Settings) -> Extractor:
    if config.llm_driver == "claude":
        if not config.anthropic_api_key:
            raise ValueError("LLM_DRIVER=claude needs ANTHROPIC_API_KEY")
        return ClaudeExtractor(config.anthropic_api_key, config.anthropic_model)
    return MockExtractor()


def posting_text(title: str, body: str) -> str:
    return f"{title}\n\n{body}"


def extract(extractor: Extractor, text: str) -> Extraction:
    """Asks the model, validates the answer and checks it against the text. One retry with the reason of rejection."""
    result = Extraction(facts=None)
    feedback = None
    for _ in range(MAX_ATTEMPTS):
        try:
            answer, input_tokens, output_tokens = extractor.extract(text, feedback)
            result.input_tokens += input_tokens
            result.output_tokens += output_tokens
            result.facts, result.removed = verify(JobFacts.model_validate(answer), text)
            return result
        except UnusableAnswer as error:
            feedback = str(error)
        except ValidationError as error:
            feedback = "; ".join(
                f"{'.'.join(map(str, problem['loc']))}: {problem['msg']}" for problem in error.errors()[:5]
            )
    result.error = feedback
    return result
