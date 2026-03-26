#!/usr/bin/env python3
"""Round 3: Scrape Axial search funds + new sources."""

import csv
import re
import time
import random
import requests
from bs4 import BeautifulSoup

# New funds from Axial pages 1-3, Hunter Search Capital, and web searches
NEW_FUNDS = [
    # Axial page 1-2 actively sourcing
    ("", "industriasearchcapital.com"),
    ("", "bluetideinc.com"),
    ("", "toosharpecapital.com"),
    ("", "continuumlegacypartners.com"),
    ("", "ovhsearch.com"),
    ("", "cherrytreecap.com"),
    ("", "aquimontcapital.com"),
    ("", "paperstreetconsulting.com"),
    ("", "midatlanticexplorerfund.com"),
    ("", "peoplefirstcap.com"),
    ("", "rpmcapitalllc.com"),
    ("", "schucapital.com"),
    ("", "jaancapital.com"),
    ("", "lancastergroup.com"),
    ("", "endacapital.com"),
    ("", "sagepointcapital.com"),
    ("", "kingsightmanagement.com"),
    ("", "lmlcapital.com"),
    ("", "cliocapitalpartners.com"),
    ("", "exploracapitalpartners.com"),
    ("", "odinequitypartners.com"),
    # Axial page 3
    ("Dave Ritchie", "withrowparkgrowth.com"),
    ("", "summitviewholdings.com"),
    ("", "novavidacapital.com"),
    ("Luke Villermin", "glassbaycapital.com"),
    ("", "stenkocapital.com"),
    ("Federico Spadea", "atliancapital.com"),
    ("", "guddigrowth.com"),
    ("", "willowbranchcapital.com"),
    ("Erik Elbers", "logbridgeventures.com"),
    ("", "badapartners.com"),
    ("", "nilyaventures.com"),
    # Other new sources
    ("", "altasierracapital.com"),
    ("", "romanroadcapital.com"),
    ("", "evergoldcap.com"),
    ("", "griffinschultz.com"),
    ("", "sagagrowthpartners.com"),
    ("", "hillviewgroup.com"),
    ("", "fannoncreative.com"),
]

def load_already():
    already = set()
    for fname in ["sent_log.csv", "contacts.csv"]:
        try:
            with open(fname, "r") as f:
                for row in csv.DictReader(f):
                    email = row.get("email", "").strip().lower()
                    if "<" in email:
                        email = email.split("<")[1].rstrip(">")
                    already.add(email)
                    if "@" in email:
                        already.add(email.split("@")[1])
        except:
            pass
    return already

def extract_emails(text, domain):
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(pattern, text)
    skip = ["info@", "contact@", "hello@", "support@", "admin@", "noreply@", "privacy@",
            "legal@", "recruiting@", "opportunities@", "principal@", "careers@"]
    clean_domain = domain.replace("www.", "")
    return [e.lower() for e in emails
            if not any(e.lower().startswith(s) for s in skip)
            and clean_domain in e.lower()]

def scrape_site(domain):
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    all_emails = set()
    all_names = []

    for prefix in ["https://", "https://www."]:
        for path in ["", "/team", "/about", "/contact", "/about-us"]:
            try:
                resp = requests.get(f"{prefix}{domain}{path}", headers=headers, timeout=8, allow_redirects=True)
                if resp.status_code == 200:
                    emails = extract_emails(resp.text, domain)
                    all_emails.update(emails)

                    # Try to find names
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for meta in soup.find_all("meta"):
                        if meta.get("name", "").lower() in ["author", "og:author"]:
                            name = meta.get("content", "").strip()
                            if name and 1 < len(name.split()) <= 3:
                                all_names.append(name)
            except:
                continue

    return list(all_emails), all_names

def main():
    already = load_already()
    print(f"Already have {len(already)} emails/domains")

    results = []
    for known_name, domain in NEW_FUNDS:
        domain = domain.replace("https://", "").replace("http://", "").replace("www.", "")

        if domain in already:
            continue

        print(f"Scraping {domain}...", end=" ", flush=True)

        emails, names = scrape_site(domain)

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

                if known_name and len(known_name.split()) >= 2:
                    parts = known_name.split()
                    first, last = parts[0], parts[-1]

                results.append({"email": email, "first_name": first, "last_name": last, "website": f"https://{domain}"})
                print(f"Found: {first} {last} <{email}>")
                already.add(email)
        elif known_name and len(known_name.split()) >= 2:
            parts = known_name.split()
            guessed = f"{parts[0].lower()}@{domain}"
            if guessed not in already:
                results.append({"email": guessed, "first_name": parts[0], "last_name": parts[-1], "website": f"https://{domain}"})
                print(f"Guessed: {parts[0]} {parts[-1]} <{guessed}>")
                already.add(guessed)
            else:
                print("Already contacted")
        elif names:
            for name in names[:1]:
                parts = name.split()
                guessed = f"{parts[0].lower()}@{domain}"
                if guessed not in already:
                    results.append({"email": guessed, "first_name": parts[0], "last_name": parts[-1] if len(parts) > 1 else "", "website": f"https://{domain}"})
                    print(f"Name found, guessed: {name} <{guessed}>")
                    already.add(guessed)
        else:
            print("No contacts")

        time.sleep(random.uniform(0.3, 1.0))

    with open("round3_contacts.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["email", "first_name", "last_name", "website"])
        writer.writeheader()
        writer.writerows(results)

    print(f"\nFound {len(results)} new contacts -> round3_contacts.csv")

if __name__ == "__main__":
    main()
