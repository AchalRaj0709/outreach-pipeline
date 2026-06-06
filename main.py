import argparse
from stages.companyenrich import get_similar_companies
from stages.prospeo import get_decision_makers
from stages.eazyreach import get_verified_emails
from stages.brevo import upload_contacts_to_brevo

def run_outreach_pipeline(seed_domain: str, limit_lookalikes: int = 3, list_name: str = "Outreach Pipeline Leads"):
    print("🚀 Starting Outreach Enrichment Pipeline...")
    print(f"Seed Company Domain: {seed_domain}")
    print(f"Lookalike Limit:     {limit_lookalikes}")
    print(f"Target Brevo List:   {list_name}")
    print("=" * 60)

    # --- Stage 1: CompanyEnrich Similar Companies ---
    similar_domains = get_similar_companies(seed_domain, limit=limit_lookalikes)
    if not similar_domains:
        print("⚠️ No similar companies found. Stopping pipeline.")
        return

    # --- Stage 2: Prospeo Decision Makers ---
    print("\n🔍 Stage 2: Prospeo — Fetching decision makers...")
    # We include the seed domain as well to enrich the seed company's leads too
    all_domains = [seed_domain] + similar_domains
    contacts = get_decision_makers(all_domains)
    print(f"\n✅ Found {len(contacts)} total decision makers.")

    # --- Stage 3: Eazyreach Verified Emails ---
    # This will search LinkedIn profiles of contacts and get verified emails
    enriched_contacts = get_verified_emails(contacts)

    # --- Stage 4: Brevo CRM Ingestion ---
    # This will upload contacts who have verified emails to Brevo
    upload_contacts_to_brevo(enriched_contacts, list_name=list_name)

    print("\n🎉 Outreach pipeline run complete!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Outreach B2B Pipeline Orchestrator")
    parser.add_argument(
        "--seed",
        type=str,
        default="stripe.com",
        help="Seed company domain to search lookalikes for (default: stripe.com)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Maximum number of lookalike companies to find (default: 3)"
    )
    parser.add_argument(
        "--list",
        type=str,
        default="Outreach Pipeline Leads",
        help="Target Brevo contact list name (default: Outreach Pipeline Leads)"
    )

    args = parser.parse_args()

    run_outreach_pipeline(
        seed_domain=args.seed,
        limit_lookalikes=args.limit,
        list_name=args.list
    )