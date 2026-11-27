
from job_intelligence.collector.adzuna_collector import (
    AdzunaCollector
)

from job_intelligence.database.connection import (
    Base,
    engine,
    SessionLocal
)

from job_intelligence.database.repository import JobRepository


def test_adzuna_database():

    print("\nStarting Adzuna database integration test...")

    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    # Collect vacancies
    collector = AdzunaCollector()

    jobs = collector.collect_jobs(
        pages_per_term=1,
        results_per_page=10
    )

    db = SessionLocal()

    try:

        repository = JobRepository(db)

        # Save vacancies
        result = repository.save_collected_jobs(jobs)

        repository.commit()

        print("\nDATABASE STORAGE RESULTS")
        print("------------------------------")
        print("Total processed:", result["total_processed"])
        print("New vacancies:", result["inserted"])
        print("Updated vacancies:", result["updated"])
        print("Source:", result["source"])

        # Verify stored records
        stored_jobs = repository.get_all_jobs()

        print("\nTotal jobs in database:", len(stored_jobs))

        assert len(stored_jobs) >= result["inserted"]

        print("\nAdzuna database integration successful!")

    except Exception:
        repository.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_adzuna_database()
