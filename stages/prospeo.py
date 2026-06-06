import os
import time
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

PROSPEO_API_KEY = os.getenv("PROSPEO_API_KEY")

def get_decision_makers(domains: list) -> list:
    """
    Takes a list of company domains
    Returns a list of decision makers with person_id and LinkedIn URLs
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
                        },
                        "person_seniority": {
                            "include": [
                                "C-Suite",
                                "Founder/Owner",
                                "Vice President",
                                "Director"
                            ]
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

        time.sleep(1)  # avoid rate limiting

    return contacts