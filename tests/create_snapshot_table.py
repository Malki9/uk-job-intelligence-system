
from sqlalchemy import inspect

from job_intelligence.database.connection import (
    Base,
    engine
)

# Import models so SQLAlchemy registers them
from job_intelligence.database import models


def create_snapshot_table():

    print("\nCreating vacancy snapshot table...")

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    if "vacancy_snapshots" in tables:

        print("Vacancy snapshots table created successfully!")

        columns = inspector.get_columns("vacancy_snapshots")

        print("\nTABLE COLUMNS")
        print("=" * 40)

        for column in columns:
            print(column["name"], "-", column["type"])

    else:
        raise RuntimeError(
            "Vacancy snapshots table was not created."
        )

    print("\nAll existing database tables preserved.")
    

if __name__ == "__main__":
    create_snapshot_table()
