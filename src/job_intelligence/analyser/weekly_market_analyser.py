
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, or_

from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from ..database.models import (
    Job,
    JobAnalysis,
    JobAnalysisSkill,
    Skill,
    Category,
    VacancySnapshot
)


class WeeklyMarketAnalyser:

    def __init__(self, db: Session):
        self.db = db

    # ======================================
    # WEEKLY VACANCY SUMMARY
    # ======================================

    def get_weekly_vacancy_summary(self, weeks=8):

        today = datetime.now(timezone.utc)
        results = []

        for week in range(weeks):

            end_date = today - timedelta(days=week * 7)
            start_date = end_date - timedelta(days=7)

            count = self.db.scalar(
                select(
                    func.count(func.distinct(VacancySnapshot.job_id))
                ).where(
                    VacancySnapshot.observed_at >= start_date,
                    VacancySnapshot.observed_at < end_date
                )
            ) or 0

            results.append({
                "week_start": start_date.date().isoformat(),
                "week_end": end_date.date().isoformat(),
                "vacancies": count
            })

        return list(reversed(results))

    # ======================================
    # WEEKLY SKILL DEMAND
    # ======================================

    def get_weekly_skill_demand(self, weeks=8):

        today = datetime.now(timezone.utc)
        results = []

        for week in range(weeks):

            end_date = today - timedelta(days=week * 7)
            start_date = end_date - timedelta(days=7)

            query = (
                select(
                    Skill.skill_name,
                    func.count(
                        func.distinct(JobAnalysis.job_id)
                    ).label("job_count")
                )
                .select_from(VacancySnapshot)
                .join(
                    JobAnalysis,
                    (
                        (JobAnalysis.job_id == VacancySnapshot.job_id)
                        &
                        (JobAnalysis.content_hash == VacancySnapshot.content_hash)
                    )
                )
                .join(
                    JobAnalysisSkill,
                    JobAnalysisSkill.analysis_id == JobAnalysis.id
                )
                .join(
                    Skill,
                    Skill.id == JobAnalysisSkill.skill_id
                )
                .where(
                    VacancySnapshot.observed_at >= start_date,
                    VacancySnapshot.observed_at < end_date
                )
                .group_by(Skill.skill_name)
                .order_by(desc("job_count"))
                .limit(20)
            )

            rows = self.db.execute(query).all()

            results.append({
                "week_start": start_date.date().isoformat(),
                "skills": [
                    {
                        "skill": row.skill_name,
                        "job_count": row.job_count
                    }
                    for row in rows
                ]
            })

        return list(reversed(results))

    # ======================================
    # WEEK-ON-WEEK SKILL CHANGES
    # ======================================

    
    def get_week_on_week_skill_changes(self, weeks=8):

        weekly_data = self.get_weekly_skill_demand(
            weeks=weeks
        )

        # Ignore weeks with no collected skill data
        populated_weeks = [
            week for week in weekly_data
            if week["skills"]
        ]

        # Genuine comparison requires two populated weeks
        if len(populated_weeks) < 2:
            return []

        previous = {
            item["skill"]: item["job_count"]
            for item in populated_weeks[-2]["skills"]
        }

        current = {
            item["skill"]: item["job_count"]
            for item in populated_weeks[-1]["skills"]
        }

        all_skills = set(previous) | set(current)

        changes = []

        for skill in all_skills:

            old_count = previous.get(skill, 0)
            new_count = current.get(skill, 0)

            change = new_count - old_count

            percentage = (
                (change / old_count) * 100
                if old_count else None
            )

            changes.append({
                "skill": skill,
                "previous_count": old_count,
                "current_count": new_count,
                "change": change,
                "percentage_change": (
                    round(percentage, 2)
                    if percentage is not None else None
                )
            })

        return sorted(
            changes,
            key=lambda x: abs(x["change"]),
            reverse=True
        )


    # ======================================
    # WEEKLY SALARY ANALYSIS
    # ======================================

    
    # ======================================
    # WEEKLY SALARY ANALYSIS
    # ======================================

    def get_weekly_salary_analysis(self, weeks=8):

        today = datetime.now(timezone.utc)
        results = []

        for week in range(weeks):

            end_date = today - timedelta(days=week * 7)
            start_date = end_date - timedelta(days=7)

            # Select the latest snapshot for each vacancy
            # within the reporting week
            latest_snapshots = (
                select(
                    VacancySnapshot.job_id.label("job_id"),
                    func.max(
                        VacancySnapshot.observed_at
                    ).label("latest_observed_at")
                )
                .where(
                    VacancySnapshot.observed_at >= start_date,
                    VacancySnapshot.observed_at < end_date
                )
                .group_by(VacancySnapshot.job_id)
                .subquery()
            )

            salary_period = func.coalesce(
                VacancySnapshot.salary_period,
                "unspecified"
            ).label("salary_period")

            query = (
                select(
                    salary_period,
                    func.count(VacancySnapshot.id).label(
                        "salary_records"
                    ),
                    func.avg(
                        VacancySnapshot.salary_min
                    ).label("avg_min"),
                    func.avg(
                        VacancySnapshot.salary_max
                    ).label("avg_max"),
                    func.min(
                        VacancySnapshot.salary_min
                    ).label("min_salary"),
                    func.max(
                        VacancySnapshot.salary_max
                    ).label("max_salary")
                )
                .join(
                    latest_snapshots,
                    and_(
                        VacancySnapshot.job_id
                        == latest_snapshots.c.job_id,

                        VacancySnapshot.observed_at
                        == latest_snapshots.c.latest_observed_at
                    )
                )
                .where(
                    VacancySnapshot.salary_currency == "GBP",
                    or_(
                        VacancySnapshot.salary_min.is_not(None),
                        VacancySnapshot.salary_max.is_not(None)
                    )
                )
                .group_by(VacancySnapshot.salary_period)
            )

            rows = self.db.execute(query).all()

            breakdown = []

            for row in rows:

                breakdown.append({
                    "salary_period": row.salary_period,
                    "salary_records": row.salary_records,

                    "average_min_salary": (
                        round(float(row.avg_min), 2)
                        if row.avg_min is not None else None
                    ),

                    "average_max_salary": (
                        round(float(row.avg_max), 2)
                        if row.avg_max is not None else None
                    ),

                    "minimum_salary": (
                        float(row.min_salary)
                        if row.min_salary is not None else None
                    ),

                    "maximum_salary": (
                        float(row.max_salary)
                        if row.max_salary is not None else None
                    )
                })

            results.append({
                "week_start": start_date.date().isoformat(),
                "week_end": end_date.date().isoformat(),
                "salary_records": sum(
                    item["salary_records"] for item in breakdown
                ),
                "salary_breakdown": breakdown
            })

        return list(reversed(results))


    # ======================================
    # GENERATE WEEKLY MARKET REPORT
    # ======================================

    def generate_weekly_market_report(self):

        print("\nWEEKLY UK JOB MARKET REPORT")
        print("=" * 60)

        print("\nWEEKLY VACANCY SUMMARY")
        print("-" * 60)

        for week in self.get_weekly_vacancy_summary():

            print(
                f"{week['week_start']} to {week['week_end']} "
                f"| Vacancies: {week['vacancies']}"
            )

        print("\nWEEKLY SKILL DEMAND")
        print("-" * 60)

        for week in self.get_weekly_skill_demand():

            print(f"\nWeek starting: {week['week_start']}")

            for skill in week["skills"][:10]:

                print(
                    f"{skill['skill']} | "
                    f"{skill['job_count']} vacancies"
                )

                print("\nWEEK-ON-WEEK SKILL CHANGES")
        print("-" * 60)

        changes = self.get_week_on_week_skill_changes()

        if not changes:
            print(
                "Insufficient historical data for "
                "week-on-week comparison."
            )
        else:
            for skill in changes:
                print(
                    f"{skill['skill']} | "
                    f"Change: {skill['change']} | "
                    f"Percentage: {skill['percentage_change']}"
                )
                
        print("\nWEEKLY SALARY ANALYSIS")
        print("-" * 60)

        for week in self.get_weekly_salary_analysis():

            print(
                f"\nWeek: {week['week_start']} "
                f"to {week['week_end']}"
            )
