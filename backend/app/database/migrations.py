from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def run_schema_migrations(engine: Engine) -> None:
    """
    Lightweight, idempotent column migration for existing SQLite/PostgreSQL databases
    so existing data is preserved across upgrades.
    """
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    alter_statements = []
    if "users" in tables:
        cols = {c["name"] for c in inspector.get_columns("users")}
        if "email_verified" not in cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN email_verified BOOLEAN DEFAULT 0")
        if "terms_accepted_at" not in cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN terms_accepted_at DATETIME")
        if "preferences" not in cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN preferences JSON DEFAULT '{}'")

    if "incidents" in tables:
        cols = {c["name"] for c in inspector.get_columns("incidents")}
        if "user_id" not in cols:
            alter_statements.append("ALTER TABLE incidents ADD COLUMN user_id INTEGER")

    if alter_statements:
        with engine.begin() as conn:
            for stmt in alter_statements:
                conn.execute(text(stmt))
