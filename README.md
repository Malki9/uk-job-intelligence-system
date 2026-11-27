# 🇬🇧 UK AI Job Intelligence System

An AI-powered job market intelligence platform that collects UK job vacancies, analyses technical skills, identifies experience requirements, checks employer sponsorship eligibility and generates automated weekly job market reports.

## 📌 Project Overview

The UK AI Job Intelligence System is designed to help identify relevant early-career opportunities in the UK AI and technology job market.

The system automates job collection, vacancy analysis, skill extraction, experience classification, employer sponsorship checks and weekly market trend analysis.

It combines Python-based data processing, Generative AI and historical job market data to transform job vacancies into actionable career intelligence.

## 🎯 Key Features

- **Automated Job Collection:** Retrieves UK job vacancies through the Adzuna API across six job categories.
- **AI-Powered Job Analysis:** Uses Google's Gemini API to extract relevant information and technical skills from job descriptions.
- **Skill Normalisation:** Standardises similar technical skills to improve the accuracy of skill-demand analysis.
- **Experience Classification:** Categorises vacancies into graduate, internship, entry-level, junior, mid-level and senior opportunities.
- **Visa Sponsorship Verification:** Checks employers against the UK Home Office Register of Licensed Sponsors.
- **Historical Vacancy Tracking:** Maintains vacancy snapshots to support historical analysis and salary tracking.
- **Skill Demand Analysis:** Identifies the most frequently requested technical skills across job categories.
- **Weekly Market Analysis:** Examines changes in vacancy numbers, skill demand and salary trends over time.
- **Automated Reporting:** Generates structured HTML reports containing job opportunities and market intelligence.
- **Email Integration:** Uses the Gmail API to deliver weekly job market reports automatically.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Job Data Source | Adzuna API |
| AI Processing | Google Gemini API |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Processing | Pandas |
| Email Delivery | Gmail API |
| Authentication | Google OAuth 2.0 |
| Automation | Windows Task Scheduler / GitHub Actions (planned) |
| Development Environment | Windows 11, VS Code |

## 🏗️ System Architecture

The system follows a modular architecture consisting of the following components:

1. **Job Collector:** Retrieves vacancies from the Adzuna API.
2. **Job Processor:** Extracts job information using Gemini.
3. **Skill Analyser:** Normalises technical skills and calculates skill demand.
4. **Experience Analyser:** Classifies vacancies according to experience requirements.
5. **Sponsor Checker:** Verifies employers against the UK Home Office sponsor register.
6. **Historical Data Manager:** Maintains vacancy snapshots and historical records.
7. **Market Analyser:** Evaluates weekly vacancy, skill-demand and salary trends.
8. **Report Generator:** Creates the weekly HTML market intelligence report.
9. **Email Sender:** Delivers the generated report through Gmail.

## 📊 Weekly Report Contents

The generated weekly report includes:

- Executive summary
- Relevant early-career AI and technology vacancies
- Job titles, employers and locations
- Experience-level distribution
- Employer sponsorship overview
- Top 20 technical skills in demand
- Skill demand by job category
- Salary analysis
- Week-on-week skill-demand changes
- Data quality warnings and incomplete pipeline information

## 📁 Project Structure

```text
uk-job-intelligence-system/
│
├── src/
│   └── job_intelligence/
│       ├── analyser/
│       ├── collector/
│       ├── config/
│       ├── database/
│       ├── extractor/
│       ├── monitoring/
│       ├── pipeline/
│       ├── processor/
│       ├── reporter/
│       └── sponsor_checker/
│
├── data/
│   └── reference/
│       └── uk_sponsor_register.csv
│
├── tests/
│
├── reports/
├── logs/
│
├── requirements.txt
├── run_weekly_pipeline.bat
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Malki9/uk-job-intelligence-system.git
cd uk-job-intelligence-system
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure API credentials

Configure the required Adzuna and Gemini API credentials and Google OAuth credentials locally, following the application's configuration requirements.

Do not upload API keys, OAuth credentials or authentication tokens to GitHub.

### 6. Run the weekly pipeline

```powershell
.\run_weekly_pipeline.bat
```

Refer to the pipeline's available command-line options for individual processing stages.

## 🧪 Testing

The project includes tests for its major components, including:

- Skill analysis
- Experience classification
- Sponsorship verification
- Vacancy snapshot creation
- Weekly market analysis
- Report generation
- Gmail integration
- Retry logic
- Full pipeline validation

Run individual tests using:

```bash
python tests/test_skill_analyser.py
```

## 🔄 Automation

The system is designed to execute automatically on a weekly schedule.

The automated workflow includes:

1. Collect new vacancies.
2. Process and analyse job descriptions.
3. Extract and normalise technical skills.
4. Classify experience requirements.
5. Check employer sponsorship information.
6. Update historical vacancy records.
7. Generate weekly market intelligence.
8. Create the HTML report.
9. Deliver the report through Gmail.

## 🔐 Data Security

Sensitive information is excluded from version control, including:

- API credentials
- Environment variables
- Google OAuth tokens
- Local SQLite databases
- Generated reports and logs

## 🚀 Project Status

The core data collection, AI processing, analytical components, historical tracking, sponsorship checking, reporting and Gmail integration have been implemented and tested.

The next development milestone is completing and validating GitHub Actions scheduling using a Windows self-hosted runner.

## 👩‍💻 Author

Developed as an individual AI-powered job market intelligence project, combining Python development, Generative AI, data engineering and market analytics.

**GitHub Repository:** https://github.com/Malki9/uk-job-intelligence-system

---

*This project is intended for research, learning and personal UK job market intelligence.*
