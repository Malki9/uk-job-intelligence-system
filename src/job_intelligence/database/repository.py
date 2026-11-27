
from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from .models import (
    Employer,
    Job,
    JobSource,
    VacancySighting,
    VacancySnapshot
)
from sqlalchemy import select, func


class JobRepository:

    def __init__(self, db: Session):
        self.db = db

    # --------------------------------
    # EMPLOYER OPERATIONS
    # --------------------------------

    def get_or_create_employer(self, name: str):

        normalized_name = name.strip().lower()

        employer = self.db.scalar(
            select(Employer).where(
                Employer.normalized_name == normalized_name
            )
        )

        if employer:
            return employer

        employer = Employer(
            name=name.strip(),
            normalized_name=normalized_name
        )

        self.db.add(employer)
        self.db.flush()

        return employer

    # --------------------------------
    # JOB OPERATIONS
    # --------------------------------

    def get_job_by_url(self, job_url: str):

        return self.db.scalar(
            select(Job).where(Job.job_url == job_url)
        )

    def create_job(self, job_data: dict):

        job = Job(**job_data)

        self.db.add(job)
        self.db.flush()

        return job

    def get_all_jobs(self):

        return self.db.scalars(
            select(Job).order_by(Job.id.desc())
        ).all()

    def get_job_by_id(self, job_id: int):

        return self.db.get(Job, job_id)

    # --------------------------------
    # JOB SOURCE OPERATIONS
    # --------------------------------

    def get_or_create_source(
        self,
        source_name: str,
        source_type: str,
        source_url: str | None = None
    ):

        source = self.db.scalar(
            select(JobSource).where(
                JobSource.source_name == source_name
            )
        )

        if source:
            return source

        source = JobSource(
            source_name=source_name,
            source_type=source_type,
            source_url=source_url,
            is_active=True
        )

        self.db.add(source)
        self.db.flush()

        return source
    
    # --------------------------------
    # SAVE COLLECTED ADZUNA JOBS
    # --------------------------------


    # --------------------------------
    # HISTORICAL SNAPSHOT OPERATIONS
    # --------------------------------

    def save_daily_snapshot(self, job, item, now):

        today = now.date().isoformat()

        # Find an existing snapshot for this vacancy today
        existing_snapshot = self.db.scalar(
            select(VacancySnapshot)
            .where(
                VacancySnapshot.job_id == job.id,
                func.date(VacancySnapshot.observed_at) == today
            )
            .order_by(VacancySnapshot.observed_at.desc())
            .limit(1)
        )

        snapshot_data = {
            "salary_min": item.get("salary_min"),
            "salary_max": item.get("salary_max"),
            "salary_currency": item.get("salary_currency"),
            "salary_period": item.get("salary_period"),
            "content_hash": item.get("content_hash")
        }

        if existing_snapshot:

            # Update today's snapshot instead of duplicating it
            for field, value in snapshot_data.items():
                setattr(existing_snapshot, field, value)

            existing_snapshot.observed_at = now

            return "updated"

        # Create a new historical snapshot
        snapshot = VacancySnapshot(
            job_id=job.id,
            observed_at=now,
            **snapshot_data
        )

        self.db.add(snapshot)

        return "created"

    
    # --------------------------------
    # SAVE COLLECTED ADZUNA JOBS
    # --------------------------------

    def save_collected_jobs(
        self,
        collected_jobs: list[dict],
        source_name: str = "Adzuna"
    ):

        source = self.db.scalar(
            select(JobSource).where(
                JobSource.source_name == source_name
            )
        )

        if not source:
            raise ValueError(
                f"Job source '{source_name}' is not registered."
            )

        inserted = 0
        updated = 0
        snapshots_created = 0
        snapshots_updated = 0

        now = datetime.now(timezone.utc)

        for item in collected_jobs:

            employer_name = item.get("employer_name")

            employer = None

            if employer_name:
                employer = self.get_or_create_employer(
                    employer_name
                )

            job_url = item["job_url"]

            existing_job = self.get_job_by_url(job_url)

            job_fields = {
                "title": item["title"],
                "description": item["description"],
                "location": item.get("location"),
                "country": item.get("country", "UK"),
                "work_type": item.get("work_type"),
                "employment_type": item.get("employment_type"),
                "salary_min": item.get("salary_min"),
                "salary_max": item.get("salary_max"),
                "salary_currency": item.get("salary_currency"),
                "salary_period": item.get("salary_period"),
                "published_at": item.get("published_at"),
                "content_hash": item.get("content_hash"),
                "employer_id": employer.id if employer else None,
                "source_id": source.id
            }

            
            if existing_job:

                content_changed = (
                    existing_job.content_hash
                    != item.get("content_hash")
                )

                # Always refresh the latest vacancy information,
                # including salary, location and employment type.
                for field, value in job_fields.items():
                    setattr(existing_job, field, value)

                if content_changed:
                    existing_job.processing_status = "pending"
                    updated += 1

                existing_job.last_seen_at = now

                job = existing_job


            else:

                job = Job(
                    **job_fields,
                    job_url=job_url,
                    first_seen_at=now,
                    last_seen_at=now,
                    processing_status="pending"
                )

                self.db.add(job)
                self.db.flush()

                inserted += 1

            # Record vacancy sighting
            sighting = VacancySighting(
                job_id=job.id,
                seen_at=now,
                content_hash=item.get("content_hash"),
                source_status="found"
            )

            self.db.add(sighting)

            # Save historical salary snapshot
            snapshot_status = self.save_daily_snapshot(
                job,
                item,
                now
            )

            if snapshot_status == "created":
                snapshots_created += 1
            else:
                snapshots_updated += 1

        self.db.flush()

        return {
            "total_processed": len(collected_jobs),
            "inserted": inserted,
            "updated": updated,
            "snapshots_created": snapshots_created,
            "snapshots_updated": snapshots_updated,
            "source": source_name
        }



    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()
