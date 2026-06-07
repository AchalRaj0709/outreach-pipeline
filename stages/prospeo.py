import os
import time
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

PROSPEO_API_KEY = os.getenv("PROSPEO_API_KEY")

MAX_ENRICH_PER_DAY = 50   # free plan daily limit
BATCH_SIZE = 20            # free plan per-minute limit
BATCH_WAIT_SECONDS = 65   # wait between batches to respect per-minute limit


def get_decision_makers(domains: list) -> list:
    """
    Takes a list of company domains.
    Returns a list of decision makers with person_id and LinkedIn URLs.
    """
    contacts = []

    for domain in domains:
        print(f"🔍 Searching decision makers for: {domain}")

        try:
            response = safe_request(
                "POST",
                "https://api.prospeo.io/search-person",
                headers={
                    "Content-Type": "application/json",
                    "X-KEY": PROSPEO_API_KEY
                },
                json={
                    "page": 1,
                    "filters": {
                        "company": {
                            "websites": {
                                "include": [domain]
                            }
                        }
                    }
                }
            )

            data = response.json()

            if response.status_code == 200 and not data.get("error"):
                results = data.get("results", [])
                print(f"   ✅ Found {len(results)} contacts")

                for result in results:
                    person = result.get("person", {})
                    company = result.get("company", {})

                    contacts.append({
                        "person_id": person.get("person_id"),
                        "name": person.get("full_name"),
                        "title": person.get("current_job_title"),
                        "company": company.get("name", domain),
                        "domain": domain,
                        "linkedin_url": person.get("linkedin_url")
                    })
            else:
                print(f"   ⚠️ No results for {domain}: {data.get('error_code')}")

        except Exception as e:
            print(f"   ❌ Error for {domain}: {e}")

        time.sleep(1)

    return contacts


def get_verified_emails(contacts: list) -> list:
    """
    Uses Prospeo single Enrich endpoint one contact at a time.
    Respects: 1 req/sec, 20 req/min, 50 req/day limits.
    """
    if not contacts:
        print("   ⚠️ No contacts to enrich.")
        return []

    # Cap to daily limit
    contacts_to_enrich = contacts[:MAX_ENRICH_PER_DAY]
    skipped = len(contacts) - len(contacts_to_enrich)

    print(f"\n📧 Stage 3: Prospeo Enrich — Finding verified emails...")
    print(f"   📊 Enriching {len(contacts_to_enrich)} of {len(contacts)} contacts")
    if skipped > 0:
        print(f"   ⚠️ Skipping {skipped} contacts due to 50/day limit")

    enriched = 0
    failed = 0

    for i, contact in enumerate(contacts_to_enrich, 1):
        person_id = contact.get("person_id")

        if not person_id:
            print(f"   ⚠️ [{i}/{len(contacts_to_enrich)}] {contact.get('name')} — no person_id, skipping")
            contact["email"] = None
            continue

        print(f"   🔍 [{i}/{len(contacts_to_enrich)}] {contact.get('name')}...", end=" ")

        try:
            response = safe_request(
                "POST",
                "https://api.prospeo.io/enrich-person",
                headers={
                    "Content-Type": "application/json",
                    "X-KEY": PROSPEO_API_KEY
                },
                json={
                    "only_verified_email": True,
                    "data": {
                        "person_id": person_id
                    }
                },
                retries=3,
                backoff=30.0
            )

            data = response.json()

            if response.status_code == 200 and not data.get("error"):
                person = data.get("person", {})
                email_obj = person.get("email", {})
                email = email_obj.get("email") if email_obj else None
                contact["email"] = email
                if email:
                    print(f"✅ {email}")
                    enriched += 1
                else:
                    print("❌ no email found")
                    failed += 1
            else:
                error_code = data.get("error_code", "unknown")
                print(f"❌ {error_code}")
                contact["email"] = None
                failed += 1

        except Exception as e:
            print(f"❌ exception: {e}")
            contact["email"] = None
            failed += 1

        # Respect 1 req/sec limit — wait 2s to be safe
        time.sleep(2)

        # Every 15 requests, wait extra to respect per-minute limit
        if i % 15 == 0:
            print(f"   ⏳ Pausing 65s to respect per-minute rate limit...")
            time.sleep(65)

    # Set email=None for contacts that weren't processed
    for contact in contacts[MAX_ENRICH_PER_DAY:]:
        contact["email"] = None

    print(f"\n   📊 Enrichment complete: {enriched} emails found, {failed} not found")
    return contacts