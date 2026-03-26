"""Web researcher - scrapes fund websites for personalization hooks."""

import requests
from bs4 import BeautifulSoup
import re


def scrape_fund_website(url: str) -> dict:
    """Scrape a search fund website for personalization info."""
    info = {
        "raw_text": "",
        "industries": [],
        "background": "",
        "fund_name": "",
        "thesis": "",
    }

    if not url or url.strip() == "":
        return info

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
        resp = requests.get(url.strip(), headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove script/style elements
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        # Clean up whitespace
        text = re.sub(r"\s+", " ", text)
        info["raw_text"] = text[:3000]  # Cap at 3000 chars for Claude context

        # Try to extract the fund name from title
        title = soup.find("title")
        if title:
            info["fund_name"] = title.get_text(strip=True)

    except Exception as e:
        info["raw_text"] = f"Could not scrape: {e}"

    return info


def extract_name_from_email(email: str) -> tuple[str, str]:
    """Extract first and last name from email address.

    Returns (first_name, last_name). Handles formats like:
    - john@company.com -> (John, "")
    - john.doe@company.com -> (John, Doe)
    - jdoe@company.com -> (Jdoe, "") -- flags as uncertain
    """
    local = email.split("@")[0]

    # Handle first.last format
    if "." in local:
        parts = local.split(".")
        first = parts[0].capitalize()
        last = parts[-1].capitalize()
        return first, last

    # Handle firstlast or just first
    return local.capitalize(), ""


def get_fund_domain(email: str) -> str:
    """Extract fund website URL from email domain."""
    domain = email.split("@")[1]
    return f"https://{domain}"
