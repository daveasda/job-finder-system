from db import engine
from models import Base


def migrate() -> None:
    # Recreate schema to ensure model/table definitions match exactly.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("Migration complete: users, skills, activities tables recreated.")


if __name__ == "__main__":
    migrate()
