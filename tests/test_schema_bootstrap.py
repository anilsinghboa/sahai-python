from sqlalchemy import create_engine, inspect, text

from modules.common.schema_bootstrap import ensure_required_columns


def test_ensure_required_columns_adds_missing_columns(tmp_path):
    db_path = tmp_path / "schema_bootstrap.db"
    engine = create_engine(f"sqlite:///{db_path}")

    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE customers (id INTEGER PRIMARY KEY, organization_id INTEGER, phone_number TEXT, deleted_at TEXT)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE conversations (id INTEGER PRIMARY KEY, organization_id INTEGER, customer_phone_number TEXT, last_message_at TEXT)"
            )
        )

    ensure_required_columns(engine)

    inspector = inspect(engine)
    customer_columns = {column["name"] for column in inspector.get_columns("customers")}
    conversation_columns = {column["name"] for column in inspector.get_columns("conversations")}

    assert "profile_picture" in customer_columns
    assert "is_starred" in conversation_columns
    assert "starred_at" in conversation_columns
