
from job_intelligence.database.connection import SessionLocal

from job_intelligence.processor.job_analysis_processor import (
    JobAnalysisProcessor
)

from job_intelligence.database.models import (
    Job,
    JobAnalysis,
    JobAnalysisSkill,
    Skill
)

from sqlalchemy import select, func


def test_batch_processing():

    print("\nStarting Gemini batch processing test...")

    db = SessionLocal()

    try:

        processor = JobAnalysisProcessor(db)

        # Process the next 5 pending vacancies
        results = processor.process_pending_jobs(limit=5)

        print("\nBATCH PROCESSING RESULTS")
        print("=" * 40)

        print("Total vacancies:", results["total"])
        print("Successfully processed:", results["processed"])
        print("Already processed:", results["already_processed"])
        print("Failed:", results["failed"])

        # Database verification
        total_analyses = db.scalar(
            select(func.count(JobAnalysis.id))
        )

        total_skills = db.scalar(
            select(func.count(Skill.id))
        )

        total_skill_links = db.scalar(
            select(func.count(JobAnalysisSkill.id))
        )

        total_pending = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "pending"
            )
        )

        total_failed = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "failed"
            )
        )

        print("\nDATABASE SUMMARY")
        print("=" * 40)

        print("Total analyses:", total_analyses)
        print("Unique skills:", total_skills)
        print("Skill relationships:", total_skill_links)
        print("Pending vacancies:", total_pending)
        print("Failed vacancies:", total_failed)

        print("\nBatch processing test completed!")

        assert results["total"] <= 5
        assert results["failed"] == 0

    finally:
        db.close()


if __name__ == "__main__":
    test_batch_processing()
