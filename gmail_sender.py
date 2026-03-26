"""Gmail API sender - authenticates and sends emails."""

import base64
import os
import pickle
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import GMAIL_SCOPES, SENDER_EMAIL, SENDER_NAME


def get_gmail_service():
    """Authenticate and return Gmail API service."""
    creds = None
    token_path = os.path.join(os.path.dirname(__file__), "token.pickle")
    creds_path = os.path.join(os.path.dirname(__file__), "credentials.json")

    if os.path.exists(token_path):
        with open(token_path, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(creds_path):
                print("\n[ERROR] credentials.json not found!")
                print("You need to set up Google Cloud OAuth credentials.")
                print("See setup instructions in README or run: python setup_gmail.py")
                raise FileNotFoundError("credentials.json required for Gmail API")

            flow = InstalledAppFlow.from_client_secrets_file(creds_path, GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_path, "wb") as f:
            pickle.dump(creds, f)

    return build("gmail", "v1", credentials=creds)


def send_email(service, to_email: str, subject: str, body: str, attachment_path: str = None) -> dict:
    """Send an email via Gmail API.

    Returns the sent message metadata including threadId for follow-ups.
    """
    msg = MIMEMultipart() if attachment_path else MIMEText(body)

    if attachment_path:
        msg.attach(MIMEText(body))
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={os.path.basename(attachment_path)}",
            )
            msg.attach(part)

    msg["to"] = to_email
    msg["from"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
    msg["subject"] = subject

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result = service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()

    return result


def send_followup(service, to_email: str, subject: str, body: str, thread_id: str) -> dict:
    """Send a follow-up email on the same thread."""
    msg = MIMEText(body)
    msg["to"] = to_email
    msg["from"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
    msg["subject"] = f"Re: {subject}"
    # In-Reply-To and References headers help thread the email
    msg["In-Reply-To"] = f"<{thread_id}@mail.gmail.com>"
    msg["References"] = f"<{thread_id}@mail.gmail.com>"

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result = service.users().messages().send(
        userId="me", body={"raw": raw, "threadId": thread_id}
    ).execute()

    return result


def get_sent_emails(service, query: str = "in:sent subject:\"Quick Ask from a Chester County Entrepreneur\"") -> list:
    """Fetch already-sent emails to avoid duplicates."""
    sent = []
    results = service.users().messages().list(userId="me", q=query, maxResults=500).execute()
    messages = results.get("messages", [])

    while "nextPageToken" in results:
        results = service.users().messages().list(
            userId="me", q=query, maxResults=500, pageToken=results["nextPageToken"]
        ).execute()
        messages.extend(results.get("messages", []))

    for msg_meta in messages:
        msg = service.users().messages().get(userId="me", id=msg_meta["id"], format="metadata").execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        to_email = headers.get("To", "")
        sent.append({
            "email": to_email.strip().lower(),
            "thread_id": msg.get("threadId", ""),
            "date": headers.get("Date", ""),
            "message_id": msg_meta["id"],
        })

    return sent
