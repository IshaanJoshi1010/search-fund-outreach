"""Configuration for search fund outreach."""

# Your info
SENDER_NAME = "Ishaan Joshi"
SENDER_EMAIL = "ishaanjosh111@gmail.com"

# Email settings
SUBJECT_LINE = "Quick Ask from a Chester County Entrepreneur"
MIN_DELAY_SECONDS = 30
MAX_DELAY_SECONDS = 90
FOLLOWUP_DAYS = 7

# Your pitch (the constant part of every email)
YOUR_PITCH = """I am an incoming freshman at UT Austin's Electrical and Computer Engineering program (ECB) and Canfield Business Honors Program, a highly selective 25-student cohort. I wanted to connect with you as someone who has taken the search fund path.

Over the past few years, I co-founded two B2B SaaS startups — InstaTrain (raised a $100K pre-seed round) and Luminerra — and was selected as a Morgan Stanley Scholar. I'm looking to apply that operator mindset to investing, particularly at the intersection of technology and entrepreneurship through acquisition.

After reading the Stanford Search Fund Primer cover to cover, I've developed a genuine appreciation for the ETA model and the unique challenges of the search phase. I'd love to learn more about your experience and explore how I might contribute to your search process — whether that's industry research, deal sourcing, or other groundwork.

Would you have 20-30 minutes for a quick call? I'd be grateful for the chance to learn from you directly."""

# Follow-up template
FOLLOWUP_TEMPLATE = """Just wanted to follow up on my email below — I know how busy the search process can be. I'd genuinely love to hear about your experience and see if there's any way I can be helpful to your search.

Would you have time for a brief call this week?

Best,
Ishaan"""

# Claude API settings
CLAUDE_MODEL = "claude-sonnet-4-20250514"

# CSV file path
CONTACTS_CSV = "contacts.csv"
SENT_LOG = "sent_log.csv"

# Gmail API scopes
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.readonly"]
