import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.models.repository import Repository
from app.models.user import User
from app.routes.repository import router
from app.services.semantic_search_service import SemanticSearchService
from app.utils.jwt import create_access_token


class SemanticSearchTests(unittest.TestCase):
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
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.previous_upload_dir = settings.UPLOAD_DIR
        self.previous_index_dir = settings.SEMANTIC_INDEX_DIR
        settings.UPLOAD_DIR = str(Path(self.temporary_directory.name) / "uploads")
        settings.SEMANTIC_INDEX_DIR = str(Path(self.temporary_directory.name) / "indexes")

        with self.session_factory() as db:
            for table in reversed(Base.metadata.sorted_tables):
                db.execute(table.delete())
            self.user = User(
                name="Search Test User",
                email="semantic-search@example.com",
                password_hash="not-used-by-this-test",
            )
            db.add(self.user)
            db.commit()
            db.refresh(self.user)
            self.user_id = self.user.id

        token = create_access_token({"sub": str(self.user_id)})
        self.headers = {"Authorization": f"Bearer {token}"}
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        settings.UPLOAD_DIR = self.previous_upload_dir
        settings.SEMANTIC_INDEX_DIR = self.previous_index_dir
        self.temporary_directory.cleanup()

    @staticmethod
    def _zip_files(files: dict[str, bytes]) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            for path, content in files.items():
                archive.writestr(path, content)
        return buffer.getvalue()

    @classmethod
    def _fixture_zip(cls) -> bytes:
        fixture_root = Path(__file__).resolve().parent / "test_sample"
        files = {
            path.relative_to(fixture_root).as_posix(): path.read_bytes()
            for path in fixture_root.rglob("*")
            if path.is_file()
        }
        return cls._zip_files(files)

    def _upload(self, archive: bytes, filename: str = "semantic-fixture.zip") -> int:
        response = self.client.post(
            "/api/repository/upload",
            files={"file": (filename, archive, "application/zip")},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["repository_id"]

    def _search(self, repository_id: int, query: str, top_k: int = 10):
        return self.client.post(
            f"/api/repository/{repository_id}/semantic-search",
            json={"query": query, "top_k": top_k},
            headers=self.headers,
        )

    def test_uploaded_repository_search_returns_ast_chunks_and_exact_lines(self):
        repository_id = self._upload(self._fixture_zip())

        traversal_response = self.client.get(
            f"/api/repository/{repository_id}/file-content",
            params={"path": "../outside.txt"},
            headers=self.headers,
        )
        self.assertEqual(traversal_response.status_code, 400)

        scan_response = self.client.get(
            f"/api/repository/{repository_id}/scan",
            headers=self.headers,
        )
        metadata_response = self.client.get(
            f"/api/repository/{repository_id}/metadata",
            headers=self.headers,
        )
        self.assertEqual(scan_response.status_code, 200, scan_response.text)
        self.assertGreater(scan_response.json()["python"], 0)
        self.assertEqual(metadata_response.status_code, 200, metadata_response.text)
        self.assertTrue(metadata_response.json()["ast_metadata"])

        first_index = self.client.post(
            f"/api/repository/{repository_id}/semantic-index",
            headers=self.headers,
        )
        self.assertEqual(first_index.status_code, 200, first_index.text)
        self.assertTrue(first_index.json()["reindexed"])
        self.assertGreater(first_index.json()["indexed_chunks"], 0)

        second_index = self.client.post(
            f"/api/repository/{repository_id}/semantic-index",
            headers=self.headers,
        )
        self.assertEqual(second_index.status_code, 200, second_index.text)
        self.assertFalse(second_index.json()["reindexed"])

        expected_paths = {
            "Where is JWT authentication implemented?": "backend/auth.py",
            "Which file establishes the database connection?": "backend/database.py",
        }
        for query, expected_path in expected_paths.items():
            with self.subTest(query=query):
                response = self._search(repository_id, query)
                self.assertEqual(response.status_code, 200, response.text)
                results = response.json()["results"]
                self.assertTrue(results)
                self.assertIn("strongest match", response.json()["answer"])
                matching_results = [item for item in results if item["relative_path"] == expected_path]
                self.assertTrue(matching_results, [item["relative_path"] for item in results])

                result = matching_results[0]
                source_path = Path(__file__).resolve().parent / "test_sample" / expected_path
                source_lines = source_path.read_text(encoding="utf-8").splitlines()
                expected_snippet = "\n".join(source_lines[result["start_line"] - 1:result["end_line"]])
                self.assertEqual(result["snippet"], expected_snippet)
                self.assertGreaterEqual(result["start_line"], 1)
                self.assertGreaterEqual(result["end_line"], result["start_line"])
                self.assertIsInstance(result["score"], float)
                self.assertGreaterEqual(result["score"], -1.0)
                self.assertLessEqual(result["score"], 1.0)

    def test_empty_query_and_repository_without_supported_code(self):
        repository_id = self._upload(self._zip_files({
            "notes.txt": b"This is intentionally unsupported content.",
            "image.bin": b"\x00\x01\x02",
            "node_modules/example/index.py": b"def generated_dependency():\n    return True\n",
            ".git/hooks/example.py": b"def hidden_git_code():\n    return True\n",
            "package-lock.json": b"{\"name\": \"generated-lockfile\"}",
        }), "unsupported.zip")

        empty_response = self._search(repository_id, " ")
        self.assertEqual(empty_response.status_code, 422)

        index_response = self.client.post(
            f"/api/repository/{repository_id}/semantic-index",
            headers=self.headers,
        )
        self.assertEqual(index_response.status_code, 200, index_response.text)
        self.assertEqual(index_response.json()["indexed_chunks"], 0)
        self.assertEqual(index_response.json()["searchable_files"], 0)

        search_response = self._search(repository_id, "Where is authentication handled?")
        self.assertEqual(search_response.status_code, 200, search_response.text)
        self.assertEqual(search_response.json()["results"], [])
        self.assertIn("No searchable code", search_response.json()["message"])

    def test_secret_values_are_redacted_before_chunk_metadata_is_created(self):
        chunks = SemanticSearchService._make_chunks(
            "backend/settings.py",
            'JWT_SECRET = "short-secret"\n'
            'SECRET_KEY = "another-short-secret"\n'
            'OPENAI_API_KEY = "provider-api-key-value"\n'
            'GITHUB_TOKEN = "provider-github-token-value"\n'
            'os.environ["OPENAI_API_KEY"] = "environment-api-key-value"\n'
            'API_KEY = "example-private-api-key-value"\n'
            'DATABASE_URL = "postgresql://service:db-password@localhost/app"\n',
        )
        combined = "\n".join(chunk["snippet"] + chunk["embedding_text"] for chunk in chunks)
        self.assertNotIn("short-secret", combined)
        self.assertNotIn("another-short-secret", combined)
        self.assertNotIn("provider-api-key-value", combined)
        self.assertNotIn("provider-github-token-value", combined)
        self.assertNotIn("environment-api-key-value", combined)
        self.assertNotIn("example-private-api-key-value", combined)
        self.assertNotIn("db-password", combined)
        self.assertIn("[REDACTED]", combined)

    def test_missing_vector_file_is_rebuilt_and_repository_access_is_scoped(self):
        repository_id = self._upload(self._fixture_zip())
        index_response = self.client.post(
            f"/api/repository/{repository_id}/semantic-index",
            headers=self.headers,
        )
        self.assertEqual(index_response.status_code, 200, index_response.text)

        vector_path = (
            Path(settings.SEMANTIC_INDEX_DIR)
            / f"repository_{repository_id}"
            / "vectors.faiss"
        )
        self.assertTrue(vector_path.is_file())
        vector_path.unlink()

        rebuilt = self._search(repository_id, "Find the JWT token function.")
        self.assertEqual(rebuilt.status_code, 200, rebuilt.text)
        self.assertTrue(rebuilt.json()["reindexed"])
        self.assertTrue(vector_path.is_file())

        with self.session_factory() as db:
            other_user = User(
                name="Other User",
                email="other-search-user@example.com",
                password_hash="not-used-by-this-test",
            )
            db.add(other_user)
            db.commit()
            db.refresh(other_user)
            other_token = create_access_token({"sub": str(other_user.id)})

        denied = self.client.post(
            f"/api/repository/{repository_id}/semantic-index",
            headers={"Authorization": f"Bearer {other_token}"},
        )
        self.assertEqual(denied.status_code, 404)


if __name__ == "__main__":
    unittest.main()