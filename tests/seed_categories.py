
from sqlalchemy import select

from job_intelligence.database.connection import SessionLocal
from job_intelligence.database.models import Category


CATEGORIES = [
    {
        "category_name": "AI Engineering",
        "description": "Artificial Intelligence engineering and AI software development roles."
    },
    {
        "category_name": "Machine Learning Engineering",
        "description": "Machine learning model development, deployment and engineering roles."
    },
    {
        "category_name": "Data Science",
        "description": "Data science, statistical modelling and predictive analytics roles."
    },
    {
        "category_name": "Generative AI Engineering",
        "description": "Generative AI application development and engineering roles."
    },
    {
        "category_name": "LLM Engineering",
        "description": "Large Language Model development, fine-tuning and application engineering roles."
    },
    {
        "category_name": "AI Automation Engineering",
        "description": "AI-powered workflow automation, intelligent agents and process automation roles."
    }
]


def seed_categories():

    db = SessionLocal()

    try:

        created = 0
        existing = 0

        for category_data in CATEGORIES:

            category = db.scalar(
                select(Category).where(
                    Category.category_name ==
                    category_data["category_name"]
                )
            )

            if category:
                existing += 1
                print(
                    f"Already exists: "
                    f"{category_data['category_name']}"
                )
                continue

            category = Category(**category_data)

            db.add(category)
            created += 1

            print(
                f"Created: {category_data['category_name']}"
            )

        db.commit()

        print("\nCATEGORY REGISTRATION SUMMARY")
        print("=" * 40)
        print("New categories:", created)
        print("Existing categories:", existing)

        all_categories = db.scalars(
            select(Category).order_by(Category.id)
        ).all()

        print("\nREGISTERED CATEGORIES")

        for category in all_categories:
            print(
                f"{category.id}. {category.category_name}"
            )

        print("\nCategory registration completed!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_categories()
