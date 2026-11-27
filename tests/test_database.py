
from job_intelligence.database.connection import (
    Base,
    engine,
    SessionLocal
)

from job_intelligence.database.repository import JobRepository


def test_database():

    # Create database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        repository = JobRepository(db)

        # Test employer creation
        employer = repository.get_or_create_employer(
            "Test AI Technologies"
        )

        print("\nEmployer created:", employer.name)

        # Test job creation
        job_data = {
            "employer_id": employer.id,
            "title": "Graduate AI Engineer",
            "description": "Python, SQL, Machine Learning and NLP.",
            "location": "London",
            "country": "UK",
            "job_url": "https://example.com/test-graduate-ai-engineer"
        }

        job = repository.create_job(job_data)

        print("Job created:", job.title)

        # Test job retrieval
        retrieved_job = repository.get_job_by_url(
            job_data["job_url"]
        )

        assert retrieved_job is not None
        assert retrieved_job.title == "Graduate AI Engineer"

        print("Job retrieval successful!")

        # Test employer retrieval
        retrieved_employer = repository.get_or_create_employer(
            "Test AI Technologies"
        )

        assert retrieved_employer.id == employer.id

        print("Employer duplicate check successful!")

        print("\nAll database tests passed!")

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    test_database()
