
from types import SimpleNamespace
from unittest.mock import patch

from job_intelligence.processor.job_analysis_processor import (
    JobAnalysisProcessor
)


def test_retry_logic():

    print("\nStarting simulated Gemini retry test...")

    processor = JobAnalysisProcessor(db=None)

    successful_response = SimpleNamespace(
        job_level="Junior",
        technical_skills=["Python", "SQL"],
        experience_years="0-1 years",
        graduate_suitable=True
    )

    simulated_responses = [
        ConnectionError("Simulated temporary connection failure"),
        successful_response
    ]

    with patch(
        "job_intelligence.processor.job_analysis_processor.extract_job_information",
        side_effect=simulated_responses
    ) as mock_extract:

        with patch(
            "job_intelligence.processor.job_analysis_processor.time.sleep"
        ) as mock_sleep:

            result = processor.extract_with_retry(
                "Test vacancy description"
            )

            assert result.job_level == "Junior"
            assert result.technical_skills == ["Python", "SQL"]

            assert mock_extract.call_count == 2
            # Confirm that the retry backoff was requested.
            sleep_durations = [
                call.args[0]
                for call in mock_sleep.call_args_list
            ]

            assert 2.0 in sleep_durations, (
                f"Expected a 2-second retry delay. "
                f"Actual sleep calls: {sleep_durations}"
            )

    print("\nRETRY TEST RESULTS")
    print("=" * 40)
    print("Initial attempt: Failed")
    print("Retry attempt: Successful")
    print("Extraction result:", result.job_level)
    print("API calls simulated:", mock_extract.call_count)
    print("Backoff calls:", mock_sleep.call_count)

    print("\nRetry logic test PASSED!")


if __name__ == "__main__":
    test_retry_logic()
