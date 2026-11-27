
from sqlalchemy import select, func

from job_intelligence.database.connection import SessionLocal
from job_intelligence.database.models import Job

from job_intelligence.processor.job_analysis_processor import (
    JobAnalysisProcessor
)


def test_failed_job_recovery():

    print("\nStarting failed-job recovery test...")

    db = SessionLocal()

    try:

        processor = JobAnalysisProcessor(db)

        failed_before = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "failed"
            )
        )

        print("Failed vacancies before recovery:", failed_before)

        results = processor.recover_failed_jobs(limit=5)

        failed_after = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "failed"
            )
        )

        print("\nRECOVERY SUMMARY")
        print("=" * 40)

        print("Recovered:", results["recovered"])
        print("Processed:", results["processed"])
        print("Failed:", results["failed"])
        print("Failed vacancies remaining:", failed_after)

        print("\nRecovery test completed!")

    finally:
        db.close()


if __name__ == "__main__":
    test_failed_job_recovery()
