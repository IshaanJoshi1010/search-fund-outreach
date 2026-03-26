# Search Fund Cold Email Outreach Engine

Automated cold outreach system for contacting search fund managers. Scrapes fund websites, generates personalized emails via Gemini AI, and sends them through Gmail with smart deduplication and follow-up tracking.

## What it does

1. Loads contacts from a CSV (email, first name, last name, fund website)
2. Scrapes each fund's website to gather context
3. Uses Gemini AI to generate a personalized email referencing the fund's specific focus/background
4. Sends via Gmail API with randomized delays (30-90s) to avoid spam flags
5. Logs every sent email with thread IDs for follow-ups
6. Supports automated follow-ups after N days on the same Gmail thread

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:
```
GEMINI_API_KEY=your_key_here
```

Get a Gemini API key at https://aistudio.google.com/apikey

### 3. Set up Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project and enable the Gmail API
3. Create OAuth 2.0 credentials (Desktop app)
4. Download the credentials JSON and save as `credentials.json` in this directory
5. Run `python setup_gmail.py` to authenticate (opens browser)
6. This creates `token.pickle` which caches your auth

### 4. Customize your pitch

Edit `config.py`:
- `SENDER_NAME` / `SENDER_EMAIL` - your info
- `SUBJECT_LINE` - email subject
- `YOUR_PITCH` - the core pitch text that gets personalized per recipient
- `FOLLOWUP_TEMPLATE` - follow-up email text
- `MIN_DELAY_SECONDS` / `MAX_DELAY_SECONDS` - delay between sends

### 5. Prepare contacts CSV

Create a CSV with these columns:
```csv
email,first_name,last_name,website
john@examplefund.com,John,Smith,https://examplefund.com
```

`first_name`, `last_name`, and `website` are optional -- the system will infer names from the email and derive the website from the email domain if not provided.

## Usage

```bash
# Send emails from a CSV
python outreach.py --send --csv contacts.csv

# Preview without sending (dry run)
python outreach.py --send --csv contacts.csv --dry-run

# Send only N emails
python outreach.py --send --csv contacts.csv --limit 10

# Send with a PDF attachment
python outreach.py --send --csv contacts.csv --attachment thesis.pdf

# Send follow-ups (to people who haven't responded after 7 days)
python outreach.py --followup

# Import already-sent emails from Gmail to avoid duplicates
python outreach.py --import-sent
```

## Files

| File | Purpose |
|------|---------|
| `outreach.py` | Main CLI script - orchestrates everything |
| `config.py` | Configuration - pitch text, delays, settings |
| `email_generator.py` | Gemini AI email personalization |
| `gmail_sender.py` | Gmail API send/follow-up |
| `researcher.py` | Fund website scraper |
| `setup_gmail.py` | One-time Gmail OAuth setup |
| `scrape_contacts.py` | Scrape search fund directories for contacts |

## How personalization works

For each contact, the system:
1. Scrapes their fund website (up to 3000 chars of text)
2. Sends the website content + your pitch to Gemini
3. Gemini writes a personalized opening that references their specific fund focus, background, or industry
4. The rest of the email uses your core pitch

This means every email is unique while keeping your message consistent.
