
import os
import hashlib
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv


load_dotenv()


class AdzunaCollector:

    BASE_URL = "https://api.adzuna.com/v1/api/jobs/gb/search"

    # Six approved job categories
    DEFAULT_SEARCH_TERMS = [
        "AI Engineer",
        "Machine Learning Engineer",
        "Data Scientist",
        "Generative AI Engineer",
        "LLM Engineer",
        "AI Automation Engineer"
    ]

    def __init__(self):

        self.app_id = os.getenv("ADZUNA_APP_ID")
        self.app_key = os.getenv("ADZUNA_APP_KEY")

        if not self.app_id or not self.app_key:
            raise ValueError(
                "Adzuna API credentials missing from .env"
            )

        self.session = requests.Session()

    # ---------------------------------------
    # DATE CONVERSION
    # ---------------------------------------

    @staticmethod
    def parse_date(date_value):

        if not date_value:
            return None

        try:
            parsed = datetime.fromisoformat(
                date_value.replace("Z", "+00:00")
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)

            return parsed

        except (ValueError, AttributeError):
            return None

    # ---------------------------------------
    # CONTENT HASH
    # ---------------------------------------

    @staticmethod
    def generate_content_hash(title, description, company):

        content = f"{title}|{description}|{company}"

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    # ---------------------------------------
    # STANDARDISE ADZUNA RESPONSE
    # ---------------------------------------

    def standardise_job(self, job):

        company = job.get("company") or {}
        location = job.get("location") or {}
        category = job.get("category") or {}

        title = job.get("title") or ""
        description = job.get("description") or ""

        company_name = company.get("display_name")

        salary_min = job.get("salary_min")
        salary_max = job.get("salary_max")

        salary_currency = (
            "GBP"
            if salary_min is not None or salary_max is not None
            else None
        )

        contract_type = job.get("contract_type")
        contract_time = job.get("contract_time")

        employment_values = [
            value for value in [contract_type, contract_time]
            if value
        ]

        employment_type = (
            ", ".join(employment_values)
            if employment_values
            else None
        )

        job_url = (
            job.get("redirect_url")
            or job.get("url")
        )

        if not job_url:
            return None

        return {
            "title": title,
            "description": description,
            "location": location.get("display_name"),
            "country": "UK",
            "work_type": None,
            "employment_type": employment_type,
            "salary_min": salary_min,
            "salary_max": salary_max,
            "salary_currency": salary_currency,
            "salary_period": None,
            "job_url": job_url,
            "published_at": self.parse_date(
                job.get("created")
            ),
            "content_hash": self.generate_content_hash(
                title,
                description,
                company_name
            ),
            "processing_status": "pending",

            # Additional metadata for database integration
            "employer_name": company_name,
            "adzuna_id": job.get("id"),
            "category_name": category.get("label")
        }

    # ---------------------------------------
    # SEARCH ADZUNA JOBS
    # ---------------------------------------

    def search_jobs(
        self,
        search_term,
        page=1,
        results_per_page=20,
        location=None,
        max_days_old=None
    ):

        url = f"{self.BASE_URL}/{page}"

        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": results_per_page,
            "what": search_term,
            "content-type": "application/json"
        }

        if location:
            params["where"] = location

        if max_days_old:
            params["max_days_old"] = max_days_old

        response = self.session.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return data

    # ---------------------------------------
    # COLLECT JOBS WITH PAGINATION
    # ---------------------------------------

    def collect_jobs(
        self,
        search_terms=None,
        pages_per_term=1,
        results_per_page=20
    ):

        if search_terms is None:
            search_terms = self.DEFAULT_SEARCH_TERMS

        collected_jobs = {}

        for term in search_terms:

            print(f"\nSearching Adzuna: {term}")

            for page in range(1, pages_per_term + 1):

                data = self.search_jobs(
                    search_term=term,
                    page=page,
                    results_per_page=results_per_page
                )

                results = data.get("results", [])

                print(
                    f"Page {page}: "
                    f"{len(results)} vacancies retrieved"
                )

                if not results:
                    break

                for job in results:

                    standardised = self.standardise_job(job)

                    if standardised:

                        # Deduplicate across search terms
                        job_key = standardised["job_url"]

                        collected_jobs[job_key] = standardised

        jobs = list(collected_jobs.values())

        print("\n================================")
        print("ADZUNA COLLECTION COMPLETED")
        print("Unique vacancies:", len(jobs))
        print("================================")

        return jobs
