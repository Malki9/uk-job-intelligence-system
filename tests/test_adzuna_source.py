from job_intelligence.database.connection import (
    Base,
    engine,
    SessionLocal
)

from job_intelligence.database.repository import JobRepository


def test_adzuna_registration():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        repository = JobRepository(db)

        adzuna = repository.get_or_create_source(
            source_name="Adzuna",
            source_type="Job API",
            source_url="https://www.adzuna.co.uk/"
        )

        db.commit()

        print("\nAdzuna registered successfully!")
        print("Source ID:", adzuna.id)
        print("Source name:", adzuna.source_name)
        print("Source type:", adzuna.source_type)
        print("Source URL:", adzuna.source_url)
        print("Active:", adzuna.is_active)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_adzuna_registration()