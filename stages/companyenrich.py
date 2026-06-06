import os
from dotenv import load_dotenv
from stages.utils import safe_request

load_dotenv()

COMPANYENRICH_API_KEY = os.getenv("COMPANYENRICH_API_KEY")

def get_similar_companies(seed_domain: str, limit: int = 5) -> list:
    """
    Find similar companies to the seed_domain using CompanyEnrich.
    Returns a list of domains.
    """
    if not COMPANYENRICH_API_KEY:
        print("   ⚠️ COMPANYENRICH_API_KEY is not set in the environment variables")
        return []
        
    print(f"\n🔍 Stage 1: CompanyEnrich — Finding similar companies to: {seed_domain}")
    
    url = "https://api.companyenrich.com/companies/similar"
    headers = {
        "Authorization": f"Bearer {COMPANYENRICH_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "domains": [seed_domain],
        "page": 1,
        "pageSize": limit
    }
    
    try:
        response = safe_request("POST", url, json=payload, headers=headers)
        data = response.json()
        
        if response.status_code == 200:
            items = data.get("items", [])
            domains = [item.get("domain") for item in items if item.get("domain")]
            print(f"   ✅ Found {len(domains)} similar companies:")
            for d in domains:
                print(f"     - {d}")
            return domains
        else:
            error_msg = data.get("detail", data.get("title", response.text))
            print(f"   ❌ CompanyEnrich API error: {response.status_code} - {error_msg}")
            return []
    except Exception as e:
        print(f"   ❌ Exception during similar companies lookup: {e}")
        return []
