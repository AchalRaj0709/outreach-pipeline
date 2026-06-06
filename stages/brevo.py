import os
import urllib.parse
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

BREVO_API_KEY = os.getenv("BREVO_API_KEY")

def _ensure_company_attribute(headers: dict):
    """
    Ensure the custom attribute 'COMPANY' exists in Brevo.
    """
    try:
        r = safe_request("GET", "https://api.brevo.com/v3/contacts/attributes", headers=headers)
        if r.status_code == 200:
            data = r.json()
            # The structure has normal_attributes, transactional_attributes, etc.
            normal_attrs = data.get("normal_attributes", [])
            existing_names = {attr.get("name") for attr in normal_attrs}
            
            if "COMPANY" not in existing_names:
                print("   🛠️ Custom attribute 'COMPANY' not found. Creating it...")
                create_url = "https://api.brevo.com/v3/contacts/attributes/normal/COMPANY"
                create_r = safe_request("POST", create_url, json={"type": "text"}, headers=headers)
                if create_r.status_code in (200, 201, 204):
                    print("   ✅ Custom attribute 'COMPANY' created successfully")
                else:
                    print(f"   ⚠️ Could not create custom attribute 'COMPANY': {create_r.text}")
            else:
                print("   ✅ Verified: Custom attribute 'COMPANY' exists")
    except Exception as e:
        print(f"   ⚠️ Error checking/creating 'COMPANY' attribute: {e}")


def _ensure_list(headers: dict, list_name: str) -> int:
    """
    Check if a list exists by name. If not, create it in folderId 1.
    Returns the list ID.
    """
    try:
        r = safe_request("GET", "https://api.brevo.com/v3/contacts/lists", headers=headers)
        if r.status_code == 200:
            data = r.json()
            lists = data.get("lists", [])
            for lst in lists:
                if lst.get("name") == list_name:
                    print(f"   ✅ Found existing list '{list_name}' (ID: {lst.get('id')})")
                    return lst.get("id")
                    
        # Create the list under folder 1
        print(f"   🛠️ List '{list_name}' not found. Creating it under folder 1...")
        payload = {
            "name": list_name,
            "folderId": 1
        }
        create_r = safe_request("POST", "https://api.brevo.com/v3/contacts/lists", json=payload, headers=headers)
        if create_r.status_code in (200, 201):
            list_id = create_r.json().get("id")
            print(f"   ✅ Created list '{list_name}' (ID: {list_id})")
            return list_id
        else:
            raise Exception(f"Failed to create list: {create_r.text}")
    except Exception as e:
        print(f"   ❌ Error ensuring list exists: {e}")
        raise


def upload_contacts_to_brevo(contacts: list, list_name: str = "Outreach Pipeline Leads") -> None:
    """
    Uploads a list of contacts with verified emails to Brevo.
    Creates or updates each contact and adds them to the target list.
    """
    if not BREVO_API_KEY:
        print("   ⚠️ BREVO_API_KEY is not set in environment variables. Skipping Brevo import.")
        return

    # Filter to only contacts that have an email address
    valid_contacts = [c for c in contacts if c.get("email")]
    if not valid_contacts:
        print("\n📤 Stage 4: Brevo — No contacts with emails to upload.")
        return

    print(f"\n📤 Stage 4: Brevo — Ingesting {len(valid_contacts)} contacts into list '{list_name}'")

    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json"
    }

    # Step 1: Ensure custom company attribute exists
    _ensure_company_attribute(headers)

    # Step 2: Ensure target list exists
    try:
        list_id = _ensure_list(headers, list_name)
    except Exception as e:
        print(f"   ❌ Aborting Brevo import due to list configuration error: {e}")
        return

    # Step 3: Add/Update each contact
    for i, contact in enumerate(valid_contacts, 1):
        email = contact.get("email").strip()
        full_name = contact.get("name", "")
        title = contact.get("title", "")
        company = contact.get("company", "")
        linkedin = contact.get("linkedin_url", "")

        # Split full name into first and last name
        first_name, last_name = "", ""
        if full_name:
            parts = full_name.strip().split(maxsplit=1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) == 2 else ""

        attributes = {
            "FIRSTNAME": first_name,
            "LASTNAME": last_name,
            "JOB_TITLE": title,
            "COMPANY": company,
            "LINKEDIN": linkedin
        }

        print(f"   👤 [{i}/{len(valid_contacts)}] Processing contact: {email} ({full_name})", end="... ")

        try:
            # Try to create the contact
            create_payload = {
                "email": email,
                "attributes": attributes,
                "listIds": [list_id]
            }
            create_r = safe_request("POST", "https://api.brevo.com/v3/contacts", json=create_payload, headers=headers)
            
            if create_r.status_code == 201:
                print("✅ created and added to list")
            else:
                # If duplicate or conflict, update attributes and explicitly add to list
                encoded_email = urllib.parse.quote(email)
                update_url = f"https://api.brevo.com/v3/contacts/{encoded_email}"
                update_payload = {
                    "attributes": attributes
                }
                update_r = safe_request("PUT", update_url, json=update_payload, headers=headers)
                
                if update_r.status_code in (200, 204):
                    # Explicitly add to list
                    add_url = f"https://api.brevo.com/v3/contacts/lists/{list_id}/contacts/add"
                    add_payload = {"emails": [email]}
                    add_r = safe_request("POST", add_url, json=add_payload, headers=headers)
                    if add_r.status_code in (200, 201):
                        print("✅ updated and added to list")
                    else:
                        print(f"⚠️ updated but failed to add to list ({add_r.status_code})")
                else:
                    print(f"❌ failed to create/update ({create_r.status_code} / {update_r.status_code})")

        except Exception as e:
            print(f"❌ exception: {e}")

    print("\n   📊 Brevo import finished.")
