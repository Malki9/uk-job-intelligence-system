
from pathlib import Path

from job_intelligence.pipeline.weekly_pipeline import (
    WeeklyPipeline
)


def test_weekly_pipeline():

    print("\nStarting weekly pipeline integration test...")

    pipeline = WeeklyPipeline(batch_size=10)

    # Safe report-only execution
    results = pipeline.run()

    report_path = Path(results["report_path"])

    assert report_path.exists()

    content = report_path.read_text(
        encoding="utf-8"
    )

    assert "UK AI Job Intelligence Report" in content

    assert "Data Quality Warnings" in content

    print("\nPIPELINE INTEGRATION RESULTS")
    print("=" * 45)

    print("Report generated:", report_path.exists())
    print("Report location:", report_path)

    print("\nWeekly pipeline integration test PASSED!")


if __name__ == "__main__":
    test_weekly_pipeline()
