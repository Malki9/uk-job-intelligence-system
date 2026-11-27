
from job_intelligence.pipeline.job_pipeline import process_vacancy


vacancy = """
Job Title: Graduate AI Engineer

Required Skills:
Python, SQL, Machine Learning, NLP.

Experience:
0-1 years.

Fresh graduates are welcome to apply.
"""


def test_job_pipeline():

    print("\nStarting job pipeline test...")

    try:
        result = process_vacancy(vacancy)

        print("\nPipeline execution successful!")

        print("\nExtracted information:")
        print(result.model_dump_json(indent=4))

        assert result.job_level
        assert len(result.technical_skills) > 0
        assert result.experience_years
        assert isinstance(result.graduate_suitable, bool)

        print("\nAll pipeline validations passed!")

    except Exception as error:
        print(f"\nPipeline test failed: {error}")
        raise


if __name__ == "__main__":
    test_job_pipeline()
