
import os
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

# Initialise Gemini
client = genai.Client(api_key=API_KEY)


# Define extraction schema
class JobExtraction(BaseModel):
    job_level: str = Field(
        description="Graduate, Entry-level, Junior, Mid-level, Senior or Unknown"
    )

    technical_skills: list[str] = Field(
        description="Technical skills explicitly required in the vacancy"
    )

    experience_years: str = Field(
        description="Required years of experience, or Not specified"
    )

    graduate_suitable: bool = Field(
        description="Whether this vacancy is suitable for a graduate applicant"
    )


# Sample vacancy for testing
test_vacancies = {
    "Test B - Senior AI Engineer": """
    Job Title: Senior AI Engineer

    Required Skills:
    Python, SQL, Machine Learning, Deep Learning,
    NLP, TensorFlow and AWS.

    Experience:
    Minimum 5 years of professional experience
    developing and deploying AI solutions.
    """,

    "Test C - Junior Data Analyst": """
    Job Title: Junior Data Analyst

    Required Skills:
    Python, SQL, Excel, Power BI and Tableau.

    Responsibilities:
    Analyse datasets, prepare reports,
    create dashboards and identify business insights.
    """
}




def extract_job_information(job_description: str) -> JobExtraction:

    prompt = f"""
    You are a job vacancy information extraction system.

    Analyse the following job description.

    Extract:
    1. Job level.
    2. Required technical skills.
    3. Required years of experience.
    4. Whether the vacancy is suitable for a graduate applicant.

    Rules:
    - Extract only information supported by the description.
    - Do not invent technical skills.
    - Do not confuse responsibilities with required skills.
    - Preserve the stated experience requirement.
    - If experience is not mentioned, return "Not specified".
    - Graduate suitability must be based on the job title
      and stated experience requirements.

    JOB DESCRIPTION:
    {job_description}
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": JobExtraction,
            "temperature": 0,
            "max_output_tokens": 512
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    # Validate JSON using Pydantic
    extraction = JobExtraction.model_validate_json(response.text)

    return extraction


if __name__ == "__main__":

    for test_name, vacancy in test_vacancies.items():

        print("\n" + "=" * 55)
        print(test_name)
        print("=" * 55)

        try:
            result = extract_job_information(vacancy)

            print("\nExtraction successful!")
            print(result.model_dump_json(indent=2))

        except Exception as error:
            print(f"Extraction failed: {error}")
