
from job_intelligence.collector.adzuna_collector import (
    AdzunaCollector
)


def test_all_categories():

    collector = AdzunaCollector()

    jobs = collector.collect_jobs(
        search_terms=collector.DEFAULT_SEARCH_TERMS,
        pages_per_term=1,
        results_per_page=10
    )

    print("\n\nCATEGORY COLLECTION SUMMARY")

    for term in collector.DEFAULT_SEARCH_TERMS:

        matching = [
            job for job in jobs
            if term.lower().split()[0] in job["title"].lower()
        ]

        print(f"{term}: {len(matching)} title matches")

    print("\nTotal unique vacancies:", len(jobs))

    print("\nAll vacancies retrieved:", len(jobs) >= 0)


if __name__ == "__main__":
    test_all_categories()
