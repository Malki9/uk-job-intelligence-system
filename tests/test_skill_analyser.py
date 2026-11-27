
from job_intelligence.database.connection import SessionLocal

from job_intelligence.analyser.skill_analyser import (
    SkillAnalyser
)


def test_skill_analysis():

    print("\nStarting skill demand analysis test...")

    db = SessionLocal()

    try:

        analyser = SkillAnalyser(db)

        # Test 1: Total analysed jobs
        total_jobs = analyser.get_total_analysed_jobs()

        print("\nTotal analysed vacancies:", total_jobs)

        assert total_jobs == 60, (
            f"Expected 60 jobs, received {total_jobs}"
        )

        # Test 2: Top 20 skills
        top_skills = analyser.get_top_skills(limit=20)

        print("\nTop skills retrieved:", len(top_skills))

        assert len(top_skills) <= 20

        for skill in top_skills:

            assert skill["job_count"] > 0
            assert 0 <= skill["percentage"] <= 100

        # Test 3: Skill demand by category
        category_results = (
            analyser.get_skill_demand_by_category()
        )

        expected_categories = {
                    "AI Engineering",
                    "Machine Learning Engineering",
                    "Data Science",
                    "Generative AI Engineering",
                    "LLM Engineering",
                    "AI Automation Engineering"
        }

        assert set(category_results.keys()) == expected_categories

        assert len(category_results) == 6

        print(
            "\nCategories retrieved:",
            len(category_results)
        )

        for category, skills in category_results.items():

            print(
                f"{category}: {len(skills)} skills"
            )

            for skill in skills:

                assert skill["job_count"] > 0
                assert 0 <= skill["percentage"] <= 100

        # Test 4: Generate report
        analyser.generate_skill_report()

        print("\nAll skill analysis tests passed!")

    finally:

        db.close()


if __name__ == "__main__":
    test_skill_analysis()
