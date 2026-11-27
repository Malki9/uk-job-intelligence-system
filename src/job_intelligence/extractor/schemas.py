
from pydantic import BaseModel, Field


class JobExtraction(BaseModel):
    job_level: str = Field(
        description="Job seniority level"
    )

    technical_skills: list[str] = Field(
        description="Technical skills required for the vacancy"
    )

    experience_years: str = Field(
        description="Required years of experience"
    )

    graduate_suitable: bool = Field(
        description="Whether the vacancy is suitable for graduates"
    )
