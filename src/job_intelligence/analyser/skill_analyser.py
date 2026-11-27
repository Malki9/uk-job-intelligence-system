
from unicodedata import category

from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from ..database.models import (
    JobAnalysis,
    Skill,
    JobAnalysisSkill,
    Category
)


class SkillAnalyser:

    def __init__(self, db: Session):
        self.db = db

    # ======================================
    # TOTAL ANALYSED VACANCIES
    # ======================================

    def get_total_analysed_jobs(self):

        return self.db.scalar(
            select(
                func.count(
                    func.distinct(JobAnalysis.job_id)
                )
            )
        ) or 0

    # ======================================
    # TOP 20 MOST DEMANDED SKILLS
    # ======================================

    def get_top_skills(self, limit=20):

        total_jobs = self.get_total_analysed_jobs()

        if total_jobs == 0:
            return []

        query = (
            select(
                Skill.skill_name,
                func.count(
                    func.distinct(JobAnalysis.job_id)
                ).label("job_count")
            )
            .select_from(JobAnalysisSkill)
            .join(
                JobAnalysis,
                JobAnalysisSkill.analysis_id == JobAnalysis.id
            )
            .join(
                Skill,
                JobAnalysisSkill.skill_id == Skill.id
            )
            .group_by(Skill.skill_name)
            .order_by(
                desc("job_count"),
                Skill.skill_name
            )
            .limit(limit)
        )

        rows = self.db.execute(query).all()

        results = []

        for row in rows:

            percentage = (
                row.job_count / total_jobs
            ) * 100

            results.append({
                "skill": row.skill_name,
                "job_count": row.job_count,
                "percentage": round(percentage, 2)
            })

        return results

    # ======================================
    # SKILL DEMAND BY JOB CATEGORY
    # ======================================

    def get_skill_demand_by_category(
        self,
        limit_per_category=20
    ):

        category_expression = func.coalesce(
            Category.category_name,
            "Unclassified"
        ).label("category")

        # Total analysed vacancies in each category
        category_totals_query = (
            select(
                category_expression,
                func.count(
                    func.distinct(JobAnalysis.job_id)
                ).label("total_jobs")
            )
            .select_from(JobAnalysis)
            .outerjoin(
                Category,
                JobAnalysis.category_id == Category.id
            )
            .group_by(Category.category_name)
        )

        category_totals = {
            row.category: row.total_jobs
            for row in self.db.execute(
                category_totals_query
            ).all()
        }

        # Count unique vacancies mentioning each skill
        skill_query = (
            select(
                category_expression,
                Skill.skill_name,
                func.count(
                    func.distinct(JobAnalysis.job_id)
                ).label("job_count")
            )
            .select_from(JobAnalysisSkill)
            .join(
                JobAnalysis,
                JobAnalysisSkill.analysis_id == JobAnalysis.id
            )
            .join(
                Skill,
                JobAnalysisSkill.skill_id == Skill.id
            )
            .outerjoin(
                Category,
                JobAnalysis.category_id == Category.id
            )
            .group_by(
                Category.category_name,
                Skill.skill_name
            )
            .order_by(
                category_expression,
                desc("job_count"),
                Skill.skill_name
            )
        )

        rows = self.db.execute(skill_query).all()

        results = {}

        for row in rows:

            category = row.category

            if category not in results:
                results[category] = []

            # Keep only the top skills per category
            if len(results[category]) >= limit_per_category:
                continue

            total = category_totals.get(category, 0)

            percentage = (
                (row.job_count / total) * 100
                if total else 0
            )

            results[category].append({
                "skill": row.skill_name,
                "job_count": row.job_count,
                "percentage": round(percentage, 2)
            })

        return results

    # ======================================
    # PRINT SKILL DEMAND REPORT
    # ======================================
    def generate_skill_report(self):

        total_jobs = self.get_total_analysed_jobs()

        print("\nSKILL DEMAND ANALYSIS")
        print("=" * 60)

        print("Total analysed vacancies:", total_jobs)

    # ======================================
    # OVERALL TOP 20 SKILLS
    # ======================================

        print("\nTOP 20 MOST DEMANDED SKILLS")
        print("-" * 60)

        skills = self.get_top_skills(limit=20)

        for rank, skill in enumerate(skills, start=1):

            print(
                f"{rank}. {skill['skill']} | "
                f"{skill['job_count']} vacancies | "
                f"{skill['percentage']}%"
            )

    # ======================================
    # CATEGORY-SPECIFIC SKILL DEMAND
    # ======================================

        print("\nSKILL DEMAND BY JOB CATEGORY")
        print("=" * 60)

        category_results = self.get_skill_demand_by_category()

        if not category_results:
            print("No category results available.")
            return

        for category, category_skills in sorted(
            category_results.items()
        ):

            category_total = self.db.scalar(
                select(
                    func.count(
                        func.distinct(JobAnalysis.job_id)
                    )
                )
                .select_from(JobAnalysis)
                .join(
                    Category,
                    JobAnalysis.category_id == Category.id
                )
                .where(
                    Category.category_name == category
                )
            ) or 0

            print(f"\nCATEGORY: {category}")
            print("-" * 60)

            print("Total vacancies:", category_total)

            print("\nTOP DEMANDED SKILLS")

            for rank, skill in enumerate(
                category_skills, start=1
            ):

                print(
                    f"{rank}. {skill['skill']} | "
                    f"{skill['job_count']} vacancies | "
                    f"{skill['percentage']}%"
                )

        print("\nCATEGORY REPORT COMPLETED")

    
    
    
