"""Generate personalized cold emails using Gemini API."""

from google import genai
from config import YOUR_PITCH, SENDER_NAME


def get_gemini_client(api_key: str):
    """Initialize Gemini client."""
    return genai.Client(api_key=api_key)


def generate_personalized_email(
    first_name: str,
    last_name: str,
    email: str,
    fund_info: dict,
    client,
) -> str:
    """Generate a personalized cold email for a search fund manager."""

    fund_context = ""
    if fund_info.get("raw_text") and "Could not scrape" not in fund_info["raw_text"]:
        fund_context = f"""
Here is information scraped from their fund's website ({fund_info.get('fund_name', 'unknown')}):
{fund_info['raw_text'][:2000]}
"""
    else:
        fund_context = f"""
I couldn't scrape their website, so use just their name and email domain ({email.split('@')[1]}) to infer what you can about their fund.
"""

    prompt = f"""You are writing a cold email from Ishaan Joshi to a search fund manager for an internship opportunity.

RECIPIENT:
- Name: {first_name} {last_name}
- Email: {email}
{fund_context}

ISHAAN'S BACKGROUND (use this as the core pitch):
{YOUR_PITCH}

INSTRUCTIONS:
1. Write a personalized opening (1-2 sentences) that references something SPECIFIC about their fund, background, or industry focus. If the website mentions specific industries (e.g., healthcare services, industrial manufacturing), mention that. If it mentions the searcher's background (e.g., ex-McKinsey, HBS grad), reference it.
2. Then flow into the core pitch naturally.
3. Keep the tone conversational and genuine — not salesy or overly formal. This is a college kid reaching out, not a corporate pitch.
4. End with the ask for a 20-30 minute call.
5. Sign off with just "Best,\\nIshaan"
6. Total length: 150-250 words. Keep it tight.
7. Do NOT use em dashes. Do NOT use phrases like "I came across" or "I stumbled upon". Be direct.
8. Start with "Hi {first_name},"
9. Make it sound like a real person wrote it, not AI. Vary sentence structure. Be specific, not generic.

Write ONLY the email body. No subject line."""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()
