#!/usr/bin/env python3
"""Round 2: Scrape more search fund websites."""

import csv
import re
import time
import random
import requests
from bs4 import BeautifulSoup

# New fund websites from Hunter Search Capital, Axial, LinkedIn, and other sources
NEW_FUNDS = [
    # From Hunter Search Capital - active search funds
    ("Evan Adamo", "carminepartners.com"),
    ("Karl Laughton", "softwarelegacypartners.com"),
    ("Chris Tyler", "searchpartycapital.com"),
    ("Kevin Rodrigo", "starfieldfront.com"),
    ("Phoebe Park", "sabipartners.com"),
    ("Kendall Meyertons", "blancogp.com"),
    ("Osher Shalev", "kerem.capital"),
    ("Teddy Henderson", "winding-lane.com"),
    # From Axial
    ("", "industriasearchcapital.com"),
    ("", "bluetideinc.com"),
    ("", "newalpine.com"),
    ("", "alpex-cap.com"),
    ("", "toosharpecapital.com"),
    ("", "prospectorequity.com"),
    ("", "continuumlegacypartners.com"),
    ("", "ovhsearch.com"),
    ("", "cherrytreecap.com"),
    ("", "aquimontcapital.com"),
    # From LinkedIn
    ("Anna Kathpal", ""),  # SMB M&A searcher
    ("Briano Castelli", "albatrosspartners.com"),
    ("", "cedrusfund.com"),
    ("", "emanateinc.com"),
    # More from various sources
    ("", "novastone-ca.com"),
    ("", "broadtreepartners.com"),
    ("", "nextgengp.com"),
    ("", "nakanicap.com"),
    ("", "phoenixstrategy.com"),
    ("", "wattletreecapitalpartners.com"),
    # Pacific Lake Path searchers
    ("", "thomasstreetpartners.com"),
]

def load_already_sent():
    sent = set()
    try:
        with open("sent_log.csv", "r") as f:
            for row in csv.DictReader(f):
                email = row.get("email", "").strip().lower()
                if "<" in email:
                    email = email.split("<")[1].rstrip(">")
                sent.add(email)
                domain = email.split("@")[1] if "@" in email else ""
                sent.add(domain)
    except FileNotFoundError:
        pass
    # Also load current contacts.csv
    try:
        with open("contacts.csv", "r") as f:
            for row in csv.DictReader(f):
                sent.add(row["email"].lower())
    except FileNotFoundError:
        pass
    return sent

def extract_emails(text):
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(pattern, text)
    skip = ["info@", "contact@", "hello@", "support@", "admin@", "noreply@", "privacy@", "legal@", "recruiting@"]
    return [e for e in emails if not any(e.lower().startswith(s) for s in skip)]

def scrape_site(domain):
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    all_emails = set()

    for prefix in ["https://", "https://www."]:
        for path in ["", "/team", "/about", "/contact", "/about-us", "/our-team"]:
            url = f"{prefix}{domain}{path}"
            try:
                resp = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
                if resp.status_code == 200:
                    page_emails = extract_emails(resp.text)
                    for e in page_emails:
                        if domain.replace("www.", "") in e.lower():
                            all_emails.add(e.lower())
            except:
                continue
    return list(all_emails)

def main():
    already = load_already_sent()
    print(f"Already have {len(already)} emails/domains")

    results = []

    for known_name, domain in NEW_FUNDS:
        if not domain:
            continue
        domain = domain.replace("https://", "").replace("http://", "").replace("www.", "")

        if domain in already:
            print(f"  SKIP {domain} (already contacted)")
            continue

        print(f"Scraping {domain}...", end=" ", flush=True)

        emails = scrape_site(domain)

        if emails:
            for email in emails:
                if email in already:
                    continue
                local = email.split("@")[0]
                first, last = "", ""
                if "." in local:
                    parts = local.split(".")
                    first, last = parts[0].capitalize(), parts[-1].capitalize()
                else:
                    first = local.capitalize()

                # If we know the name from our research, use it
                if known_name and len(known_name.split()) >= 2:
                    parts = known_name.split()
                    first, last = parts[0], parts[-1]
                elif known_name:
                    first = known_name

                results.append({
                    "email": email,
                    "first_name": first,
                    "last_name": last,
                    "website": f"https://{domain}",
                })
                print(f"Found: {first} {last} <{email}>")
        else:
            # If we have a known name, guess the email
            if known_name and len(known_name.split()) >= 2:
                parts = known_name.split()
                first_lower = parts[0].lower()
                guessed = f"{first_lower}@{domain}"
                if guessed not in already:
                    results.append({
                        "email": guessed,
                        "first_name": parts[0],
                        "last_name": parts[-1],
                        "website": f"https://{domain}",
                    })
                    print(f"Guessed: {parts[0]} {parts[-1]} <{guessed}>")
                else:
                    print("Already contacted")
            else:
                print("No contacts found")

        time.sleep(random.uniform(0.5, 1.5))

    # Append to contacts.csv
    if results:
        with open("contacts.csv", "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["email", "first_name", "last_name", "website"])
            for r in results:
                writer.writerow(r)

    print(f"\nFound {len(results)} new contacts, appended to contacts.csv")

if __name__ == "__main__":
    main()
