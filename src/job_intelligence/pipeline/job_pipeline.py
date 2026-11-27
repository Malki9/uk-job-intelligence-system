
from job_intelligence.extractor.gemini_extractor import (
    extract_job_information
)

from job_intelligence.extractor.schemas import JobExtraction


def process_vacancy(
    vacancy_description: str
) -> JobExtraction:
    """
    Process a vacancy through the job extraction pipeline.

    1. Receive vacancy description.
    2. Extract structured information using Gemini.
    3. Validate the extracted information.
    4. Return the validated result.
    """

    if not vacancy_description or not vacancy_description.strip():
        raise ValueError("Vacancy description cannot be empty.")

    extracted_data = extract_job_information(
        vacancy_description
    )

    return extracted_data
