import argparse
from stages.companyenrich import get_similar_companies
from stages.prospeo import get_decision_makers, get_verified_emails
from stages.brevo import upload_contacts_to_brevo, send_outreach_emails


def run_outreach_pipeline(seed_domain: str, limit_lookalikes: int = 3, list_name: str = "Outreach Pipeline Leads"):
    print("🚀 Starting Outreach Enrichment Pipeline...")
    print(f"Seed Company Domain: {seed_domain}")
    print(f"Lookalike Limit:     {limit_lookalikes}")
    print(f"Target Brevo List:   {list_name}")
    print("=" * 60)

    # --- Stage 1: Find Similar Companies ---
    similar_domains = get_similar_companies(seed_domain, limit=limit_lookalikes)
    if not similar_domains:
        print("⚠️ No similar companies found. Stopping pipeline.")
        return

    # --- Stage 2: Prospeo — Find Decision Makers ---
    print("\n🔍 Stage 2: Prospeo — Fetching decision makers...")
    all_domains = [seed_domain] + similar_domains
    contacts = get_decision_makers(all_domains)
    print(f"\n✅ Found {len(contacts)} total decision makers.")

    if not contacts:
        print("⚠️ No decision makers found. Stopping pipeline.")
        return

    # --- Stage 3: Prospeo Enrich — Get Verified Emails ---
    enriched_contacts = get_verified_emails(contacts)

    # --- Safety Checkpoint ---
    contacts_with_email = [c for c in enriched_contacts if c.get("email")]

    if not contacts_with_email:
        print("\n⚠️ No contacts with verified emails found. Nothing to send.")
        return

    print(f"\n{'=' * 60}")
    print(f"⚠️  SAFETY CHECK — About to send emails to {len(contacts_with_email)} contacts:")
    print(f"{'=' * 60}")
    for c in contacts_with_email:
        print(f"   - {c.get('email')} | {c.get('name')} | {c.get('company')}")
    print(f"{'=' * 60}")

    confirm = input("\nProceed and send emails? [y/N]: ").strip().lower()
    if confirm != "y":
        print("❌ Aborted by user. No emails sent.")
        return

    # --- Stage 4: Brevo — Upload Contacts & Send Emails ---
    upload_contacts_to_brevo(contacts_with_email, list_name=list_name)
    send_outreach_emails(contacts_with_email)

    print("\n🎉 Outreach pipeline run complete!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Outreach B2B Pipeline Orchestrator")
    parser.add_argument(
        "--seed",
        type=str,
        default="stripe.com",
        help="Seed company domain (default: stripe.com)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Max lookalike companies to find (default: 3)"
    )
    parser.add_argument(
        "--list",
        type=str,
        default="Outreach Pipeline Leads",
        help="Target Brevo contact list name"
    )

    args = parser.parse_args()
    run_outreach_pipeline(
        seed_domain=args.seed,
        limit_lookalikes=args.limit,
        list_name=args.list
    )