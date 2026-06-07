import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("MIMO_API_KEY")
base_url = os.getenv("MIMO_BASE_URL", "").rstrip("/")

url = f"{base_url}/models"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}

resp = requests.get(url, headers=headers, timeout=20)

print("STATUS:", resp.status_code)
print("RAW RESPONSE:")
print(resp.text)

try:
    data = resp.json()
    print("\nMODEL IDS:")
    for item in data.get("data", []):
        print("-", item.get("id"))
except Exception:
    pass