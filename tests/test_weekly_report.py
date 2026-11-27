
from pathlib import Path

from job_intelligence.database.connection import SessionLocal

from job_intelligence.reporter.weekly_report import (
    WeeklyReportGenerator
)


def test_weekly_report():

    print("\nStarting weekly email report test...")

    db = SessionLocal()

    try:

        generator = WeeklyReportGenerator(db)

        report_path = generator.generate_report()

        assert report_path.exists()

        report_content = report_path.read_text(
            encoding="utf-8"
        )

        # Check important report sections
        required_sections = [
            "UK AI Job Intelligence Report",
            "Executive Summary",
            "Relevant Early-Career Opportunities",
            "Employer Sponsorship Overview",
            "Top 20 Technical Skills",
            "Skill Demand by Job Category",
            "Job Category Distribution",
            "Experience-Level Distribution",
            "Salary Analysis",
            "Week-on-Week Changes",
            "Data Quality Warnings"
        ]

        for section in required_sections:

            assert section in report_content, (
                f"Missing report section: {section}"
            )

        assert len(report_content) > 1000

        print("\nREPORT VALIDATION")
        print("=" * 45)

        print("File exists:", report_path.exists())
        print("Report size:", len(report_content), "characters")

        print("\nValidated sections:")

        for section in required_sections:
            print("Passed:", section)

        print("\nWeekly email report test PASSED!")

    finally:
        db.close()


if __name__ == "__main__":
    test_weekly_report()
