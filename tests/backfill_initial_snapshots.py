
from sqlalchemy import select

from job_intelligence.database.connection import SessionLocal

from job_intelligence.database.models import (
    Job,
    VacancySnapshot
)


def backfill_initial_snapshots():

    db = SessionLocal()

    try:

        jobs = db.scalars(
            select(Job).order_by(Job.id)
        ).all()

        existing_snapshots = db.scalars(
            select(VacancySnapshot)
        ).all()

        existing_keys = {
            (snapshot.job_id, snapshot.observed_at.date())
            for snapshot in existing_snapshots
        }

        created = 0
        skipped = 0

        for job in jobs:

            if not job.first_seen_at:
                skipped += 1
                continue

            snapshot_date = job.first_seen_at.date()

            key = (job.id, snapshot_date)

            if key in existing_keys:
                skipped += 1
                continue

            snapshot = VacancySnapshot(
                job_id=job.id,
                observed_at=job.first_seen_at,
                salary_min=job.salary_min,
                salary_max=job.salary_max,
                salary_currency=job.salary_currency,
                salary_period=job.salary_period,
                content_hash=job.content_hash
            )

            db.add(snapshot)

            existing_keys.add(key)
            created += 1

        db.commit()

        print("\nINITIAL SNAPSHOT BACKFILL")
        print("=" * 45)

        print("Original vacancies:", len(jobs))
        print("Snapshots created:", created)
        print("Records skipped:", skipped)

        print("\nSnapshot backfill completed!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    backfill_initial_snapshots()
