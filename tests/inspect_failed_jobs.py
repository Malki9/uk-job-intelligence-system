from sqlalchemy import select

from job_intelligence.database.connection import SessionLocal
from job_intelligence.database.models import Job


def inspect_failed_jobs():

    db = SessionLocal()

    try:

        failed_jobs = db.scalars(
            select(Job)
            .where(Job.processing_status == "failed")
            .order_by(Job.id)
        ).all()

        print("\nFAILED VACANCY DETAILS")
        print("=" * 60)

        for job in failed_jobs:

            print(f"\nJob ID: {job.id}")
            print(f"Title: {job.title}")
            print(f"Employer ID: {job.employer_id}")
            print(f"Content hash: {job.content_hash}")

        print("\nTotal failed vacancies:", len(failed_jobs))

    finally:
        db.close()


if __name__ == "__main__":
    inspect_failed_jobs()