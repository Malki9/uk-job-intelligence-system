
import os
import base64

from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage

from dotenv import load_dotenv

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


PROJECT_ROOT = Path(__file__).resolve().parents[3]

CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"

TOKEN_PATH = PROJECT_ROOT / "data" / "gmail_token.json"

load_dotenv(PROJECT_ROOT / ".env")

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]


class GmailSender:

    def __init__(self):

        self.sender_email = os.getenv("GMAIL_SENDER")

        if not self.sender_email:
            raise ValueError(
                "GMAIL_SENDER missing from .env"
            )

    # ======================================
    # AUTHENTICATION
    # ======================================

    def authenticate(self):

        creds = None

        if TOKEN_PATH.exists():

            creds = Credentials.from_authorized_user_file(
                str(TOKEN_PATH),
                SCOPES
            )

        if creds and creds.expired:

            if creds.refresh_token:
                creds.refresh(Request())
            else:
                creds = None

        if not creds or not creds.valid:

            if not CREDENTIALS_PATH.exists():

                raise FileNotFoundError(
                    "credentials.json not found in project root."
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH),
                SCOPES
            )

            creds = flow.run_local_server(
                port=0,
                access_type="offline",
                prompt="consent"
            )

        TOKEN_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        TOKEN_PATH.write_text(
            creds.to_json(),
            encoding="utf-8"
        )

        service = build(
            "gmail",
            "v1",
            credentials=creds
        )

        return service

    # ======================================
    # SEND HTML REPORT
    # ======================================

    def send_report(
        self,
        report_path,
        recipient,
        subject=None
    ):

        report_path = Path(report_path)

        if not report_path.is_absolute():
            report_path = PROJECT_ROOT / report_path

        if not report_path.exists():

            raise FileNotFoundError(
                f"Report not found: {report_path}"
            )

        html_content = report_path.read_text(
            encoding="utf-8"
        )

        if subject is None:

            subject = (
                "UK AI Job Intelligence Report - "
                + datetime.now(timezone.utc).strftime(
                    "%d %B %Y"
                )
            )

        message = EmailMessage()

        message["To"] = recipient
        message["From"] = self.sender_email
        message["Subject"] = subject

        message.set_content(
            "Your weekly UK AI Job Intelligence Report "
            "is available in HTML format. "
            "Please open this email in an HTML-compatible email client."
        )

        message.add_alternative(
            html_content,
            subtype="html"
        )

        encoded_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("utf-8")

        service = self.authenticate()

        try:

            response = (
                service.users()
                .messages()
                .send(
                    userId="me",
                    body={"raw": encoded_message}
                )
                .execute()
            )

            print("\nEMAIL SENT SUCCESSFULLY")
            print("=" * 40)

            print("Recipient:", recipient)
            print("Message ID:", response["id"])

            return response

        except HttpError as error:

            print("Gmail API error:", error)
            raise
