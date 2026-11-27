
from sqlalchemy import select, func

from job_intelligence.database.connection import SessionLocal
from job_intelligence.database.models import Job, VacancySighting


def inspect_historical_data():

    db = SessionLocal()

    try:
        total_jobs = db.scalar(
            select(func.count(Job.id))
        )

        total_sightings = db.scalar(
            select(func.count(VacancySighting.id))
        )

        distinct_dates = db.execute(
            select(
                func.date(VacancySighting.seen_at)
            ).distinct()
        ).scalars().all()

        salary_jobs = db.scalar(
            select(func.count(Job.id)).where(
                (Job.salary_min.is_not(None)) |
                (Job.salary_max.is_not(None))
            )
        )

        print("\nHISTORICAL DATA INSPECTION")
        print("=" * 45)

        print("Total vacancies:", total_jobs)
        print("Total sightings:", total_sightings)
        print("Distinct sighting dates:", len(distinct_dates))
        print("Jobs with salary data:", salary_jobs)

        print("\nSIGHTING DATES")

        for date in sorted(distinct_dates):
            print(date)

        if distinct_dates:
            print("\nOldest sighting:", min(distinct_dates))
            print("Latest sighting:", max(distinct_dates))

        print("\nInspection completed!")

    finally:
        db.close()


if __name__ == "__main__":
    inspect_historical_data()
