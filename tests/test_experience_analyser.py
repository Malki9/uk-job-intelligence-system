
from job_intelligence.database.connection import SessionLocal

from job_intelligence.analyser.experience_analyser import (
    ExperienceAnalyser
)


def test_experience_analysis():

    print("\nStarting experience analysis test...")

    db = SessionLocal()

    try:

        analyser = ExperienceAnalyser(db)

        results = analyser.classify_all_jobs()

        print("\nCLASSIFICATION RESULTS")
        print("=" * 45)

        print("Total vacancies:", results["total"])

        for level, count in sorted(
            results["distribution"].items()
        ):
            print(f"{level}: {count}")

        assert results["total"] == 60

        assert sum(
            results["distribution"].values()
        ) == 60

        distribution = analyser.get_experience_distribution()

        assert sum(
            item["job_count"] for item in distribution
        ) == 60

        analyser.generate_experience_report()

        print("\nAll experience analysis tests passed!")

    finally:
        db.close()


if __name__ == "__main__":
    test_experience_analysis()
