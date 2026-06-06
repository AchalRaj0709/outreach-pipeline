import os
import time
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

EAZYREACH_CLIENT_ID = os.getenv("EAZYREACH_CLIENT_ID")
EAZYREACH_CLIENT_SECRET = os.getenv("EAZYREACH_CLIENT_SECRET")

BASE_URL = "https://api.superflow.run/b2b"


def _get_auth_token() -> str:
    """
    Authenticate with Eazyreach and return a bearer token.
    """
    response = safe_request(
        "POST",
        f"{BASE_URL}/createAuthToken/",
        headers={"Content-Type": "application/json"},
        json={
            "clientId": EAZYREACH_CLIENT_ID,
            "clientSecret": EAZYREACH_CLIENT_SECRET
        }
    )

    data = response.json()

    if response.status_code == 200 and data.get("authToken"):
        print("   🔑 Eazyreach auth token acquired")
        return data["authToken"]
    else:
        raise Exception(f"Eazyreach auth failed: {data}")


def _check_balance(auth_token: str) -> float:
    """
    Check wallet balance before running lookups.
    """
    response = safe_request(
        "GET",
        f"{BASE_URL}/getGreenBalance",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    data = response.json()
    balance = data.get("balance", data.get("amount", 0))
    return balance


def get_verified_emails(contacts: list) -> list:
    """
    Takes a list of contacts (from Prospeo) with linkedin_url.
    Returns the same list enriched with verified work emails.
    """
    if not contacts:
        print("   ⚠️ No contacts to enrich")
        return []

    # Step 1: Authenticate
    print("\n📧 Stage 3: Eazyreach — Finding verified emails")
    auth_token = _get_auth_token()

    # Step 2: Check balance
    balance = _check_balance(auth_token)
    print(f"   💰 Wallet balance: {balance}")

    if balance <= 0:
        print("   ❌ Insufficient balance — skipping email enrichment")
        return contacts

    # Step 3: Enrich each contact
    enriched = []
    skipped = 0

    for i, contact in enumerate(contacts, 1):
        linkedin_url = contact.get("linkedin_url")

        if not linkedin_url:
            print(f"   ⚠️ [{i}/{len(contacts)}] {contact.get('name', 'Unknown')} — no LinkedIn URL, skipping")
            skipped += 1
            continue

        print(f"   🔍 [{i}/{len(contacts)}] {contact.get('name', 'Unknown')}...", end=" ")

        try:
            response = safe_request(
                "POST",
                f"{BASE_URL}/linkedin-emails",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {auth_token}"
                },
                json={"linkedinUrl": linkedin_url}
            )

            data = response.json()

            if response.status_code == 200 and data.get("status") == "success":
                emails = data.get("emails", [])

                if emails:
                    # Pick the best email: prefer "verified" over "probable"
                    best_email = None
                    for email_obj in emails:
                        if email_obj.get("verification") == "verified":
                            best_email = email_obj
                            break
                    if not best_email:
                        best_email = emails[0]

                    contact["email"] = best_email.get("email")
                    contact["email_verification"] = best_email.get("verification", "unknown")
                    print(f"✅ {contact['email']} ({contact['email_verification']})")
                else:
                    contact["email"] = None
                    contact["email_verification"] = None
                    print("❌ no emails found")

            elif response.status_code == 402:
                print("❌ insufficient balance — stopping")
                break

            elif response.status_code == 404:
                contact["email"] = None
                contact["email_verification"] = None
                print("❌ profile not found")

            else:
                contact["email"] = None
                contact["email_verification"] = None
                error_msg = data.get("message", response.status_code)
                print(f"⚠️ error: {error_msg}")

        except Exception as e:
            contact["email"] = None
            contact["email_verification"] = None
            print(f"❌ exception: {e}")

        enriched.append(contact)
        time.sleep(1)  # avoid rate limiting

    # Add any remaining contacts that weren't processed (due to balance issue)
    processed_ids = {c.get("person_id") for c in enriched}
    for contact in contacts:
        if contact.get("person_id") not in processed_ids:
            contact["email"] = None
            contact["email_verification"] = None
            enriched.append(contact)

    # Summary
    with_email = sum(1 for c in enriched if c.get("email"))
    print(f"\n   📊 Results: {with_email}/{len(enriched)} contacts have emails ({skipped} skipped — no LinkedIn)")

    return enriched
