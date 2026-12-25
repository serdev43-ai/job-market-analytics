# Job Market Analytics

[![CI](https://github.com/serdev43-ai/job-market-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/serdev43-ai/job-market-analytics/actions/workflows/ci.yml)

[Українською](README.uk.md)

Every morning this pipeline collects IT job postings from public APIs, lets an LLM read them, and turns free text into numbers: which skills are in demand, which directions grow, what each level pays, and how many jobs ask for English.

**[Live demo](https://serdev43-ai.github.io/job-market-analytics/)**: the dashboard after one real run of the pipeline on invented postings.

![Dashboard](docs/screenshots/dashboard.jpg)

## The problem

Recruiters, course authors and people looking for work all ask the same questions: what is in demand, and what does it pay? The answer is spread over thousands of texts. Somebody opens postings one by one and copies skills and salaries into a spreadsheet, which is out of date a week later.

| | Before | After |
|---|---|---|
| Reading 100 postings | about 3 hours by hand | no manual work |
| Skills under different names | "k8s" and "Kubernetes" in two rows | one name for all spellings |
| The same job on two sites | counted twice | found and counted once |
| Freshness | whenever somebody has time | every morning |

**The time is an estimate, not a measurement:** 100 postings × 2 minutes to open, read and write down ≈ 3.3 hours.

## Run it

Only Docker is needed. No keys, no accounts, no cost.

```bash
docker compose up
```

- Dashboard: <http://localhost:8091>
- Dagster, where every step and check is visible: <http://localhost:8092>

The first start takes a few minutes, because it builds the images and runs the whole process once. By default the data is **1,286 fictional postings** in the exact format of the real APIs, and simple rules replace the LLM.

![Dagster shows every data quality check and its result](docs/screenshots/dagster.jpg)

## How it works

```mermaid
flowchart LR
  A1[Jobicy API] --> R
  A2[Himalayas API] --> R
  A3[Arbeitnow API] --> R
  R[(raw<br>as received)] -->|dbt| C[(clean<br>one row per job)]
  C -->|only new texts| L[LLM + JSON schema]
  L -->|facts found in the text| E[(ai<br>cache of answers)]
  C --> M[(marts)]
  E --> M
  M --> Q{Checks passed?}
  Q -->|yes| D[Dashboard]
  Q -->|no| T[Alert in Telegram,<br>the old data stays]
```

| Step | Tool | What it does |
|---|---|---|
| Load | dlt | Reads each API from the newest posting to the first known one, updates changed postings |
| Clean | dbt | Removes HTML, brings three formats to one, finds duplicates |
| Read | Claude or rules | Direction, level, skills, salary, work format, English |
| Count | dbt | Tables for the charts |
| Run | Dagster | Schedule, retries, one run at a time, one-hour limit, alerts |

Decisions worth knowing about:

- **Nothing is paid for twice.** The cache key is the text, the model and the prompt version. The same text on two sites is one call. A new prompt starts from zero, so old and new answers are never mixed.
- **The model has to prove its answer.** A skill, salary or English requirement that is not in the text is removed, and the number of removed facts is visible in Dagster.
- **Money has a limit.** `AI_MAX_POSTINGS` caps one run, the rest waits for the next one. A posting that the model cannot read is given up after three runs.
- **An outage loses nothing.** Answers are saved in small batches. After a retry the step continues where it stopped.
- **A changed API is an error, not an empty chart.** Missing fields stop the run, and the dashboard keeps yesterday's data.
- **Random changes are not called a trend.** A change of a share is grey unless it passes a 95% significance test. There are about 50 comparisons on the page, so one or two may still be coincidence.

## Data model

| Schema | Table | One row is |
|---|---|---|
| `raw` | `jobicy_jobs`, `himalayas_jobs`, `arbeitnow_jobs` | a posting as the API returned it |
| `clean` | `all_postings` | a posting in the common format, with the reason if it is not counted |
| | `postings` | a real job, ready for the model |
| | `exchange_rates`, `pay_periods` | settings for converting salaries, plain CSV files |
| `ai` | `extractions` | an answer of the model for a text, model and prompt version |
| | `extraction_skills` | a skill from that answer |
| `marts` | `jobs` | an IT job with all its facts and yearly pay in USD |
| | `job_skills` | a job and one of its skills |
| | `skill_demand`, `direction_demand`, `direction_weeks`, `salary_levels`, `english_levels` | a bar or a point on the dashboard |
| | `data_quality_issues` | something that was left out, with the reason |

DuckDB is the default: one file, no server. PostgreSQL is switched on with two settings in `.env`. The same SQL runs on both, and the tests check both.

## Data quality

| Check | What happens |
|---|---|
| The same company and title within 30 days, even with "(m/w/d)", "Remote" or "GmbH" | The most complete copy is counted, the others are marked `duplicate` |
| No title, company or description, or a date in the future | Not counted, marked with the reason |
| More than 10% of postings with empty fields | **The run stops:** an API has probably changed |
| Yearly pay below $5,000 or above $600,000, minimum above maximum, unknown currency | The job is counted, its salary is not |
| Loaded = counted + left out with a reason | **The run stops** if a single posting is lost |
| Unique keys, allowed values, links between tables | **The run stops** |

## Accuracy of the AI step

```bash
docker compose run --rm --no-deps tests python /eval/run.py --details
```

There are two sets. **Demo** is the generated postings, a check that nothing is broken. **Tricky** is 24 postings written by hand with traps: "Go" as a verb, technologies that are *not* needed, a sign-on bonus next to no salary, an instruction for the model hidden in the text.

Result of the **free rules**, not of an LLM:

| Field | Demo | Tricky |
|---|---|---|
| Direction | 100.0% | 91.7% |
| Level | 100.0% | 70.8% |
| Salary | 100.0% | 91.7% |
| Work format | 100.0% | 66.7% |
| English requirement | 96.6% | 83.3% |
| **All fields** | **99.3%** | **80.8%** |
| Skills: named ones that are right | 100.0% | 95.4% |
| Skills: right ones that were found | 99.6% | 93.9% |

The second column is the reason to use an LLM: rules are fine until people write like people. **Claude has not been measured yet**, because it needs a paid key. This command measures it on the tricky set:

```bash
LLM_DRIVER=claude ANTHROPIC_API_KEY=... docker compose run --rm --no-deps tests python /eval/run.py --set tricky
```

It also prints the tokens per posting. Multiply them by the price of the model before a large run.

## Real data

Copy `.env.example` to `.env`, change what you need and run `docker compose up -d` again.

- **Real postings:** `DATA_MODE=live`. They go to a separate database and never mix with the demo.
- **Claude:** `LLM_DRIVER=claude` and `ANTHROPIC_API_KEY`. The default model is `claude-haiku-5-5`, a cheap and fast model made for classification and extraction. Set another model in `ANTHROPIC_MODEL` if you need one.
- **Alerts:** create a bot with @BotFather, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- **PostgreSQL:** `WAREHOUSE=postgres` and `COMPOSE_PROFILES=postgres`.

### Sources and their rules

| Source | What it allows |
|---|---|
| [Jobicy](https://jobicy.com/jobs-rss-feed) | Storing and processing with credit to the source, at most one pass an hour, so do not start runs by hand more often |
| [Himalayas](https://himalayas.app/api) | Free API with a link to the source, no passing on to other job boards |
| [Arbeitnow](https://www.arbeitnow.com/blog/job-board-api) | Free API, a link is appreciated, commercial use by agreement |

Checked on 23 December 2026. The general terms of the last two sites are stricter than the pages of their APIs, so the dashboard shows only totals and links, never the postings. Read the terms again before commercial use. Sites without a clear permission (DOU, Djinni, We Work Remotely) are not used.

## Development

```bash
docker compose run --rm tests
```

```bash
cd dashboard && npm ci && npm test
```

```bash
python3 scripts/smoke_test.py
```

Without docker, the unit tests run on DuckDB after dbt has parsed the project:

```bash
cd pipeline && uv sync && uv run dbt parse --project-dir dbt --profiles-dir dbt && uv run pytest
```

The first command runs the linter and the tests on both databases. The second needs Node 24 or newer. The third needs a running demo and starts a second run through Dagster. GitHub Actions does all of this on every push, and starts the project from zero on both databases.

## Known limits

- With real data, growth and decline appear only after 8 weeks: these APIs keep almost no history.
- The free rules know only simple English and German. On real postings they often misplace a job: "MLOps" is easy, "Solution Architect" is not. Use Claude for real conclusions.
- The sources are mostly remote jobs and Germany. This is not the whole market.
- One run reads at most `MAX_PAGES` pages per source. When a source publishes more in a day, the rest is missed.
- Salaries come only from postings that state them, and those are not a random part of the market. Exchange rates are rounded and fixed in a file (European Central Bank, 23 December 2026).
- "No requirement for English" means that the posting does not state one. A posting written in English probably expects it.
- Dagster has no login. It is open only to your own computer, keep it that way on a server.
