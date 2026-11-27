
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.models import (
    Job,
    JobAnalysis,
    Category
)


class CategoryClassifier:

    # ======================================
    # CATEGORY CLASSIFICATION RULES
    # ======================================

    CATEGORY_RULES = {

        "LLM Engineering": [
            r"\bllm\b",
            r"\bllms\b",
            r"large language model",
            r"llm engineer",
            r"llm application",
            r"llm systems",
            r"llm performance",
            r"llm evaluation",
            r"llm platform"
        ],

        "Generative AI Engineering": [
            r"generative ai",
            r"\bgenai\b",
            r"\bgen ai\b",
            r"generative model",
            r"generative ai engineer",
            r"generative ai developer",
            r"genai engineer",
            r"retrieval augmented generation",
            r"\brag\b"
        ],

        "AI Automation Engineering": [
            r"ai automation",
            r"automation ai",
            r"intelligent automation",
            r"agentic automation",
            r"ai agent",
            r"ai agents",
            r"agentic system",
            r"agentic workflow",
            r"workflow automation",
            r"process automation",
            r"automation engineer"
        ],

        "Machine Learning Engineering": [
            r"machine learning",
            r"\bml engineer\b",
            r"\bml engineering\b",
            r"deep learning engineer",
            r"machine learning engineer",
            r"ml platform engineer",
            r"ml infrastructure"
        ],

        "Data Science": [
            r"data scientist",
            r"data science",
            r"data science engineer",
            r"applied scientist",
            r"statistical modelling",
            r"statistical modeling",
            r"predictive modelling",
            r"predictive modeling"
        ],

        "AI Engineering": [
            r"\bai engineer\b",
            r"\bai engineering\b",
            r"artificial intelligence engineer",
            r"ai software engineer",
            r"artificial intelligence developer",
            r"ai research engineer",
            r"ai solutions engineer",
            r"applied ai engineer"
        ]
    }

    def __init__(self, db: Session):

        self.db = db

        self.categories = {
            category.category_name: category.id
            for category in self.db.scalars(
                select(Category)
            ).all()
        }

    # ======================================
    # MATCH KEYWORDS
    # ======================================

    @staticmethod
    def count_matches(text, patterns):

        if not text:
            return 0

        text = text.lower()

        return sum(
            1 for pattern in patterns
            if re.search(pattern, text, re.IGNORECASE)
        )

    # ======================================
    # CLASSIFY ONE VACANCY
    # ======================================

    def classify_job(self, title, description=""):

        scores = {}

        for category, patterns in self.CATEGORY_RULES.items():

            title_matches = self.count_matches(
                title,
                patterns
            )

            description_matches = self.count_matches(
                description,
                patterns
            )

            # Job title is the primary evidence.
            # Description is supporting evidence.
            score = (
                title_matches * 5
                + description_matches
            )

            scores[category] = score

        highest_score = max(scores.values())

        # No reliable category match
        if highest_score < 5:
            return None

        top_categories = [
            category
            for category, score in scores.items()
            if score == highest_score
]

        # Resolve ties using category specificity.
        # CATEGORY_RULES is ordered from specific to general.
        if len(top_categories) > 1:

            for category in self.CATEGORY_RULES:

                if category in top_categories:
                    return category

        return top_categories[0]

        

    # ======================================
    # CLASSIFY ALL EXISTING JOB ANALYSES
    # ======================================

    def classify_existing_jobs(self):

        print("\nStarting job category classification...")

        # Ensure all six categories exist
        missing_categories = [
            category
            for category in self.CATEGORY_RULES
            if category not in self.categories
        ]

        if missing_categories:
            raise ValueError(
                f"Missing categories in database: "
                f"{missing_categories}"
            )

        records = self.db.execute(
            select(JobAnalysis, Job)
            .join(Job, JobAnalysis.job_id == Job.id)
            .order_by(Job.id)
        ).all()

        results = {
            "total": len(records),
            "classified": 0,
            "unclassified": 0,
            "categories": {
                category: 0
                for category in self.CATEGORY_RULES
            },
            "unclassified_jobs": []
        }

        try:

            for analysis, job in records:

                category_name = self.classify_job(
                    job.title,
                    job.description
                )

                if category_name is None:

                    analysis.category_id = None

                    results["unclassified"] += 1

                    results["unclassified_jobs"].append({
                        "job_id": job.id,
                        "title": job.title
                    })

                    continue

                category_id = self.categories[category_name]

                analysis.category_id = category_id

                results["classified"] += 1

                results["categories"][category_name] += 1

                print(
                    f"Job {job.id}: "
                    f"{category_name}"
                )

            self.db.commit()

        except Exception:

            self.db.rollback()
            raise

        return results

    # ======================================
    # PRINT CLASSIFICATION SUMMARY
    # ======================================

    def generate_report(self):

        results = self.classify_existing_jobs()

        print("\nCATEGORY CLASSIFICATION RESULTS")
        print("=" * 55)

        print("Total vacancies:", results["total"])
        print("Classified:", results["classified"])
        print("Unclassified:", results["unclassified"])

        print("\nCATEGORY DISTRIBUTION")
        print("-" * 55)

        for category, count in results["categories"].items():

            percentage = (
                count / results["total"] * 100
                if results["total"] else 0
            )

            print(
                f"{category}: {count} vacancies "
                f"({percentage:.2f}%)"
            )

        if results["unclassified_jobs"]:

            print("\nUNCLASSIFIED VACANCIES")
            print("-" * 55)

            for job in results["unclassified_jobs"]:

                print(
                    f"Job ID {job['job_id']}: "
                    f"{job['title']}"
                )

        print("\nCategory classification completed!")

        return results
