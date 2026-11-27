
from datetime import datetime, timezone
from pathlib import Path
from html import escape

from sqlalchemy import select, func, or_

from ..database.models import (
    Job,
    JobAnalysis,
    Employer,
    Category,
    Skill,
    JobAnalysisSkill,
    EmployerRegisterMatch,
    SponsorshipEvidence
)

from ..analyser.skill_analyser import SkillAnalyser
from ..analyser.weekly_market_analyser import WeeklyMarketAnalyser


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class WeeklyReportGenerator:

    def __init__(self, db):
        self.db = db

    # ======================================
    # COLLECT REPORT DATA
    # ======================================

    def collect_report_data(self):

        total_jobs = self.db.scalar(
            select(func.count(Job.id))
        ) or 0

        graduate_suitable = self.db.scalar(
            select(
                func.count(func.distinct(JobAnalysis.job_id))
            ).where(
                JobAnalysis.graduate_suitable.is_(True)
            )
        ) or 0

        unknown_experience = self.db.scalar(
            select(
                func.count(func.distinct(JobAnalysis.job_id))
            ).where(
                func.lower(JobAnalysis.experience_level)
                == "unknown"
            )
        ) or 0

        unclassified = self.db.scalar(
            select(
                func.count(func.distinct(JobAnalysis.job_id))
            ).where(
                JobAnalysis.category_id.is_(None)
            )
        ) or 0

        # Skill analysis
        skill_analyser = SkillAnalyser(self.db)

        top_skills = skill_analyser.get_top_skills(
            limit=20
        )

        category_skills = (
            skill_analyser.get_skill_demand_by_category()
        )

        # Weekly analysis
        weekly_analyser = WeeklyMarketAnalyser(self.db)

        weekly_vacancies = (
            weekly_analyser.get_weekly_vacancy_summary()
        )

        weekly_skill_data = (
            weekly_analyser.get_weekly_skill_demand()
        )

        weekly_changes = (
            weekly_analyser.get_week_on_week_skill_changes()
        )

        weekly_salary = (
            weekly_analyser.get_weekly_salary_analysis()
        )

        populated_weeks = [
            week for week in weekly_vacancies
            if week["vacancies"] > 0
        ]

        # Experience distribution
        experience_rows = self.db.execute(
            select(
                JobAnalysis.experience_level,
                func.count(
                    func.distinct(JobAnalysis.job_id)
                ).label("job_count")
            )
            .group_by(JobAnalysis.experience_level)
        ).all()

        experience_distribution = [
            {
                "level": row.experience_level or "Unknown",
                "count": row.job_count
            }
            for row in experience_rows
        ]

        # Category distribution
        category_rows = self.db.execute(
            select(
                Category.category_name,
                func.count(
                    func.distinct(JobAnalysis.job_id)
                ).label("job_count")
            )
            .select_from(JobAnalysis)
            .join(
                Category,
                JobAnalysis.category_id == Category.id
            )
            .group_by(Category.category_name)
        ).all()

        category_distribution = [
            {
                "category": row.category_name,
                "count": row.job_count
            }
            for row in category_rows
        ]

        # Employer register results
        sponsor_rows = self.db.execute(
            select(
                EmployerRegisterMatch.employer_id,
                EmployerRegisterMatch.match_status
            ).order_by(
                EmployerRegisterMatch.id.desc()
            )
        ).all()

        sponsor_status = {}

        for row in sponsor_rows:

            sponsor_status.setdefault(
                row.employer_id,
                row.match_status
            )

        sponsor_counts = {
            "matched": 0,
            "possible_match": 0,
            "not_found": 0
        }

        for status in sponsor_status.values():

            if status in sponsor_counts:
                sponsor_counts[status] += 1

        # Vacancy-specific sponsorship evidence
        evidence_rows = self.db.scalars(
            select(SponsorshipEvidence)
            .order_by(
                SponsorshipEvidence.checked_at.desc()
            )
        ).all()

        evidence_by_job = {}

        for evidence in evidence_rows:

            evidence_by_job.setdefault(
                evidence.job_id,
                []
            ).append(evidence)

        # Salary summary
        salary_rows = self.db.execute(
            select(
                Job.salary_currency,
                Job.salary_period,
                func.count(Job.id).label("records"),
                func.min(Job.salary_min).label("minimum"),
                func.max(Job.salary_max).label("maximum"),
                func.avg(Job.salary_min).label("average_min"),
                func.avg(Job.salary_max).label("average_max")
            )
            .where(
                or_(
                    Job.salary_min.is_not(None),
                    Job.salary_max.is_not(None)
                )
            )
            .group_by(
                Job.salary_currency,
                Job.salary_period
            )
        ).all()

        salary_summary = [
            {
                "currency": row.salary_currency or "Unspecified",
                "period": row.salary_period or "Not specified",
                "records": row.records,
                "minimum": row.minimum,
                "maximum": row.maximum,
                "average_min": row.average_min,
                "average_max": row.average_max
            }
            for row in salary_rows
        ]

        # Latest analysis for each vacancy
        latest_analysis = (
            select(
                JobAnalysis.job_id.label("job_id"),
                func.max(JobAnalysis.id).label("analysis_id")
            )
            .group_by(JobAnalysis.job_id)
            .subquery()
        )

        opportunity_rows = self.db.execute(
            select(
                Job,
                Employer.name,
                JobAnalysis.experience_level,
                JobAnalysis.graduate_suitable,
                Category.category_name
            )
            .join(
                latest_analysis,
                latest_analysis.c.job_id == Job.id
            )
            .join(
                JobAnalysis,
                JobAnalysis.id == latest_analysis.c.analysis_id
            )
            .outerjoin(
                Employer,
                Job.employer_id == Employer.id
            )
            .outerjoin(
                Category,
                JobAnalysis.category_id == Category.id
            )
        ).all()

        opportunities = []

        early_career_levels = {
            "internship",
            "graduate",
            "entry-level",
            "junior"
        }

        for job, employer_name, experience, graduate, category in (
            opportunity_rows
        ):

            if (
                (experience or "").lower() in early_career_levels
                or graduate is True
            ):

                opportunities.append({
                    "job_id": job.id,
                    "title": job.title,
                    "employer": employer_name or "Not specified",
                    "location": job.location or "Not specified",
                    "experience": experience or "Unknown",
                    "graduate_suitable": graduate,
                    "category": category or "Unclassified",
                    "salary_min": job.salary_min,
                    "salary_max": job.salary_max,
                    "salary_currency": job.salary_currency,
                    "salary_period": job.salary_period,
                    "job_url": job.job_url,
                    "employer_status": sponsor_status.get(
                        job.employer_id,
                        "not_checked"
                    ),
                    "evidence": evidence_by_job.get(job.id, [])
                })

        return {
            "generated_at": datetime.now(timezone.utc),
            "total_jobs": total_jobs,
            "graduate_suitable": graduate_suitable,
            "unknown_experience": unknown_experience,
            "unclassified": unclassified,
            "top_skills": top_skills,
            "category_skills": category_skills,
            "weekly_vacancies": weekly_vacancies,
            "weekly_skill_data": weekly_skill_data,
            "weekly_changes": weekly_changes,
            "weekly_salary": weekly_salary,
            "populated_weeks": len(populated_weeks),
            "experience_distribution": experience_distribution,
            "category_distribution": category_distribution,
            "sponsor_counts": sponsor_counts,
            "total_employers_checked": len(sponsor_status),
            "salary_summary": salary_summary,
            "opportunities": opportunities,
            "sponsorship_evidence_count": len(evidence_rows)
        }

    # ======================================
    # HTML TABLE GENERATOR
    # ======================================

    @staticmethod
    def make_table(headers, rows):

        header_html = "".join(
            f"<th>{escape(str(header))}</th>"
            for header in headers
        )

        body_html = ""

        for row in rows:

            cells = "".join(
                f"<td>{cell}</td>"
                for cell in row
            )

            body_html += f"<tr>{cells}</tr>"

        return f"""
        <table>
            <thead>
                <tr>{header_html}</tr>
            </thead>
            <tbody>
                {body_html}
            </tbody>
        </table>
        """

    # ======================================
    # BUILD HTML REPORT
    # ======================================

    def build_html_report(self):

        data = self.collect_report_data()

        generated = data["generated_at"].strftime(
            "%d %B %Y, %H:%M UTC"
        )

        # Top skills
        skill_table = self.make_table(
            ["Technical Skill", "Vacancies", "Demand"],
            [
                [
                    escape(item["skill"]),
                    str(item["job_count"]),
                    f"{item['percentage']}%"
                ]
                for item in data["top_skills"]
            ]
        )

        # Category-specific skills
        category_rows = []

        for category, skills in sorted(
            data["category_skills"].items()
        ):

            for item in skills[:10]:

                category_rows.append([
                    escape(category),
                    escape(item["skill"]),
                    str(item["job_count"]),
                    f"{item['percentage']}%"
                ])

        category_table = self.make_table(
            ["Category", "Skill", "Vacancies", "Demand"],
            category_rows
        )

        # Category distribution
        category_distribution_table = self.make_table(
            ["Job Category", "Vacancies"],
            [
                [
                    escape(item["category"]),
                    str(item["count"])
                ]
                for item in data["category_distribution"]
            ]
        )

        # Experience distribution
        experience_table = self.make_table(
            ["Experience Level", "Vacancies"],
            [
                [
                    escape(item["level"]),
                    str(item["count"])
                ]
                for item in data["experience_distribution"]
            ]
        )

        # Sponsorship status
        sponsorship_table = self.make_table(
            ["Employer Register Status", "Employers"],
            [
                ["Exact matches",
                 str(data["sponsor_counts"]["matched"])],
                ["Possible matches",
                 str(data["sponsor_counts"]["possible_match"])],
                ["Not found",
                 str(data["sponsor_counts"]["not_found"])]
            ]
        )

        # Salary summary
        salary_rows = []

        for item in data["salary_summary"]:

            currency = escape(item["currency"])
            period = escape(item["period"])

            def money(value):
                if value is None:
                    return "Not available"

                return f"{currency} {float(value):,.2f}"

            salary_rows.append([
                currency,
                period,
                str(item["records"]),
                money(item["minimum"]),
                money(item["maximum"])
            ])

        salary_table = (
            self.make_table(
                [
                    "Currency",
                    "Period",
                    "Records",
                    "Minimum",
                    "Maximum"
                ],
                salary_rows
            )
            if salary_rows
            else "<p>No salary data available.</p>"
        )

        # Early-career opportunities
        opportunity_rows = []

        for job in data["opportunities"]:

            salary = "Not specified"

            if (
                job["salary_min"] is not None
                or job["salary_max"] is not None
            ):

                low = (
                    f"{float(job['salary_min']):,.0f}"
                    if job["salary_min"] is not None
                    else "?"
                )

                high = (
                    f"{float(job['salary_max']):,.0f}"
                    if job["salary_max"] is not None
                    else "?"
                )

                period = (
                    job["salary_period"] or "Period unspecified"
                )

                salary = (
                    f"{escape(job['salary_currency'] or '')} "
                    f"{low}–{high} "
                    f"({escape(period)})"
                )

            evidence = "; ".join(
                escape(
                    f"{item.evidence_type}: "
                    f"{item.evidence_text or 'Evidence recorded'}"
                )
                for item in job["evidence"]
            ) or "No vacancy-specific evidence recorded"

            link = escape(job["job_url"], quote=True)

            opportunity_rows.append([
                escape(job["title"]),
                escape(job["employer"]),
                escape(job["location"]),
                escape(job["experience"]),
                escape(job["category"]),
                salary,
                escape(job["employer_status"]),
                evidence,
                f'<a href="{link}">View vacancy</a>'
            ])

        opportunities_table = (
            self.make_table(
                [
                    "Job Title",
                    "Employer",
                    "Location",
                    "Experience",
                    "Category",
                    "Salary",
                    "Employer Register Status",
                    "Vacancy Sponsorship Evidence",
                    "Job Link"
                ],
                opportunity_rows
            )
            if opportunity_rows
            else "<p>No early-career opportunities identified.</p>"
        )

        # Weekly baseline skills
        latest_skills = next(
            (
                week["skills"]
                for week in reversed(data["weekly_skill_data"])
                if week["skills"]
            ),
            []
        )

        baseline_table = self.make_table(
            ["Skill", "Vacancies"],
            [
                [
                    escape(item["skill"]),
                    str(item["job_count"])
                ]
                for item in latest_skills[:20]
            ]
        )

        # Week-on-week comparison
        if data["populated_weeks"] < 2:

            trend_message = (
                "Insufficient historical data for genuine "
                "week-on-week comparison. Additional weekly "
                "collections are required."
            )

        else:

            trend_message = (
                f"{data['populated_weeks']} populated "
                "collection weeks available."
            )

        changes = data["weekly_changes"]

        trend_table = (
            self.make_table(
                [
                    "Skill",
                    "Previous",
                    "Current",
                    "Change",
                    "Change %"
                ],
                [
                    [
                        escape(item["skill"]),
                        str(item["previous_count"]),
                        str(item["current_count"]),
                        str(item["change"]),
                        (
                            f"{item['percentage_change']}%"
                            if item["percentage_change"] is not None
                            else "Newly observed"
                        )
                    ]
                    for item in changes[:20]
                ]
            )
            if changes
            else "<p>No valid week-on-week changes available.</p>"
        )

        # Data-quality warnings
        warnings = []

        if data["populated_weeks"] < 2:
            warnings.append(
                "Only one historical collection week is available."
            )

        if data["unknown_experience"]:
            warnings.append(
                f"{data['unknown_experience']} vacancies "
                "have unknown experience levels."
            )

        if data["unclassified"]:
            warnings.append(
                f"{data['unclassified']} vacancies "
                "remain unclassified."
            )

        if data["sponsor_counts"]["possible_match"]:
            warnings.append(
                "Possible employer matches require manual verification."
            )

        if data["sponsorship_evidence_count"] == 0:
            warnings.append(
                "No vacancy-specific sponsorship evidence recorded."
            )

        unspecified = sum(
            item["records"]
            for item in data["salary_summary"]
            if item["period"] == "Not specified"
        )

        if unspecified:
            warnings.append(
                f"{unspecified} salary records have no specified "
                "salary period."
            )

        warning_html = (
            "".join(
                f"<li>{escape(warning)}</li>"
                for warning in warnings
            )
            if warnings
            else "<li>No major data-quality warnings detected.</li>"
        )

        return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">

<meta name="viewport" content="width=device-width, initial-scale=1">

<style>

body {{
    margin: 0;
    padding: 20px;
    background: #f3f5f8;
    font-family: Arial, Helvetica, sans-serif;
    color: #263238;
}}

.container {{
    max-width: 1100px;
    margin: auto;
    background: white;
    padding: 28px;
    border-radius: 10px;
}}

h1 {{
    color: #17365d;
}}

h2 {{
    color: #174a7c;
    border-bottom: 2px solid #e6edf5;
    padding-bottom: 8px;
    margin-top: 30px;
}}

.subtitle {{
    color: #687782;
    font-size: 13px;
}}

.metrics {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin: 24px 0;
}}

.metric {{
    flex: 1;
    min-width: 140px;
    padding: 16px;
    background: #f1f6fc;
    border-radius: 7px;
}}

.metric strong {{
    display: block;
    font-size: 25px;
    color: #174a7c;
}}

.metric span {{
    font-size: 12px;
    color: #687782;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    margin: 14px 0 22px;
    font-size: 12px;
}}

th {{
    background: #eaf1f8;
    text-align: left;
    padding: 10px;
}}

td {{
    border-bottom: 1px solid #e8edf2;
    padding: 9px;
    vertical-align: top;
}}

.notice {{
    background: #fff8e7;
    border-left: 4px solid #d69e27;
    padding: 14px;
    margin: 16px 0;
    font-size: 13px;
}}

.footer {{
    border-top: 1px solid #e6edf5;
    padding-top: 18px;
    margin-top: 30px;
    color: #687782;
    font-size: 11px;
}}

</style>
</head>

<body>

<div class="container">

<h1>UK AI Job Intelligence Report</h1>

<p class="subtitle">
Generated: {escape(generated)}
</p>

<h2>1. Executive Summary</h2>

<div class="metrics">

<div class="metric">
<strong>{data['total_jobs']}</strong>
<span>Total vacancies</span>
</div>

<div class="metric">
<strong>{data['graduate_suitable']}</strong>
<span>Graduate-suitable vacancies</span>
</div>

<div class="metric">
<strong>{data['total_employers_checked']}</strong>
<span>Employers checked</span>
</div>

<div class="metric">
<strong>{data['sponsor_counts']['matched']}</strong>
<span>Exact sponsor-register matches</span>
</div>

</div>

<h2>2. Relevant Early-Career Opportunities</h2>
{opportunities_table}

<h2>3. Employer Sponsorship Overview</h2>
{sponsorship_table}

<div class="notice">
An employer-register match does not confirm that a particular
vacancy offers sponsorship.
</div>

<h2>4. Top 20 Technical Skills</h2>
{skill_table}

<h2>5. Skill Demand by Job Category</h2>
{category_table}

<h2>6. Job Category Distribution</h2>
{category_distribution_table}

<h2>7. Experience-Level Distribution</h2>
{experience_table}

<h2>8. Salary Analysis</h2>
{salary_table}

<h2>9. Latest Weekly Skill Baseline</h2>
{baseline_table}

<h2>10. Week-on-Week Changes</h2>
<div class="notice">
{escape(trend_message)}
</div>
{trend_table}

<h2>11. Data Quality Warnings</h2>
<ul>
{warning_html}
</ul>

<div class="footer">
UK AI Job Intelligence System<br>
Sources: Adzuna UK job search API and UK Home Office
licensed sponsor register.<br>
Automated report generated using the configured
project analytics.
</div>

</div>

</body>
</html>
"""

    # ======================================
    # GENERATE AND SAVE REPORT
    # ======================================

    def generate_report(self):

        html_content = self.build_html_report()

        report_dir = PROJECT_ROOT / "reports"

        report_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        report_path = (
            report_dir /
            "weekly_job_market_report.html"
        )

        report_path.write_text(
            html_content,
            encoding="utf-8"
        )

        print("\nWEEKLY EMAIL REPORT GENERATED")
        print("=" * 45)

        print("Report location:", report_path)

        print(
            "Report size:",
            len(html_content),
            "characters"
        )

        return report_path
