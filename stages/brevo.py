import os
import time
import urllib.parse
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

BREVO_API_KEY = os.getenv("BREVO_API_KEY")
SENDER_NAME = os.getenv("SENDER_NAME", "Achal Raj")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "hi@achalraj.me")


def _ensure_company_attribute(headers: dict):
    """
    Ensure the custom attribute 'COMPANY' exists in Brevo.
    """
    try:
        r = safe_request("GET", "https://api.brevo.com/v3/contacts/attributes", headers=headers)
        if r.status_code == 200:
            data = r.json()
            normal_attrs = data.get("normal_attributes", [])
            existing_names = {attr.get("name", "").upper() for attr in normal_attrs}

            if "COMPANY" not in existing_names:
                print("   🛠️ Custom attribute 'COMPANY' not found. Creating it...")
                create_url = "https://api.brevo.com/v3/contacts/attributes/normal/COMPANY"
                create_r = safe_request("POST", create_url, json={"type": "text"}, headers=headers)
                if create_r.status_code in (200, 201, 204):
                    print("   ✅ Custom attribute 'COMPANY' created successfully")
                else:
                    print(f"   ⚠️ Could not create 'COMPANY' attribute: {create_r.text}")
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

        print(f"   🛠️ List '{list_name}' not found. Creating it...")
        payload = {"name": list_name, "folderId": 1}
        create_r = safe_request(
            "POST",
            "https://api.brevo.com/v3/contacts/lists",
            json=payload,
            headers=headers
        )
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
    Uploads contacts with verified emails to Brevo CRM.
    """
    if not BREVO_API_KEY:
        print("   ⚠️ BREVO_API_KEY is not set. Skipping Brevo import.")
        return

    valid_contacts = [c for c in contacts if c.get("email")]
    if not valid_contacts:
        print("\n📤 Stage 4: Brevo — No contacts with emails to upload.")
        return

    print(f"\n📤 Stage 4: Brevo — Uploading {len(valid_contacts)} contacts to list '{list_name}'")

    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json"
    }

    _ensure_company_attribute(headers)

    try:
        list_id = _ensure_list(headers, list_name)
    except Exception as e:
        print(f"   ❌ Aborting Brevo upload due to list error: {e}")
        return

    for i, contact in enumerate(valid_contacts, 1):
        email = contact.get("email").strip()
        full_name = contact.get("name", "")
        parts = full_name.strip().split(maxsplit=1) if full_name else ["", ""]
        first_name = parts[0]
        last_name = parts[1] if len(parts) == 2 else ""

        attributes = {
            "FIRSTNAME": first_name,
            "LASTNAME": last_name,
            "JOB_TITLE": contact.get("title", ""),
            "COMPANY": contact.get("company", ""),
            "LINKEDIN": contact.get("linkedin_url", "")
        }

        print(f"   👤 [{i}/{len(valid_contacts)}] {email} ({full_name})", end="... ")

        try:
            create_r = safe_request(
                "POST",
                "https://api.brevo.com/v3/contacts",
                json={"email": email, "attributes": attributes, "listIds": [list_id]},
                headers=headers
            )

            if create_r.status_code == 201:
                print("✅ created")
            else:
                encoded_email = urllib.parse.quote(email)
                update_r = safe_request(
                    "PUT",
                    f"https://api.brevo.com/v3/contacts/{encoded_email}",
                    json={"attributes": attributes},
                    headers=headers
                )
                if update_r.status_code in (200, 204):
                    add_r = safe_request(
                        "POST",
                        f"https://api.brevo.com/v3/contacts/lists/{list_id}/contacts/add",
                        json={"emails": [email]},
                        headers=headers
                    )
                    print("✅ updated" if add_r.status_code in (200, 201) else "⚠️ updated but list add failed")
                else:
                    print(f"❌ failed ({create_r.status_code})")
        except Exception as e:
            print(f"❌ exception: {e}")

    print("\n   📊 Brevo contact upload finished.")


def send_outreach_emails(contacts: list) -> None:
    """
    Sends a personalized outreach email to each contact via Brevo.
    """
    if not BREVO_API_KEY:
        print("   ⚠️ BREVO_API_KEY is not set. Skipping email sending.")
        return

    if not contacts:
        print("   ⚠️ No contacts to email.")
        return

    headers = {
        "api-key": BREVO_API_KEY,
        "Content-Type": "application/json"
    }

    print(f"\n📨 Sending outreach emails to {len(contacts)} contacts...")

    sent = 0
    failed = 0

    for i, contact in enumerate(contacts, 1):
        email = contact.get("email")
        full_name = contact.get("name", "there")
        first_name = full_name.split()[0] if full_name else "there"
        company = contact.get("company", "your company")
        title = contact.get("title", "")

        payload = {
            "sender": {
                "name": SENDER_NAME,
                "email": SENDER_EMAIL
            },
            "to": [{"email": email, "name": full_name}],
            "subject": f"Quick question, {first_name}",
            "htmlContent": f"""
                <p>Hi {first_name},</p>

                <p>I came across {company} and was impressed by what you're building
                {"as " + title if title else ""}.</p>

                <p>We help B2B companies automate their outreach pipelines —
                so your team spends less time on manual prospecting and more time closing.</p>

                <p>Would you be open to a quick 15-minute call this week to see if there's a fit?
                No pitch, just a conversation.</p>

                <p>Best,<br>
                <strong>{SENDER_NAME}</strong><br>
                {SENDER_EMAIL}</p>
            """
        }

        print(f"   📧 [{i}/{len(contacts)}] Sending to {email}...", end=" ")

        try:
            r = safe_request(
                "POST",
                "https://api.brevo.com/v3/smtp/email",
                json=payload,
                headers=headers
            )
            if r.status_code == 201:
                print("✅ sent")
                sent += 1
            else:
                print(f"❌ failed ({r.status_code}): {r.text}")
                failed += 1
        except Exception as e:
            print(f"❌ exception: {e}")
            failed += 1

        time.sleep(0.5)

    print(f"\n   📊 Email results: {sent} sent, {failed} failed.")