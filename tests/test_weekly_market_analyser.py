
from job_intelligence.database.connection import SessionLocal

from job_intelligence.analyser.weekly_market_analyser import (
    WeeklyMarketAnalyser
)


def test_weekly_market_analysis():

    print("\nStarting weekly market analysis test...")

    db = SessionLocal()

    try:

        analyser = WeeklyMarketAnalyser(db)

        vacancy_results = analyser.get_weekly_vacancy_summary()

        skill_results = analyser.get_weekly_skill_demand()

        changes = analyser.get_week_on_week_skill_changes()

        salary_results = analyser.get_weekly_salary_analysis()

        assert len(vacancy_results) == 8
        assert len(skill_results) == 8
        assert len(salary_results) == 8

        print("\nWeekly vacancy records:", len(vacancy_results))
        print("Weekly skill records:", len(skill_results))
        print("Skill changes:", len(changes))
        print("Salary records:", len(salary_results))

        analyser.generate_weekly_market_report()

        print("\nWeekly market analysis tests passed!")

    finally:
        db.close()


if __name__ == "__main__":
    test_weekly_market_analysis()
