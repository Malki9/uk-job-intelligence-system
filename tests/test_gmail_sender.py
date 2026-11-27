
import os

from pathlib import Path
from dotenv import load_dotenv

from job_intelligence.reporter.gmail_sender import (
    GmailSender,
    PROJECT_ROOT
)


def test_gmail_sender():

    load_dotenv(PROJECT_ROOT / ".env")

    recipient = os.getenv("REPORT_RECIPIENT")

    if not recipient:
        raise ValueError(
            "REPORT_RECIPIENT missing from .env"
        )

    report_path = (
        PROJECT_ROOT /
        "reports" /
        "weekly_job_market_report.html"
    )

    if not report_path.exists():
        raise FileNotFoundError(
            "Generate the weekly report before sending."
        )

    sender = GmailSender()

    print("\nGMAIL REPORT DELIVERY TEST")
    print("=" * 45)

    print("Sender:", sender.sender_email)
    print("Recipient:", recipient)
    print("Report:", report_path)

    confirmation = input(
        "\nSend the weekly report to this address? (y/n): "
    )

    if confirmation.strip().lower() != "y":

        print("Email sending cancelled.")
        return

    response = sender.send_report(
        report_path=report_path,
        recipient=recipient
    )

    assert response.get("id")

    print("\nGmail integration test PASSED!")


if __name__ == "__main__":
    test_gmail_sender()
