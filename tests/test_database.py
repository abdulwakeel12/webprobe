from sqlalchemy import text, inspect


def test_database_connection(db_session):

    database_name = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert database_name == "webprobe_test"


def test_database_tables(db_session):

    inspector = inspect(db_session.get_bind())

    tables = inspector.get_table_names()

    assert "users" in tables
    assert "projects" in tables
    assert "test_runs" in tables
    assert "test_results" in tables