import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models.user import User
from app.routes.auth import router
from app.utils.password import hash_password


class PasswordAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.session_factory = sessionmaker(bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

        app = FastAPI()
        app.include_router(router)

        def override_get_db():
            db = cls.session_factory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.app = app

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    def setUp(self):
        with self.session_factory() as db:
            for table in reversed(Base.metadata.sorted_tables):
                db.execute(table.delete())
            db.commit()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def test_registration_creates_account_and_duplicate_has_clear_error(self):
        payload = {"name": "Test User", "email": "test@example.com", "password": "password123"}
        response = self.client.post("/api/auth/register", json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("access_token", response.json())

        duplicate_response = self.client.post("/api/auth/register", json=payload)
        self.assertEqual(duplicate_response.status_code, 400)
        self.assertEqual(duplicate_response.json()["detail"], "Email already registered")

    def test_login_returns_token_with_valid_email_and_password(self):
        with self.session_factory() as db:
            db.add(User(name="Test User", email="test@example.com", password_hash=hash_password("password123")))
            db.commit()

        response = self.client.post(
            "/api/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["access_token"])

        invalid_response = self.client.post(
            "/api/auth/login",
            json={"email": "test@example.com", "password": "wrong-password"},
        )
        self.assertEqual(invalid_response.status_code, 401)


if __name__ == "__main__":
    unittest.main()