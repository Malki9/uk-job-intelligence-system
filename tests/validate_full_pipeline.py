
from sqlalchemy import select, func

from job_intelligence.database.connection import SessionLocal

from job_intelligence.database.models import (
    Job,
    JobAnalysis,
    VacancySnapshot,
    Skill,
    JobAnalysisSkill,
    Employer
)


def validate_pipeline():

    db = SessionLocal()

    try:

        total_jobs = db.scalar(
            select(func.count(Job.id))
        ) or 0

        total_analyses = db.scalar(
            select(func.count(JobAnalysis.id))
        ) or 0

        analysed_jobs = db.scalar(
            select(
                func.count(
                    func.distinct(JobAnalysis.job_id)
                )
            )
        ) or 0

        pending = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "pending"
            )
        ) or 0

        failed = db.scalar(
            select(func.count(Job.id)).where(
                Job.processing_status == "failed"
            )
        ) or 0

        missing_analysis = db.scalar(
            select(func.count(Job.id)).where(
                ~Job.id.in_(
                    select(JobAnalysis.job_id)
                )
            )
        ) or 0

        snapshots = db.scalar(
            select(func.count(VacancySnapshot.id))
        ) or 0

        skills = db.scalar(
            select(func.count(Skill.id))
        ) or 0

        relationships = db.scalar(
            select(func.count(JobAnalysisSkill.id))
        ) or 0

        employers = db.scalar(
            select(func.count(Employer.id))
        ) or 0

        print("\nFINAL PIPELINE DATABASE VALIDATION")
        print("=" * 50)

        print("Total jobs:", total_jobs)
        print("Total analyses:", total_analyses)
        print("Distinct analysed jobs:", analysed_jobs)
        print("Missing analyses:", missing_analysis)
        print("Pending jobs:", pending)
        print("Failed jobs:", failed)
        print("Historical snapshots:", snapshots)
        print("Unique skills:", skills)
        print("Skill relationships:", relationships)
        print("Employers:", employers)

        print("\nVALIDATION STATUS")

        checks = {
            "All jobs have been analysed": missing_analysis == 0,
            "No pending vacancies": pending == 0,
            "No failed vacancies": failed == 0,
            "Analysis coverage": analysed_jobs == total_jobs
        }

        for name, passed in checks.items():
            print(
                f"{name}: "
                f"{'PASSED' if passed else 'FAILED'}"
            )

        if not all(checks.values()):
            print("\nPipeline requires further processing.")

        else:
            print("\nALL DATABASE VALIDATIONS PASSED!")

    finally:
        db.close()


if __name__ == "__main__":
    validate_pipeline()
