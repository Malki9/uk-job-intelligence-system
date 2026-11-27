
from job_intelligence.database.connection import SessionLocal

from job_intelligence.analyser.category_classifier import (
    CategoryClassifier
)


def test_category_classifier():

    print("\nStarting category classification test...")

    db = SessionLocal()

    try:

        classifier = CategoryClassifier(db)

        # TEST A: Individual classification

        test_cases = [
            (
                "Senior LLM Engineer",
                "Developing large language model applications.",
                "LLM Engineering"
            ),
            (
                "Generative AI Engineer",
                "Building generative AI solutions.",
                "Generative AI Engineering"
            ),
            (
                "Machine Learning Engineer",
                "Developing machine learning models.",
                "Machine Learning Engineering"
            ),
            (
                "Data Scientist",
                "Statistical analysis and predictive modelling.",
                "Data Science"
            ),
            (
                "AI Automation Engineer",
                "Building intelligent automation workflows.",
                "AI Automation Engineering"
            ),
            (
                "AI Engineer",
                "Developing artificial intelligence applications.",
                "AI Engineering"
            ),
            (
                "Lead AI Engineer, Generative AI & Agentic Systems",
                "Building generative AI and agentic systems.",
                "Generative AI Engineering"
            ),
            (
                "Senior AI Engineer - Generative AI & Search",
                "Developing generative AI and search applications.",
                "Generative AI Engineering"
            )
        ]

        print("\nTEST A - Individual Classification")
        print("=" * 50)

        for title, description, expected in test_cases:

            actual = classifier.classify_job(
                title,
                description
            )

            print(f"{title}: {actual}")

            assert actual == expected, (
                f"Expected {expected}, got {actual}"
            )

        # TEST B: Ambiguous vacancy

        print("\nTEST B - Ambiguous Classification")
        print("=" * 50)

        ambiguous = classifier.classify_job(
            "Software Engineer",
            "Developing enterprise software."
        )

        print("Ambiguous result:", ambiguous)

        assert ambiguous is None

        # TEST C: Classify existing vacancies

        print("\nTEST C - Existing Vacancy Classification")
        print("=" * 50)

        results = classifier.generate_report()

        assert results["total"] == 60

        assert (
            results["classified"]
            + results["unclassified"]
            == results["total"]
        )

        print("\nAll category classification tests passed!")

    finally:

        db.close()


if __name__ == "__main__":
    test_category_classifier()
