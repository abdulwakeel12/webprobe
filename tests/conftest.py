from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import get_db
import pytest

from sqlalchemy import text
from backend.app.database import Base
from backend.app import models
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database import DATABASE_URL


TEST_DATABASE_URL = DATABASE_URL.set(
    database="webprobe_test"
)

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)

@pytest.fixture
def db_session():

    with test_engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != "webprobe_test":
            raise RuntimeError("Unsafe test database")

    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db

    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)