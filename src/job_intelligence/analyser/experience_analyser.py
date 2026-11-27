
import re

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.models import Job, JobAnalysis


class ExperienceAnalyser:

    def __init__(self, db: Session):
        self.db = db

    # ======================================
    # EXPERIENCE CLASSIFICATION
    # ======================================

    def classify_experience(
        self,
        job_title,
        job_level,
        experience_years
    ):

        title = (job_title or "").lower()
        level = (job_level or "").lower()

        combined = f"{title} {level}"

        # Internship
        if any(word in combined for word in [
            "intern", "internship"
        ]):
            return "Internship"

        # Graduate opportunities
        if any(word in combined for word in [
            "graduate", "trainee"
        ]):
            return "Graduate"

        # Senior positions
        if any(word in combined for word in [
            "senior",
            "lead",
            "principal",
            "director",
            "vice president",
            "vp ",
            "head of",
            "chief",
            "staff engineer"
        ]):
            return "Senior"

        # Junior positions
        if any(word in combined for word in [
            "junior",
            "entry-level",
            "entry level"
        ]):
            return "Junior" if "junior" in combined else "Entry-level"

        # Mid-level positions
        if any(word in combined for word in [
            "mid-level",
            "mid level",
            "intermediate"
        ]) or level == "mid":
            return "Mid-level"

        # Use explicitly extracted experience years
        if experience_years:

            numbers = re.findall(
                r"\d+(?:\.\d+)?",
                experience_years
            )

            if numbers:

                years = [float(n) for n in numbers]

                maximum_years = max(years)

                if maximum_years == 0:
                    return "Entry-level"

                elif maximum_years <= 2:
                    return "Junior"

                elif maximum_years <= 6:
                    return "Mid-level"

                else:
                    return "Senior"

        return "Unknown"

    # ======================================
    # CLASSIFY ALL VACANCIES
    # ======================================

    def classify_all_jobs(self):

        rows = self.db.execute(
            select(JobAnalysis, Job.title)
            .join(Job, JobAnalysis.job_id == Job.id)
        ).all()

        results = Counter()

        for analysis, title in rows:

            experience_level = self.classify_experience(
                job_title=title,
                job_level=analysis.job_level,
                experience_years=analysis.experience_years
            )

            analysis.experience_level = experience_level

            results[experience_level] += 1

        self.db.commit()

        return {
            "total": len(rows),
            "distribution": dict(results)
        }

    # ======================================
    # EXPERIENCE DISTRIBUTION
    # ======================================

    def get_experience_distribution(self):

        rows = self.db.execute(
            select(
                JobAnalysis.experience_level,
                JobAnalysis.id
            )
        ).all()

        distribution = Counter(
            row.experience_level or "Unknown"
            for row in rows
        )

        total = len(rows)

        results = []

        for level, count in distribution.most_common():

            percentage = (
                count / total * 100
                if total else 0
            )

            results.append({
                "experience_level": level,
                "job_count": count,
                "percentage": round(percentage, 2)
            })

        return results

    # ======================================
    # PRINT EXPERIENCE REPORT
    # ======================================

    def generate_experience_report(self):

        results = self.get_experience_distribution()

        print("\nEXPERIENCE LEVEL ANALYSIS")
        print("=" * 55)

        total = sum(
            item["job_count"]
            for item in results
        )

        print("Total vacancies:", total)

        for item in results:

            print(
                f"{item['experience_level']} | "
                f"{item['job_count']} vacancies | "
                f"{item['percentage']}%"
            )

        print("\nEXPERIENCE ANALYSIS COMPLETED")
