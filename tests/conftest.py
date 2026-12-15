import pytest

from app import create_app
from app.models import User, db


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test",
    })
    with app.app_context():
        u = User(username="student1")
        u.set_password("secret123")
        db.session.add(u)
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username="student1", password="secret123", follow=True):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=follow)
