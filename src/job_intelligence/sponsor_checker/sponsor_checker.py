
import csv
import re

from pathlib import Path
from difflib import get_close_matches

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.models import (
    Employer,
    EmployerRegisterMatch
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

REGISTER_PATH = (
    PROJECT_ROOT /
    "data" /
    "reference" /
    "uk_sponsor_register.csv"
)

REGISTER_NAME = "UK Home Office Worker Sponsor Register"

REGISTER_URL = (
    "https://www.gov.uk/government/publications/"
    "register-of-licensed-sponsors-workers"
)


class SponsorChecker:

    def __init__(self, db: Session):
        self.db = db
        self.register = {}

    # ======================================
    # NORMALISE EMPLOYER NAMES
    # ======================================

    @staticmethod
    def normalise_name(name):

        if not name:
            return ""

        name = name.lower().strip()

        name = re.sub(r"[^a-z0-9]", "", name)

        return name

    # ======================================
    # LOAD HOME OFFICE REGISTER
    # ======================================

    def load_register(self):

        if not REGISTER_PATH.exists():
            raise FileNotFoundError(
                f"Sponsor register not found: {REGISTER_PATH}"
            )

        self.register = {}

        with open(
            REGISTER_PATH,
            mode="r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "Organisation Name",
                "Town/City",
                "County",
                "Type & Rating",
                "Route"
            }

            if not required_columns.issubset(
                set(reader.fieldnames or [])
            ):
                raise ValueError(
                    "Unexpected sponsor register CSV structure."
                )

            for row in reader:

                organisation = (
                    row["Organisation Name"] or ""
                ).strip()

                key = self.normalise_name(organisation)

                if not key:
                    continue

                self.register.setdefault(
                    key, []
                ).append(row)

        print(
            f"Home Office register loaded: "
            f"{len(self.register)} unique organisations"
        )

        return len(self.register)

    # ======================================
    # MATCH ONE EMPLOYER
    # ======================================

    def match_employer(self, employer_name):

        key = self.normalise_name(employer_name)

        if not key:
            return {
                "status": "not_found",
                "matched_name": None,
                "details": [],
                "candidate": None
            }

        # Exact match
        if key in self.register:

            return {
                "status": "matched",
                "matched_name": employer_name,
                "details": self.register[key],
                "candidate": None
            }

        # Fuzzy match for manual review only
        candidates = get_close_matches(
            key,
            list(self.register.keys()),
            n=2,
            cutoff=0.88
        )

        if candidates:

            candidate_rows = self.register[candidates[0]]

            return {
                "status": "possible_match",
                "matched_name": None,
                "details": [],
                "candidate": candidate_rows[0][
                    "Organisation Name"
                ]
            }

        return {
            "status": "not_found",
            "matched_name": None,
            "details": [],
            "candidate": None
        }

    # ======================================
    # SAVE EMPLOYER MATCH
    # ======================================

    def save_match(self, employer, result):

        existing = self.db.scalar(
            select(EmployerRegisterMatch).where(
                EmployerRegisterMatch.employer_id == employer.id,
                EmployerRegisterMatch.register_name == REGISTER_NAME
            )
        )

        if existing is None:

            existing = EmployerRegisterMatch(
                employer_id=employer.id,
                register_name=REGISTER_NAME
            )

            self.db.add(existing)

        existing.match_status = result["status"]

        existing.matched_employer_name = (
            result["matched_name"]
        )

        existing.source_url = REGISTER_URL

    # ======================================
    # CHECK ALL EMPLOYERS
    # ======================================

    def check_all_employers(self):

        if not self.register:
            self.load_register()

        employers = self.db.scalars(
            select(Employer).order_by(Employer.id)
        ).all()

        results = {
            "total": len(employers),
            "matched": 0,
            "possible_match": 0,
            "not_found": 0
        }

        for employer in employers:

            result = self.match_employer(
                employer.name
            )

            self.save_match(
                employer,
                result
            )

            results[result["status"]] += 1

            print(
                f"{employer.name}: "
                f"{result['status']}"
            )

            if result["status"] == "matched":

                for row in result["details"]:

                    print(
                        f"  Type: {row['Type & Rating']} | "
                        f"Route: {row['Route']}"
                    )

            elif result["status"] == "possible_match":

                print(
                    f"  Suggested candidate: "
                    f"{result['candidate']}"
                )

        self.db.commit()

        return results
