
import hashlib
import logging
import re
import time

from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from ..database.models import (
    Job,
    JobAnalysis,
    Skill,
    JobAnalysisSkill
)

from ..extractor.gemini_extractor import (
    extract_job_information,
    MODEL
)


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("job_intelligence.processor")
logger.setLevel(logging.INFO)

if not logger.handlers:

    file_handler = logging.FileHandler(
        LOG_DIR / "job_processing.log",
        encoding="utf-8"
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)


class JobAnalysisProcessor:

    # ======================================
    # CONFIGURATION
    # ======================================

    MAX_RETRIES = 3

    BASE_DELAY = 2

    # Target approximately 12 API requests per minute.
    MIN_REQUEST_INTERVAL = 5.0

    RETRYABLE_STATUS_CODES = (
        408, 429, 500, 502, 503, 504
    )

    # ======================================
    # INITIALISATION
    # ======================================

    def __init__(self, db: Session):

        self.db = db

        self._last_gemini_request_at = None

    # ======================================
    # REQUEST THROTTLING
    # ======================================

    def wait_for_request_slot(self):

        if self._last_gemini_request_at is not None:

            elapsed = (
                time.monotonic()
                - self._last_gemini_request_at
            )

            remaining = (
                self.MIN_REQUEST_INTERVAL - elapsed
            )

            if remaining > 0:

                time.sleep(remaining)

        self._last_gemini_request_at = time.monotonic()

    # ======================================
    # RETRY CONFIGURATION
    # ======================================

    @staticmethod
    def get_error_status_code(error):

        status_code = getattr(error, "code", None)

        if callable(status_code):

            try:
                status_code = status_code()
            except Exception:
                status_code = None

        if status_code is None:

            status_code = getattr(
                error,
                "status_code",
                None
            )

        try:
            return int(status_code)

        except (TypeError, ValueError):

            return None

    # ======================================
    # CHECK RETRYABLE ERRORS
    # ======================================

    @staticmethod
    def is_retryable_error(error):

        status_code = (
            JobAnalysisProcessor.get_error_status_code(
                error
            )
        )

        if status_code in (
            408, 429, 500, 502, 503, 504
        ):
            return True

        error_name = type(error).__name__.lower()

        error_message = str(error).lower()

        retryable_names = (
            "timeout",
            "connection",
            "connecterror",
            "resourceexhausted",
            "servererror",
            "serviceunavailable"
        )

        if any(
            name in error_name
            for name in retryable_names
        ):
            return True

        if isinstance(
            error,
            (TimeoutError, ConnectionError)
        ):
            return True

        retryable_messages = (
            "resource_exhausted",
            "rate limit",
            "quota exceeded",
            "429"
        )

        if any(
            message in error_message
            for message in retryable_messages
        ):
            return True

        return False

    # ======================================
    # DETERMINE RETRY DELAY
    # ======================================

    @staticmethod
    def get_retry_delay(error, attempt):

        # IMPORTANT:
        # Read the actual exception message.
        error_message = str(error)

        # Match Google's message:
        # "Please retry in 43.18s"

        match = re.search(
            r"retry\s+in\s+(\d+(?:\.\d+)?)\s*"
            r"(?:s|sec|seconds)",
            error_message,
            re.IGNORECASE
        )

        if match:

            # Add a one-second safety buffer.
            return float(match.group(1)) + 1

        status_code = (
            JobAnalysisProcessor.get_error_status_code(
                error
            )
        )

        # If Gemini returns HTTP 429 without
        # a specific retry time, wait 60 seconds.
        if status_code == 429:

            return 60

        if "resource_exhausted" in error_message.lower():

            return 60

        # Fallback exponential backoff:
        # 2, 4, 8 seconds.
        return (
            JobAnalysisProcessor.BASE_DELAY
            * (2 ** (attempt - 1))
        )

    # ======================================
    # GEMINI EXTRACTION WITH RETRY
    # ======================================

    def extract_with_retry(self, vacancy_text):

        for attempt in range(
            1,
            self.MAX_RETRIES + 1
        ):

            self.wait_for_request_slot()

            try:

                return extract_job_information(
                    vacancy_text
                )

            except Exception as error:

                retryable = self.is_retryable_error(
                    error
                )

                if (
                    not retryable
                    or attempt == self.MAX_RETRIES
                ):

                    logger.exception(
                        "Gemini extraction failed "
                        "after attempt %s.",
                        attempt
                    )

                    raise

                delay = self.get_retry_delay(
                    error,
                    attempt
                )

                logger.warning(
                    "Gemini request failed. "
                    "Attempt %s/%s. "
                    "Retrying in %.2f seconds. "
                    "Error: %s",
                    attempt,
                    self.MAX_RETRIES,
                    delay,
                    error
                )

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {delay:.2f} seconds..."
                )

                time.sleep(delay)

        raise RuntimeError(
            "Gemini extraction failed after all retries."
        )

    # ======================================
    # GET OR CREATE SKILL
    # ======================================

    def get_or_create_skill(self, skill_name):

        if not isinstance(skill_name, str):
            return None

        skill_name = skill_name.strip()

        if not skill_name:
            return None

        skill = self.db.scalar(
            select(Skill).where(
                func.lower(Skill.skill_name)
                == skill_name.lower()
            )
        )

        if skill:

            return skill

        skill = Skill(
            skill_name=skill_name
        )

        self.db.add(skill)
        self.db.flush()

        return skill

    # ======================================
    # PROCESS ONE VACANCY
    # ======================================

    def process_job(self, job):

        content_hash = job.content_hash

        if not content_hash:

            content_hash = hashlib.sha256(
                (job.description or "").encode("utf-8")
            ).hexdigest()

            job.content_hash = content_hash

        existing_analysis = self.db.scalar(
            select(JobAnalysis).where(
                JobAnalysis.job_id == job.id,
                JobAnalysis.content_hash == content_hash
            )
        )

        if existing_analysis:

            job.processing_status = "processed"

            return "already_processed"

        vacancy_text = (
            f"Job title: {job.title}\n\n"
            f"Job description:\n{job.description or ''}"
        )

        # Gemini extraction with retry protection
        extraction = self.extract_with_retry(
            vacancy_text
        )

        analysis = JobAnalysis(

            job_id=job.id,

            job_level=extraction.job_level,

            experience_years=extraction.experience_years,

            graduate_suitable=extraction.graduate_suitable,

            experience_level="unknown",

            is_relevant=None,

            analysis_summary=None,

            model_name=MODEL,

            prompt_version="v1",

            content_hash=content_hash
        )

        self.db.add(analysis)
        self.db.flush()

        # Store extracted technical skills
        for skill_name in (
            extraction.technical_skills or []
        ):

            skill = self.get_or_create_skill(
                skill_name
            )

            if skill is None:
                continue

            self.db.add(
                JobAnalysisSkill(
                    analysis_id=analysis.id,
                    skill_id=skill.id,
                    skill_type="required"
                )
            )

        job.processing_status = "processed"

        return "processed"

    # ======================================
    # PROCESS PENDING VACANCIES
    # ======================================

    def process_pending_jobs(
        self,
        limit=10,
        job_ids=None
    ):

        query = select(Job).where(
            Job.processing_status == "pending"
        )

        # Optionally process only selected job IDs.
        if job_ids is not None:

            if not job_ids:

                return {
                    "total": 0,
                    "processed": 0,
                    "already_processed": 0,
                    "failed": 0,
                    "errors": []
                }

            query = query.where(
                Job.id.in_(job_ids)
            )

        jobs = self.db.scalars(
            query.order_by(Job.id).limit(limit)
        ).all()

        results = {
            "total": len(jobs),
            "processed": 0,
            "already_processed": 0,
            "failed": 0,
            "errors": []
        }

        for job in jobs:

            job_id = job.id

            try:

                print(
                    f"\nAnalysing vacancy: {job.title}"
                )

                status = self.process_job(job)

                self.db.commit()

                results[status] += 1

                logger.info(
                    "Job ID %s processed "
                    "with status: %s",
                    job_id,
                    status
                )

                print(
                    f"Job {job_id}: {status}"
                )

            except Exception as error:

                self.db.rollback()

                logger.exception(
                    "Processing failed for Job ID %s",
                    job_id
                )

                # Mark only this vacancy as failed.
                failed_job = self.db.get(
                    Job,
                    job_id
                )

                if failed_job:

                    failed_job.processing_status = "failed"

                    self.db.commit()

                results["failed"] += 1

                results["errors"].append({
                    "job_id": job_id,
                    "error": str(error)
                })

                print(
                    f"Job {job_id} failed: {error}"
                )

        return results

    # ======================================
    # FAILED JOB RECOVERY
    # ======================================

    def recover_failed_jobs(self, limit=5):

        print("\nSearching for failed vacancies...")

        failed_jobs = self.db.scalars(
            select(Job)
            .where(
                Job.processing_status == "failed"
            )
            .order_by(Job.id)
            .limit(limit)
        ).all()

        if not failed_jobs:

            print("No failed vacancies found.")

            return {
                "recovered": 0,
                "total": 0,
                "processed": 0,
                "already_processed": 0,
                "failed": 0,
                "errors": []
            }

        # Capture the exact failed IDs.
        recovered_ids = [
            job.id for job in failed_jobs
        ]

        # Reset only selected failed jobs.
        for job in failed_jobs:

            job.processing_status = "pending"

        self.db.commit()

        logger.info(
            "Recovering failed job IDs: %s",
            recovered_ids
        )

        print(
            "Jobs selected for recovery:",
            recovered_ids
        )

        # Process only the selected vacancies.
        results = self.process_pending_jobs(
            limit=len(recovered_ids),
            job_ids=recovered_ids
        )

        print("\nRECOVERY RESULTS")
        print("=" * 45)

        print(
            "Recovered:",
            len(recovered_ids)
        )

        print(
            "Processed:",
            results["processed"]
        )

        print(
            "Already processed:",
            results["already_processed"]
        )

        print(
            "Failed again:",
            results["failed"]
        )

        return {
            "recovered": len(recovered_ids),
            **results
        }
