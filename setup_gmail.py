#!/usr/bin/env python3
"""Quick setup script - tests Gmail API connection."""

from gmail_sender import get_gmail_service

def main():
    print("Setting up Gmail API connection...")
    print("A browser window will open for Google OAuth login.\n")

    try:
        service = get_gmail_service()
        profile = service.users().getProfile(userId="me").execute()
        print(f"Connected to: {profile['emailAddress']}")
        print(f"Total messages: {profile.get('messagesTotal', 'N/A')}")
        print("\nGmail API setup complete! You're ready to send emails.")
    except Exception as e:
        print(f"\nError: {e}")
        print("\nTo fix this, you need to:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project (or select existing)")
        print("3. Enable the Gmail API:")
        print("   - APIs & Services > Library > search 'Gmail API' > Enable")
        print("4. Create OAuth credentials:")
        print("   - APIs & Services > Credentials > Create Credentials > OAuth client ID")
        print("   - Application type: Desktop app")
        print("   - Download the JSON file")
        print("5. Rename it to 'credentials.json' and put it in this folder:")
        print(f"   {__file__.rsplit('/', 1)[0]}/credentials.json")
        print("6. Run this script again: python setup_gmail.py")

if __name__ == "__main__":
    main()
