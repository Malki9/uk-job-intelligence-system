
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database.models import (
    Skill,
    JobAnalysisSkill
)


class SkillNormaliser:

    # ======================================
    # SKILL ALIAS MAPPING
    # ======================================

    SKILL_ALIASES = {

        # Artificial Intelligence
        "ai": "Artificial Intelligence",
        "artificial intelligence": "Artificial Intelligence",

        # Machine Learning
        "ml": "Machine Learning",
        "machine learning": "Machine Learning",

        # Large Language Models
        "llm": "Large Language Models",
        "llms": "Large Language Models",
        "large language model": "Large Language Models",
        "large language models": "Large Language Models",

        # Generative AI
        "genai": "Generative AI",
        "gen ai": "Generative AI",
        "generative ai": "Generative AI",

        # Python
        "python": "Python",
        "python 3": "Python",
        "python3": "Python",

        # Power BI
        "powerbi": "Power BI",
        "power bi": "Power BI",
    }

    def __init__(self, db: Session):
        self.db = db

    # ======================================
    # GET CANONICAL SKILL NAME
    # ======================================

    @classmethod
    def get_canonical_name(cls, skill_name):

        cleaned_name = " ".join(skill_name.split())

        return cls.SKILL_ALIASES.get(
            cleaned_name.casefold(),
            cleaned_name
        )

    # ======================================
    # GROUP EXISTING SKILLS
    # ======================================

    def get_skill_groups(self):

        skills = self.db.scalars(
            select(Skill).order_by(Skill.id)
        ).all()

        groups = defaultdict(list)

        for skill in skills:

            canonical_name = self.get_canonical_name(
                skill.skill_name
            )

            groups[canonical_name.casefold()].append(
                skill
            )

        return groups

    # ======================================
    # PREVIEW NORMALISATION
    # ======================================

    def preview_normalisation(self):

        groups = self.get_skill_groups()

        changes = []

        for group in groups.values():

            canonical_name = self.get_canonical_name(
                group[0].skill_name
            )

            original_names = [
                skill.skill_name
                for skill in group
            ]

            needs_change = (
                len(group) > 1
                or group[0].skill_name != canonical_name
            )

            if needs_change:

                changes.append({
                    "canonical_name": canonical_name,
                    "original_names": original_names,
                    "records": len(group)
                })

        print("\nSKILL NORMALISATION PREVIEW")
        print("=" * 55)

        print("Current unique skills:", sum(
            len(group) for group in groups.values()
        ))

        print("Normalisation groups:", len(changes))

        for change in changes:

            print(
                f"\n{change['original_names']} "
                f"-> {change['canonical_name']}"
            )

        print("\nNo database changes have been made.")

        return changes

    # ======================================
    # MERGE SKILL RELATIONSHIPS
    # ======================================

    def merge_skill(self, source_skill, target_skill):

        associations = self.db.scalars(
            select(JobAnalysisSkill).where(
                JobAnalysisSkill.skill_id == source_skill.id
            )
        ).all()

        moved = 0
        duplicates_removed = 0

        for association in associations:

            existing = self.db.scalar(
                select(JobAnalysisSkill).where(
                    JobAnalysisSkill.analysis_id
                    == association.analysis_id,

                    JobAnalysisSkill.skill_id
                    == target_skill.id,

                    JobAnalysisSkill.skill_type
                    == association.skill_type
                )
            )

            if existing:

                self.db.delete(association)
                duplicates_removed += 1

            else:

                association.skill_id = target_skill.id
                moved += 1

        self.db.flush()

        self.db.delete(source_skill)

        return {
            "moved": moved,
            "duplicates_removed": duplicates_removed
        }

    # ======================================
    # APPLY NORMALISATION
    # ======================================

    def normalise_skills(self, apply=False):

        if not apply:

            return self.preview_normalisation()

        groups = self.get_skill_groups()

        results = {
            "original_skills": sum(
                len(group) for group in groups.values()
            ),
            "normalised_skills": 0,
            "merged_records": 0,
            "relationships_moved": 0,
            "duplicate_relationships_removed": 0
        }

        try:

            for group in groups.values():

                canonical_name = self.get_canonical_name(
                    group[0].skill_name
                )

                # Prefer an existing canonical record
                target_skill = next(
                    (
                        skill for skill in group
                        if skill.skill_name.strip().casefold()
                        == canonical_name.casefold()
                    ),
                    group[0]
                )

                # Standardise the target's display name
                target_skill.skill_name = canonical_name

                # Merge all other skill records
                for source_skill in group:

                    if source_skill.id == target_skill.id:
                        continue

                    merge_results = self.merge_skill(
                        source_skill,
                        target_skill
                    )

                    results["merged_records"] += 1

                    results["relationships_moved"] += (
                        merge_results["moved"]
                    )

                    results["duplicate_relationships_removed"] += (
                        merge_results["duplicates_removed"]
                    )

                results["normalised_skills"] += 1

            self.db.commit()

            print("\nSKILL NORMALISATION COMPLETED")
            print("=" * 55)

            for key, value in results.items():
                print(f"{key}: {value}")

            return results

        except Exception:

            self.db.rollback()
            raise
