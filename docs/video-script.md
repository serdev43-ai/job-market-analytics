# Demo video, about 90 seconds

Before recording: `docker compose up`, open the dashboard and Dagster in two tabs, switch the dashboard to English.

| Time | Screen | Say |
|---|---|---|
| 0:00 | Top of the dashboard | "What does the IT market want, and what does it pay? The answer is in thousands of job texts that nobody has time to read." |
| 0:10 | The grey note under the title | "This demo runs on fictional postings. One setting switches to three public APIs." |
| 0:17 | Demand by direction, hover the AI and ML line | "Demand by direction, week by week. AI is growing, frontend is falling. Changes that may be random are grey." |
| 0:30 | Skills and salaries | "Skills and salaries come from free text. An LLM reads every posting, and a fact that is not in the text is thrown away." |
| 0:43 | "How much of the data is used" | "Nothing disappears silently. Duplicates, empty fields and impossible salaries are listed with a reason." |
| 0:55 | Dagster, asset `clean/postings`, tab Checks | "Dagster runs this every morning. If a check fails, the dashboard keeps yesterday's data and Telegram gets a message." |
| 1:08 | Dagster, Materialize all, open the run, step `ai_extraction` | "The second run processes zero postings. An answer that was paid for once is never paid for again." |
| 1:20 | README, accuracy table | "Accuracy is measured in CI, and the pipeline is tested on DuckDB and PostgreSQL. Everything starts with one command." |
