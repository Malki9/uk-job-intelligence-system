
import os
import requests
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

if not APP_ID or not APP_KEY:
    raise ValueError("Adzuna API credentials missing from .env")

URL = "https://api.adzuna.com/v1/api/jobs/gb/search/1"

params = {
    "app_id": APP_ID,
    "app_key": APP_KEY,
    "results_per_page": 5,
    "what": "graduate AI engineer",
    "content-type": "application/json"
}

try:
    response = requests.get(
        URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    print("\nAdzuna API connection successful!")
    print("Total matching vacancies:", data.get("count", 0))

    print("\nRetrieved vacancies:")

    for job in data.get("results", []):
        print("----------------------------")
        print("Title:", job.get("title"))
        print(
            "Company:",
            job.get("company", {}).get("display_name")
        )
        print(
            "Location:",
            job.get("location", {}).get("display_name")
        )

except requests.exceptions.RequestException as error:
    print("Adzuna API connection failed:", error)
