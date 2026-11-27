
from job_intelligence.database.connection import SessionLocal

from job_intelligence.sponsor_checker.sponsor_checker import (
    SponsorChecker
)


def test_sponsor_checker():

    print("\nStarting UK sponsor register test...")

    db = SessionLocal()

    try:

        checker = SponsorChecker(db)

        total_register = checker.load_register()

        assert total_register > 0

        print("\nChecking employers...")

        results = checker.check_all_employers()

        print("\nSPONSORSHIP CHECK RESULTS")
        print("=" * 45)

        for key, value in results.items():
            print(f"{key}: {value}")

        assert (
            results["matched"]
            + results["possible_match"]
            + results["not_found"]
            == results["total"]
        )

        print("\nSponsor checker tests passed!")

    finally:
        db.close()


if __name__ == "__main__":
    test_sponsor_checker()
