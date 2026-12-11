"""Non-destructive database schema initialization helper."""

from app.core.database import engine
from app.models import Base


def init_schema() -> None:
    """Create missing tables/indexes safely without dropping or overwriting existing data."""
    Base.metadata.create_all(bind=engine, checkfirst=True)


if __name__ == "__main__":
    init_schema()
    print("Schema initialization complete (existing tables and records preserved).")
