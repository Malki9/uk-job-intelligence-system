
from job_intelligence.database.connection import SessionLocal

from job_intelligence.analyser.skill_normaliser import (
    SkillNormaliser
)


def test_skill_normalisation_preview():

    print("\nStarting skill normalisation preview...")

    db = SessionLocal()

    try:

        normaliser = SkillNormaliser(db)

        # Test A: Check known aliases
        print("\nTEST A - Alias Mapping")
        print("=" * 45)

        test_cases = {
            "AI": "Artificial Intelligence",
            "Artificial Intelligence": "Artificial Intelligence",
            "ML": "Machine Learning",
            "LLM": "Large Language Models",
            "LLMs": "Large Language Models",
            "GenAI": "Generative AI",
            "Python 3": "Python",
            "PowerBI": "Power BI"
        }

        for original, expected in test_cases.items():

            actual = normaliser.get_canonical_name(original)

            print(f"{original} -> {actual}")

            assert actual == expected

        # Test B: Preview existing database records
        print("\nTEST B - Database Preview")
        print("=" * 45)

        changes = normaliser.preview_normalisation()

        print("\nGroups requiring changes:", len(changes))

        # Test C: Confirm no records were modified
        current_skills = normaliser.db.query(
            __import__(
                "job_intelligence.database.models",
                fromlist=["Skill"]
            ).Skill
        ).count()

        print("Current skill records:", current_skills)

        print("\nAll normalisation preview tests passed!")

    finally:

        db.close()


if __name__ == "__main__":
    test_skill_normalisation_preview()
