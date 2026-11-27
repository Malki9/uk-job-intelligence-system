
from job_intelligence.extractor.gemini_extractor import (
    extract_job_information
)


# ==========================================
# TEST B - Senior AI Engineer
# ==========================================

vacancy_b = """
Job Title: Senior AI Engineer

Required Skills:
Python, SQL, Machine Learning, Deep Learning,
NLP, TensorFlow and AWS.

Experience:
Minimum 5 years of professional experience.
"""


# ==========================================
# TEST C - Junior Data Analyst
# ==========================================

vacancy_c = """
Job Title: Junior Data Analyst

Required Skills:
Python, SQL, Excel, Power BI and Tableau.

Experience:
0-1 years. Fresh graduates are welcome.
No previous professional experience is required.
"""


def run_test(test_name, vacancy):

    print("\n" + "=" * 55)
    print(test_name)
    print("=" * 55)

    try:
        result = extract_job_information(vacancy)

        print("\nExtraction successful!")
        print(result.model_dump_json(indent=4))

        assert result.job_level
        assert isinstance(result.technical_skills, list)
        assert result.experience_years
        assert isinstance(result.graduate_suitable, bool)

        print("\nSchema validation: PASSED")

    except Exception as error:
        print(f"\nTest failed: {error}")


if __name__ == "__main__":

    run_test("TEST B - Senior AI Engineer", vacancy_b)

    run_test("TEST C - Junior Data Analyst", vacancy_c)
