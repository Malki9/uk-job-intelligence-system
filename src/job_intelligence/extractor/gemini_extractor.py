
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from .schemas import JobExtraction

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

# Initialise Gemini client
client = genai.Client(api_key=API_KEY)


def extract_job_information(
    vacancy_description: str
) -> JobExtraction:
    """
    Extract structured job information using Gemini.
    """

    if not vacancy_description.strip():
        raise ValueError("Vacancy description cannot be empty.")

    response = client.models.generate_content(
        model=MODEL,
        contents=vacancy_description,
        config=types.GenerateContentConfig(
            system_instruction="""
            You are a job information extraction system.

            Analyse the supplied job vacancy carefully.

            Extract:
            - Job seniority level
            - Technical skills explicitly required
            - Required years of experience
            - Whether the position is suitable for graduates

            Rules:
            1. Extract only information supported by the vacancy.
            2. Do not invent missing information.
            3. If experience is not specified, return
               "Not specified".
            4. Identify graduate suitability based on the
               job requirements, not just the job title.
            5. Return concise and accurate results.
            """,
            response_mime_type="application/json",
            response_schema=JobExtraction,
            temperature=0
        )
    )

    if response.parsed is not None:
        return JobExtraction.model_validate(response.parsed)

    if response.text:
        return JobExtraction.model_validate_json(response.text)

    raise ValueError("Gemini returned an empty response.")
