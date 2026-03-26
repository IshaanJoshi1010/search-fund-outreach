#!/usr/bin/env python3
"""Scrape search fund websites to build contacts CSV."""

import csv
import re
import time
import random
import requests
from bs4 import BeautifulSoup

# All fund websites from searchfunds.net, anacapa, and other sources
# Excluding ones Ishaan has already emailed
FUND_WEBSITES = [
    # From searchfunds.net active searchers
    "olympiacp.com",
    "rolandhallpartners.com",
    "castorkey.com",
    "balboagrowth.com",
    "excelsa-partners.com",
    "highlandlegacy.capital",
    "crescent-partners.com",
    "nuarcpartners.com",
    "wellsstreetpartners.com",
    "doradearborn.com",
    "wickdalecapital.com",
    "soliditylane.com",
    "mbreakerpartners.com",
    "zenith-gp.com",
    "dunecreekcapital.com",
    "sunset-legacy.com",
    "fwdpartner.com",
    "canelopartners.com",
    "gracecourt-partners.com",
    "evergritpartners.com",
    "asymmetricpartners.com",
    "presidioparkgroup.com",
    "northclarkpartners.com",
    "hillsidesuccession.com",
    "nextsummitpartners.com",
    "kivacapitalpartners.com",
    "summitrootscapital.com",
    "lullwaterco.com",
    # From Anacapa portfolio - search funds
    "accretiacapital.com",
    "accretivevaluegroup.com",
    "annisoncap.com",
    "arpcapitalpartners.com",
    "ascensionpointcap.com",
    "backcountrycapital.com",
    "btcpartnersllc.com",
    "blueoceanep.com",
    "brasstower.com",
    "cascadiancapital.com",
    "castle-capital.com",
    "charlsoncapital.com",
    "chilionjackcapital.com",
    "chinookcapitalgroup.com",
    "claremontsquarecp.com",
    "convexinvesting.com",
    "cornerstonecontinuity.com",
    "cpsmanagementpartners.com",
    "cpcpartners.com",
    "dripcapitalpartners.com",
    "dunmorecapitalpartners.com",
    "elkcapitalpartners.com",
    "etago-capital.com",
    "fellsviewcapital.com",
    "foxglovestreetcapital.com",
    "freestone-companies.com",
    "glasslakecapital.com",
    "glanstone.com",
    "gloriaavenuepartners.com",
    "greenstreetgm.com",
    "greenwichpointcap.com",
    "guardiangrowthfund.com",
    "highparkcapital.com",
    "horsemenpartners.com",
    "infinitasventures.com",
    "inwoodcreekcap.com",
    "ironcladcap.com",
    "januarypartners.com",
    "junipervalleycapital.com",
    "lakeside-mp.com",
    "legacypursuit.com",
    "leonidcapital.com",
    "leonidascapitalpartners.com",
    "leonispartners.com",
    "lightbeamcapital.com",
    "logcappartners.com",
    "maximus-capital-partners.com",
    "meridionalequity.com",
    "metanoiacapital.com",
    "msixcapitalgroup.com",
    "mugellogroup.com",
    "mtlcapital.com",
    "nalimcapital.com",
    "nf-enterprises.com",
    "oakhillequity.com",
    "oakstreampartners.com",
    "onelinepartners.com",
    "perigeecapital.com",
    "poplarpartners.com",
    "onepraetorian.com",
    "quatrefoilcapital.com",
    "railfencecapital.com",
    "riomarcapital.com",
    "rivetcapitalpartners.com",
    "rolandhallpartners.com",
    "rosemorecapital.com",
    "saundersstreet.com",
    "searchpartycapital.com",
    "senecacreekpartners.com",
    "sevenseas-capital.com",
    "shoalsgrowth.com",
    "silverfieldcapital.com",
    "snowcranecap.com",
    "sophiapartners.com",
    "steadfeather.com",
    "thebisoncompanies.com",
    "timpcapital.com",
    "tomacap.com",
    "tribulagroup.com",
    "tridentholding.com",
    "twobridgeslp.com",
    "uppervalleypartners.com",
    "valentcapitalpartners.com",
    "vasthillpartners.com",
    "volleypartners.com",
    "westernridgepartners.com",
    "willowhillcap.com",
    "wolfpointgrowth.com",
    "commencementbaypartners.com",
    "trekpartnersllc.com",
]

# Already emailed domains (from sent log)
ALREADY_EMAILED = set()


def load_already_emailed():
    """Load domains already emailed from sent_log.csv."""
    try:
        with open("sent_log.csv", "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = row.get("email", "")
                if "@" in email:
                    domain = email.split("@")[1].strip().lower()
                    # Strip angle brackets and name parts
                    domain = domain.rstrip(">").strip()
                    ALREADY_EMAILED.add(domain)
    except FileNotFoundError:
        pass


def extract_emails_from_text(text: str) -> list[str]:
    """Find email addresses in text."""
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(pattern, text)
    # Filter out common non-person emails
    skip = ["info@", "contact@", "hello@", "support@", "admin@", "noreply@", "privacy@", "legal@"]
    return [e for e in emails if not any(e.lower().startswith(s) for s in skip)]


def extract_names_from_page(soup: BeautifulSoup, domain: str) -> list[dict]:
    """Try to find people's names on the page."""
    people = []

    # Look for common patterns: team sections, about pages
    # Check meta tags for author
    for meta in soup.find_all("meta"):
        if meta.get("name", "").lower() in ["author", "og:author"]:
            content = meta.get("content", "").strip()
            if content and len(content.split()) <= 4:
                people.append({"name": content, "source": "meta"})

    # Look for structured data
    for script in soup.find_all("script", type="application/ld+json"):
        text = script.string or ""
        # Look for name fields
        name_matches = re.findall(r'"name"\s*:\s*"([^"]+)"', text)
        for name in name_matches:
            if len(name.split()) in [2, 3] and not any(c in name for c in ["@", "http", "."]):
                people.append({"name": name, "source": "ld+json"})

    return people


def scrape_fund(domain: str) -> list[dict]:
    """Scrape a fund website for contact info."""
    contacts = []
    urls_to_try = [
        f"https://{domain}",
        f"https://{domain}/team",
        f"https://{domain}/about",
        f"https://{domain}/contact",
        f"https://www.{domain}",
        f"https://www.{domain}/team",
        f"https://www.{domain}/about",
    ]

    all_emails = set()
    all_names = []
    all_text = ""

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }

    for url in urls_to_try:
        try:
            resp = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                text = soup.get_text(separator=" ", strip=True)
                all_text += " " + text

                # Find emails
                page_emails = extract_emails_from_text(resp.text)
                all_emails.update(page_emails)

                # Find names
                names = extract_names_from_page(soup, domain)
                all_names.extend(names)

        except Exception:
            continue

    # Match emails to the domain
    domain_emails = [e for e in all_emails if domain.replace("www.", "") in e.lower()]

    if domain_emails:
        for email in domain_emails:
            local = email.split("@")[0]
            first_name = ""
            last_name = ""

            # Try to extract name from email
            if "." in local:
                parts = local.split(".")
                first_name = parts[0].capitalize()
                last_name = parts[-1].capitalize()
            else:
                first_name = local.capitalize()

            # Try to match with scraped names
            for person in all_names:
                name_parts = person["name"].split()
                if len(name_parts) >= 2:
                    if name_parts[0].lower() == first_name.lower() or local.lower() in person["name"].lower():
                        first_name = name_parts[0]
                        last_name = name_parts[-1]
                        break

            contacts.append({
                "email": email.lower(),
                "first_name": first_name,
                "last_name": last_name,
                "website": f"https://{domain}",
            })
    else:
        # No emails found, but we might be able to guess common patterns
        # Only if we found a name
        for person in all_names[:2]:  # Max 2 people
            name_parts = person["name"].split()
            if len(name_parts) >= 2:
                first = name_parts[0].lower()
                last = name_parts[-1].lower()
                # Try common email patterns
                guesses = [
                    f"{first}@{domain}",
                    f"{first}.{last}@{domain}",
                ]
                contacts.append({
                    "email": guesses[0],  # Most common for search funds
                    "first_name": name_parts[0],
                    "last_name": name_parts[-1],
                    "website": f"https://{domain}",
                    "guessed": True,
                })

    return contacts


def main():
    load_already_emailed()
    print(f"Already emailed {len(ALREADY_EMAILED)} domains")

    all_contacts = []
    skipped = 0
    errors = 0

    # Deduplicate fund list
    funds = list(dict.fromkeys(FUND_WEBSITES))

    for i, domain in enumerate(funds):
        clean_domain = domain.replace("www.", "").lower()
        if clean_domain in ALREADY_EMAILED:
            skipped += 1
            continue

        print(f"[{i+1}/{len(funds)}] Scraping {domain}...", end=" ", flush=True)

        try:
            contacts = scrape_fund(domain)
            if contacts:
                for c in contacts:
                    print(f"Found: {c['first_name']} {c['last_name']} <{c['email']}>")
                    all_contacts.append(c)
            else:
                print("No contacts found")
        except Exception as e:
            print(f"Error: {e}")
            errors += 1

        # Small delay
        time.sleep(random.uniform(0.5, 1.5))

    # Write results
    output_file = "new_contacts.csv"
    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["email", "first_name", "last_name", "website"])
        writer.writeheader()
        for c in all_contacts:
            writer.writerow({
                "email": c["email"],
                "first_name": c["first_name"],
                "last_name": c["last_name"],
                "website": c["website"],
            })

    print(f"\nDone!")
    print(f"  Found: {len(all_contacts)} contacts")
    print(f"  Skipped (already emailed): {skipped}")
    print(f"  Errors: {errors}")
    print(f"  Saved to: {output_file}")


if __name__ == "__main__":
    main()
