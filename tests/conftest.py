import pytest
from sqlalchemy.orm import Session

from app.database import engine


@pytest.fixture
def db():
    """
    Сессия для теста. Транзакция в конце откатывается
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()
