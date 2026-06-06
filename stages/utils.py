import time
import requests

def safe_request(method: str, url: str, retries: int = 3, backoff: float = 1.0, **kwargs) -> requests.Response:
    """
    Makes an HTTP request with automatic retries for rate limits (429),
    server errors (5xx), and connection timeouts/errors.
    """
    for attempt in range(1, retries + 1):
        try:
            response = requests.request(method, url, **kwargs)
            
            # Rate limiting (429)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                sleep_time = int(retry_after) if (retry_after and retry_after.isdigit()) else (backoff * (2 ** (attempt - 1)))
                print(f"   ⚠️ Rate limited (429). Retrying in {sleep_time}s... (Attempt {attempt}/{retries})")
                time.sleep(sleep_time)
                continue
            
            # Transient server errors
            if response.status_code in (500, 502, 503, 504):
                sleep_time = backoff * (2 ** (attempt - 1))
                print(f"   ⚠️ Server error ({response.status_code}). Retrying in {sleep_time}s... (Attempt {attempt}/{retries})")
                time.sleep(sleep_time)
                continue
                
            return response
            
        except requests.exceptions.RequestException as e:
            if attempt == retries:
                raise
            sleep_time = backoff * (2 ** (attempt - 1))
            print(f"   ⚠️ Connection error: {e}. Retrying in {sleep_time}s... (Attempt {attempt}/{retries})")
            time.sleep(sleep_time)
            
    # Exhausted retries, return the last response received
    return response
