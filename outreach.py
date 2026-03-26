#!/usr/bin/env python3
"""Search Fund Cold Email Outreach Engine.

Usage:
    python outreach.py --send --csv contacts.csv           # Send emails
    python outreach.py --send --csv contacts.csv --dry-run # Preview only
    python outreach.py --followup                          # Send 7-day follow-ups
    python outreach.py --import-sent                       # Import already-sent emails
    python outreach.py --send --csv contacts.csv --limit 5 # Send only 5
"""

import argparse
import csv
import os
import random
import sys
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

from config import (
    CONTACTS_CSV,
    FOLLOWUP_DAYS,
    FOLLOWUP_TEMPLATE,
    MAX_DELAY_SECONDS,
    MIN_DELAY_SECONDS,
    SENT_LOG,
    SUBJECT_LINE,
)
from email_generator import generate_personalized_email, get_gemini_client
from gmail_sender import get_gmail_service, get_sent_emails, send_email, send_followup
from researcher import extract_name_from_email, get_fund_domain, scrape_fund_website

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")


def load_contacts(csv_path: str) -> list[dict]:
    """Load contacts from CSV. Expected columns: email, first_name (optional), last_name (optional), website (optional)."""
    contacts = []
    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email", "").strip().lower()
            if not email:
                continue
            contacts.append({
                "email": email,
                "first_name": row.get("first_name", "").strip(),
                "last_name": row.get("last_name", "").strip(),
                "website": row.get("website", "").strip(),
            })
    return contacts


def load_sent_log() -> dict:
    """Load sent log. Returns dict of email -> {date, thread_id, status}."""
    sent = {}
    if not os.path.exists(SENT_LOG):
        return sent
    with open(SENT_LOG, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sent[row["email"].lower()] = {
                "date": row.get("date", ""),
                "thread_id": row.get("thread_id", ""),
                "status": row.get("status", "sent"),
            }
    return sent


def save_to_sent_log(email: str, thread_id: str, status: str = "sent"):
    """Append to sent log."""
    file_exists = os.path.exists(SENT_LOG)
    with open(SENT_LOG, "a") as f:
        writer = csv.DictWriter(f, fieldnames=["email", "date", "thread_id", "status"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "email": email.lower(),
            "date": datetime.now().isoformat(),
            "thread_id": thread_id,
            "status": status,
        })


def import_already_sent():
    """Import already-sent emails from Gmail to avoid duplicates."""
    print("Connecting to Gmail...")
    service = get_gmail_service()
    print("Fetching sent emails...")
    sent_emails = get_sent_emails(service)
    print(f"Found {len(sent_emails)} previously sent emails.")

    existing = load_sent_log()
    new_count = 0
    for entry in sent_emails:
        if entry["email"] not in existing:
            save_to_sent_log(entry["email"], entry["thread_id"], "sent")
            new_count += 1

    print(f"Imported {new_count} new entries to sent log.")
    print(f"Total in sent log: {len(existing) + new_count}")


def run_send(csv_path: str, dry_run: bool = False, limit: int = None, attachment: str = None):
    """Main send loop."""
    contacts = load_contacts(csv_path)
    sent_log = load_sent_log()
    print(f"Loaded {len(contacts)} contacts from {csv_path}")
    print(f"Already sent to {len(sent_log)} people")

    # Filter out already-sent
    to_send = [c for c in contacts if c["email"] not in sent_log]
    print(f"{len(to_send)} new contacts to email")

    if limit:
        to_send = to_send[:limit]
        print(f"Limited to {limit} emails this run")

    if not to_send:
        print("No new contacts to email!")
        return

    # Init services
    gemini = get_gemini_client(GEMINI_API_KEY)
    if not dry_run:
        print("Connecting to Gmail...")
        gmail = get_gmail_service()

    for i, contact in enumerate(to_send):
        email = contact["email"]
        first_name = contact["first_name"]
        last_name = contact["last_name"]
        website = contact["website"]

        # Extract name from email if not provided
        if not first_name:
            first_name, inferred_last = extract_name_from_email(email)
            if not last_name:
                last_name = inferred_last

        # Get fund website if not provided
        if not website:
            website = get_fund_domain(email)

        print(f"\n[{i+1}/{len(to_send)}] {first_name} {last_name} <{email}>")
        print(f"  Fund website: {website}")

        # Research the fund
        print("  Researching fund website...")
        fund_info = scrape_fund_website(website)
        if fund_info.get("fund_name"):
            print(f"  Fund: {fund_info['fund_name']}")

        # Generate personalized email
        print("  Generating personalized email...")
        body = generate_personalized_email(first_name, last_name, email, fund_info, gemini)

        if dry_run:
            print(f"\n  --- DRY RUN ---")
            print(f"  To: {email}")
            print(f"  Subject: {SUBJECT_LINE}")
            print(f"  Body:\n")
            for line in body.split("\n"):
                print(f"    {line}")
            print(f"  --- END ---\n")
        else:
            # Send it
            print("  Sending...")
            try:
                result = send_email(gmail, email, SUBJECT_LINE, body, attachment)
                thread_id = result.get("threadId", "")
                save_to_sent_log(email, thread_id, "sent")
                print(f"  SENT! Thread ID: {thread_id}")
            except Exception as e:
                print(f"  ERROR sending: {e}")
                save_to_sent_log(email, "", f"error: {e}")
                continue

            # Random delay to avoid spam detection
            if i < len(to_send) - 1:
                delay = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
                print(f"  Waiting {delay}s before next email...")
                time.sleep(delay)

    print(f"\nDone! {'(DRY RUN)' if dry_run else f'Sent {len(to_send)} emails.'}")


def run_followup(dry_run: bool = False):
    """Send follow-ups to people who haven't responded after FOLLOWUP_DAYS."""
    sent_log = load_sent_log()
    cutoff = datetime.now() - timedelta(days=FOLLOWUP_DAYS)

    to_followup = []
    for email, entry in sent_log.items():
        if entry["status"] != "sent":
            continue
        if not entry["thread_id"]:
            continue
        try:
            sent_date = datetime.fromisoformat(entry["date"])
        except (ValueError, TypeError):
            continue
        if sent_date < cutoff:
            to_followup.append({"email": email, **entry})

    print(f"Found {len(to_followup)} contacts due for follow-up (sent > {FOLLOWUP_DAYS} days ago)")

    if not to_followup:
        return

    if not dry_run:
        gmail = get_gmail_service()

    for i, contact in enumerate(to_followup):
        email = contact["email"]
        thread_id = contact["thread_id"]

        print(f"\n[{i+1}/{len(to_followup)}] Following up with {email}")

        if dry_run:
            print(f"  Subject: Re: {SUBJECT_LINE}")
            print(f"  Thread: {thread_id}")
            print(f"  Body: {FOLLOWUP_TEMPLATE[:100]}...")
        else:
            try:
                send_followup(gmail, email, SUBJECT_LINE, FOLLOWUP_TEMPLATE, thread_id)
                # Update status in log
                save_to_sent_log(email, thread_id, "followed_up")
                print(f"  FOLLOWED UP!")
            except Exception as e:
                print(f"  ERROR: {e}")

            if i < len(to_followup) - 1:
                delay = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
                print(f"  Waiting {delay}s...")
                time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(description="Search Fund Cold Email Engine")
    parser.add_argument("--send", action="store_true", help="Send emails from CSV")
    parser.add_argument("--followup", action="store_true", help="Send follow-ups")
    parser.add_argument("--import-sent", action="store_true", help="Import already-sent from Gmail")
    parser.add_argument("--csv", type=str, default=CONTACTS_CSV, help="Path to contacts CSV")
    parser.add_argument("--dry-run", action="store_true", help="Preview emails without sending")
    parser.add_argument("--limit", type=int, help="Max emails to send this run")
    parser.add_argument("--attachment", type=str, help="Path to PDF attachment (industry thesis)")

    args = parser.parse_args()

    if args.import_sent:
        import_already_sent()
    elif args.send:
        run_send(args.csv, dry_run=args.dry_run, limit=args.limit, attachment=args.attachment)
    elif args.followup:
        run_followup(dry_run=args.dry_run)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
