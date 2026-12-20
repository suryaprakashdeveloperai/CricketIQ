"""Seed initial leagues and versioned scoring rulesets."""

from app.db.seed import seed_reference_data
from app.db.session import SessionLocal


def main() -> None:
    with SessionLocal() as db:
        result = seed_reference_data(db)
        print(f"Seed complete: {result}")


if __name__ == "__main__":
    main()
