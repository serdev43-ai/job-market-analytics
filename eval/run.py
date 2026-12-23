"""Accuracy of the AI step, field by field.

demo   the generated postings from demo/. Simple texts, a check that nothing is broken.
tricky the hand-written postings from eval/postings.py. They show how good the extractor is.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), "/app"]

from postings import POSTINGS

from jobmarket.config import settings
from jobmarket.extraction.schema import JobFacts
from jobmarket.extraction.service import extract, make_extractor, posting_text
from jobmarket.sources import api

FIELDS = ["direction", "seniority", "salary", "work_format", "english_level"]
SALARY = ("salary_min", "salary_max", "salary_currency", "salary_period")


def demo_set(folder: Path) -> list[tuple[str, dict]]:
    import re

    expected = json.loads((folder / "expected.json").read_text())
    rows = {
        "jobicy": (api.jobicy_row, "id"),
        "himalayas": (api.himalayas_row, "guid"),
        "arbeitnow": (api.arbeitnow_row, "slug"),
    }
    result = []
    for source, (to_row, key) in rows.items():
        for record in json.loads((folder / f"{source}.json").read_text()):
            row = to_row(record)
            # The same as the plain_text macro in dbt: every tag ends a line or becomes a space.
            body = re.sub(r"</?(p|li|ul|h3)>", "\n", row["description"])
            if len(body) > 100:
                result.append((posting_text(row["title"], body), expected[f"{source}:{row[key]}"]))
    return result


def value(facts: dict, field: str) -> object:
    return tuple(facts[name] for name in SALARY) if field == "salary" else facts[field]


def measure(name: str, examples: list[tuple[str, dict]], details: bool) -> dict:
    extractor = make_extractor(settings())
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda example: extract(extractor, example[0]), examples))

    correct = dict.fromkeys(FIELDS, 0)
    found = missed = extra = tokens_in = tokens_out = failed = 0
    for (text, expected), result in zip(examples, results, strict=True):
        tokens_in += result.input_tokens
        tokens_out += result.output_tokens
        failed += result.facts is None
        # A failed extraction is wrong in every field.
        actual = result.facts.model_dump() if result.facts else dict.fromkeys(JobFacts.model_fields) | {"skills": []}
        wrong = []
        for field in FIELDS:
            same = result.facts is not None and value(actual, field) == value(expected, field)
            correct[field] += same
            if not same:
                wrong.append(f"{field}: {value(actual, field)} instead of {value(expected, field)}")
        got, right = set(actual["skills"]), set(expected["skills"])
        found, missed, extra = found + len(got & right), missed + len(right - got), extra + len(got - right)
        if got != right:
            wrong.append(f"skills: missed {sorted(right - got)}, extra {sorted(got - right)}")
        if details and wrong:
            print(f"- {text.partition(chr(10))[0]}\n    " + "\n    ".join(wrong))

    count = len(examples)
    summary = {
        "set": name,
        "extractor": extractor.version,
        "postings": count,
        "failed": failed,
        "accuracy": {field: round(100 * number / count, 1) for field, number in correct.items()},
        "skills_precision": round(100 * found / max(1, found + extra), 1),
        "skills_recall": round(100 * found / max(1, found + missed), 1),
        "tokens_per_posting": {"input": round(tokens_in / count), "output": round(tokens_out / count)},
    }
    summary["all_fields"] = round(sum(summary["accuracy"].values()) / len(FIELDS), 1)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--set", choices=["demo", "tricky", "both"], default="both")
    parser.add_argument("--limit", type=int, help="only the first postings, to save money with a paid model")
    parser.add_argument("--details", action="store_true", help="print every mistake")
    parser.add_argument("--save", type=Path, help="write the result as JSON")
    parser.add_argument("--min-demo", type=float, default=0, help="fail when the demo accuracy is lower")
    parser.add_argument("--min-tricky", type=float, default=0, help="fail when the tricky accuracy is lower")
    options = parser.parse_args()

    results = {}
    if options.set != "tricky":
        results["demo"] = measure("demo", demo_set(settings().demo_dir)[: options.limit], options.details)
    if options.set != "demo":
        tricky = [(posting_text(title, text), expected) for title, text, expected in POSTINGS]
        results["tricky"] = measure("tricky", tricky[: options.limit], options.details)

    print(f"\n{'Field':<18}" + "".join(f"{name:>10}" for name in results))
    for field in FIELDS:
        print(f"{field:<18}" + "".join(f"{result['accuracy'][field]:>9}%" for result in results.values()))
    for line in ("all_fields", "skills_precision", "skills_recall"):
        print(f"{line:<18}" + "".join(f"{result[line]:>9}%" for result in results.values()))
    for name, result in results.items():
        print(f"{name}: {result['postings']} postings, {result['failed']} failed, tokens {result['tokens_per_posting']}")

    if options.save:
        options.save.parent.mkdir(exist_ok=True)
        options.save.write_text(json.dumps(results, indent=2) + "\n")
    limits = {"demo": options.min_demo, "tricky": options.min_tricky}
    low = [name for name, result in results.items() if result["all_fields"] < limits[name]]
    if low:
        print(f"Accuracy is below the limit: {', '.join(low)}")
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
