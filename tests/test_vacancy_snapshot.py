
from datetime import datetime, timezone

from sqlalchemy import select, func

from job_intelligence.database.connection import SessionLocal
from job_intelligence.database.models import Job, VacancySnapshot
from job_intelligence.database.repository import JobRepository


def test_vacancy_snapshot():

    print("\nStarting vacancy snapshot test...")

    db = SessionLocal()

    try:
        repository = JobRepository(db)

        job = db.scalar(
            select(Job).order_by(Job.id).limit(1)
        )

        if not job:
            raise RuntimeError("No vacancies available for testing.")

        now = datetime.now(timezone.utc)

        # First snapshot
        first_item = {
            "salary_min": 40000,
            "salary_max": 50000,
            "salary_currency": "GBP",
            "salary_period": "annual",
            "content_hash": job.content_hash
        }

        first_status = repository.save_daily_snapshot(
            job, first_item, now
        )

        db.flush()

        # Second collection on the same day
        second_item = {
            "salary_min": 45000,
            "salary_max": 55000,
            "salary_currency": "GBP",
            "salary_period": "annual",
            "content_hash": job.content_hash
        }

        second_status = repository.save_daily_snapshot(
            job, second_item, now
        )

        db.flush()

        # Verify only one snapshot exists for this job today
        count = db.scalar(
            select(func.count(VacancySnapshot.id)).where(
                VacancySnapshot.job_id == job.id,
                func.date(VacancySnapshot.observed_at)
                == now.date().isoformat()
            )
        )

        snapshot = db.scalar(
            select(VacancySnapshot).where(
                VacancySnapshot.job_id == job.id,
                func.date(VacancySnapshot.observed_at)
                == now.date().isoformat()
            )
        )

        assert count == 1
        assert snapshot.salary_min == 45000
        assert snapshot.salary_max == 55000

        print("First snapshot:", first_status)
        print("Second snapshot:", second_status)
        print("Snapshots for today:", count)
        print("Updated minimum salary:", snapshot.salary_min)
        print("Updated maximum salary:", snapshot.salary_max)

        print("\nVacancy snapshot test PASSED!")

    finally:
        # Undo test changes so the real database is preserved
        db.rollback()
        db.close()


if __name__ == "__main__":
    test_vacancy_snapshot()
