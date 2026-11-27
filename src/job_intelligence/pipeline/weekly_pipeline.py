
import os
import argparse

from dotenv import load_dotenv

from ..database.connection import SessionLocal
from ..database.repository import JobRepository

from ..collector.adzuna_collector import AdzunaCollector

from ..processor.job_analysis_processor import (
    JobAnalysisProcessor
)

from ..analyser.skill_normaliser import SkillNormaliser
from ..analyser.category_classifier import CategoryClassifier
from ..analyser.experience_analyser import ExperienceAnalyser

from ..sponsor_checker.sponsor_checker import SponsorChecker

from ..reporter.weekly_report import WeeklyReportGenerator
from ..reporter.gmail_sender import GmailSender


PROJECT_ROOT = __import__("pathlib").Path(__file__).resolve().parents[3]

load_dotenv(PROJECT_ROOT / ".env")


class WeeklyPipeline:

    def __init__(self, batch_size=10):

        self.batch_size = batch_size
        self.db = None

    # ======================================
    # 1. COLLECT ADZUNA VACANCIES
    # ======================================

    def collect_vacancies(self):

        print("\nSTAGE 1: ADZUNA COLLECTION")
        print("=" * 50)

        collector = AdzunaCollector()

        jobs = collector.collect_jobs(
            pages_per_term=1,
            results_per_page=20
        )

        repository = JobRepository(self.db)

        results = repository.save_collected_jobs(
            jobs,
            source_name="Adzuna"
        )

        self.db.commit()

        print("\nCOLLECTION RESULTS")
        print(results)

        return results

    # ======================================
    # 2. PROCESS PENDING VACANCIES
    # ======================================

    def process_pending_vacancies(self):

        print("\nSTAGE 2: GEMINI JOB PROCESSING")
        print("=" * 50)

        processor = JobAnalysisProcessor(self.db)

        totals = {
            "total": 0,
            "processed": 0,
            "already_processed": 0,
            "failed": 0,
            "errors": []
        }

        while True:

            results = processor.process_pending_jobs(
                limit=self.batch_size
            )

            if results["total"] == 0:
                break

            for key in (
                "total",
                "processed",
                "already_processed",
                "failed"
            ):
                totals[key] += results[key]

            totals["errors"].extend(results["errors"])

            if results["total"] < self.batch_size:
                break

        print("\nPROCESSING SUMMARY")
        print(totals)

        return totals

    # ======================================
    # 3. REFRESH ANALYTICS
    # ======================================

    def refresh_analytics(self):

        print("\nSTAGE 3: ANALYTICS REFRESH")
        print("=" * 50)

        normaliser = SkillNormaliser(self.db)

        normalisation_results = (
            normaliser.normalise_skills(apply=True)
        )

        classifier = CategoryClassifier(self.db)

        category_results = (
            classifier.classify_existing_jobs()
        )

        experience_analyser = ExperienceAnalyser(self.db)

        experience_results = (
            experience_analyser.classify_all_jobs()
        )

        print("\nCATEGORY RESULTS")
        print(category_results)

        print("\nEXPERIENCE RESULTS")
        print(experience_results)

        return {
            "skill_normalisation": normalisation_results,
            "category_classification": category_results,
            "experience_analysis": experience_results
        }

    # ======================================
    # 4. CHECK EMPLOYER SPONSORSHIP
    # ======================================

    def check_sponsorship(self):

        print("\nSTAGE 4: EMPLOYER SPONSORSHIP")
        print("=" * 50)

        checker = SponsorChecker(self.db)

        results = checker.check_all_employers()

        print("\nSPONSORSHIP RESULTS")
        print(results)

        return results

    # ======================================
    # 5. GENERATE WEEKLY REPORT
    # ======================================

    def generate_report(self):

        print("\nSTAGE 5: REPORT GENERATION")
        print("=" * 50)

        generator = WeeklyReportGenerator(self.db)

        report_path = generator.generate_report()

        return report_path

    # ======================================
    # 6. SEND GMAIL REPORT
    # ======================================

    def send_email(self, report_path):

        print("\nSTAGE 6: GMAIL DELIVERY")
        print("=" * 50)

        recipient = os.getenv("REPORT_RECIPIENT")

        if not recipient:
            raise ValueError(
                "REPORT_RECIPIENT missing from .env"
            )

        sender = GmailSender()

        response = sender.send_report(
            report_path=report_path,
            recipient=recipient
        )

        return response

    # ======================================
    # COMPLETE PIPELINE
    # ======================================

    def run(
        self,
        collect=False,
        process_pending=False,
        refresh_analysis=False,
        check_sponsors=False,
        send_email=False
    ):

        self.db = SessionLocal()

        results = {}

        try:

            print("\nUK AI JOB INTELLIGENCE PIPELINE")
            print("=" * 55)

            if collect:

                results["collection"] = (
                    self.collect_vacancies()
                )

            if process_pending:

                results["processing"] = (
                    self.process_pending_vacancies()
                )

            if refresh_analysis:

                results["analytics"] = (
                    self.refresh_analytics()
                )

            if check_sponsors:

                results["sponsorship"] = (
                    self.check_sponsorship()
                )

            report_path = self.generate_report()

            results["report_path"] = str(report_path)

            if send_email:

                results["email"] = self.send_email(
                    report_path
                )

            print("\nPIPELINE EXECUTION COMPLETED")
            print("=" * 55)

            for key, value in results.items():

                if key != "email":
                    print(f"{key}: {value}")

            return results

        except Exception:

            self.db.rollback()

            print("\nPIPELINE EXECUTION FAILED.")

            raise

        finally:

            self.db.close()
            self.db = None


# ==========================================
# COMMAND LINE EXECUTION
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="UK AI Job Intelligence Weekly Pipeline"
    )

    parser.add_argument(
        "--collect",
        action="store_true",
        help="Collect new vacancies from Adzuna"
    )

    parser.add_argument(
        "--process-pending",
        action="store_true",
        help="Process pending vacancies with Gemini"
    )

    parser.add_argument(
        "--refresh-analysis",
        action="store_true",
        help="Refresh skills, categories and experience"
    )

    parser.add_argument(
        "--check-sponsors",
        action="store_true",
        help="Check employers against Home Office register"
    )

    parser.add_argument(
        "--send-email",
        action="store_true",
        help="Send the generated report using Gmail"
    )

    parser.add_argument(
        "--full",
        action="store_true",
        help="Run the complete weekly pipeline"
    )

    args = parser.parse_args()

    pipeline = WeeklyPipeline(batch_size=10)

    if args.full:

        pipeline.run(
            collect=True,
            process_pending=True,
            refresh_analysis=True,
            check_sponsors=True,
            send_email=True
        )

    else:

        pipeline.run(
            collect=args.collect,
            process_pending=args.process_pending,
            refresh_analysis=args.refresh_analysis,
            check_sponsors=args.check_sponsors,
            send_email=args.send_email
        )


if __name__ == "__main__":
    main()
