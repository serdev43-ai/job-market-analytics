import logging
import re

import requests

from jobmarket.config import Settings

log = logging.getLogger(__name__)


def reason(message: str) -> str:
    """The useful part of an error. dbt hides it behind the command and the path to the log."""
    message = re.sub(r"\x1b\[[\d;]*m", "", message)
    failed = re.findall(r"^\s*\[?(?:ERROR|FAIL)[^:\n]*:? in (.+?)(?: \(.*\))?$", message, re.MULTILINE)
    failed = failed or re.findall(
        r"^\s*(?:Failure|Runtime Error|Database Error) in (.+?)(?: \(.*\))?$", message, re.MULTILINE
    )
    return f"dbt: {', '.join(dict.fromkeys(failed))}" if failed else message.strip()


def failure_text(job: str, run_id: str, steps: list[tuple[str, str]], url: str) -> str:
    lines = [f"❌ {job} failed. The dashboard keeps showing the previous data."]
    for step, error in steps[:3]:
        first_line = next((line.strip() for line in error.splitlines() if line.strip()), "no details")
        lines.append(f"• {step}: {first_line[:300]}")
    lines.append(f"{url.rstrip('/')}/runs/{run_id}")
    return "\n".join(lines)


def send(config: Settings, text: str) -> bool:
    if not (config.telegram_bot_token and config.telegram_chat_id):
        log.warning("Telegram is not configured, the alert stays here:\n%s", text)
        return False
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{config.telegram_bot_token}/sendMessage",
            json={"chat_id": config.telegram_chat_id, "text": text, "disable_web_page_preview": True},
            timeout=15,
        )
    except requests.RequestException as error:
        # The text of the exception contains the address, and the address contains the token.
        raise RuntimeError(f"Telegram is unavailable: {type(error).__name__}") from None
    if not response.ok:
        raise RuntimeError(f"Telegram refused the message: HTTP {response.status_code}")
    return True
