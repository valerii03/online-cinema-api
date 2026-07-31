import os
os.environ["DATABASE_URL"] = "sqlite:///./test_online_cinema.db"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, SessionLocal, engine
from app.main import app
from app.models import Movie, User, UserRole
from app.core.security import hash_password


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def active_user():
    with SessionLocal() as db:
        user = User(email="user@example.com", hashed_password=hash_password("Strong123"), is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


@pytest.fixture
def moderator():
    with SessionLocal() as db:
        user = User(email="mod@example.com", hashed_password=hash_password("Strong123"), is_active=True, role=UserRole.MODERATOR)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


@pytest.fixture
def movie():
    with SessionLocal() as db:
        movie = Movie(name="Interstellar", year=2014, duration=169, imdb=8.7,
                      description="A science fiction space exploration movie.", price=9.99,
                      genre="Sci-Fi", director="Christopher Nolan", actors="Matthew McConaughey")
        db.add(movie)
        db.commit()
        db.refresh(movie)
        return movie.id


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "Strong123"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
