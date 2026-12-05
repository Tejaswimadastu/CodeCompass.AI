import importlib.util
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
from app.routes.documentation import router
from app.utils.jwt import create_access_token


class DocumentationTests(unittest.TestCase):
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
        self.previous_documentation_dir = settings.DOCUMENTATION_DIR
        settings.DOCUMENTATION_DIR = str(Path(self.temporary_directory.name) / "documentation")
        self.repository_root = Path(self.temporary_directory.name) / "repository"
        self.repository_root.mkdir()
        (self.repository_root / "README.md").write_text(
            "# Task Organizer\nRepository for organizing team tasks.\n\n"
            "## Installation\n\n"
            "Run `python app.py` after installing the requirements.\n",
            encoding="utf-8",
        )
        (self.repository_root / "requirements.txt").write_text(
            "fastapi>=0.100\nsqlalchemy>=2.0\n",
            encoding="utf-8",
        )
        (self.repository_root / "api.py").write_text(
            "from fastapi import APIRouter\n"
            "router = APIRouter()\n"
            "@router.get('/tasks')\n"
            "def list_tasks():\n"
            "    return []\n",
            encoding="utf-8",
        )
        (self.repository_root / "settings.py").write_text(
            'DATABASE_PASSWORD = "never-include-this-secret"\n',
            encoding="utf-8",
        )
        with self.session_factory() as db:
            for table in reversed(Base.metadata.sorted_tables):
                db.execute(table.delete())
            user = User(name="Documentation User", email="docs@example.test", password_hash="unused")
            db.add(user)
            db.commit()
            db.refresh(user)
            self.user_id = user.id
            repository = Repository(
                user_id=user.id,
                repository_name="Task Organizer",
                status="scanned",
                extracted_path=str(self.repository_root),
                total_files=4,
                total_folders=0,
                python_files=2,
                javascript_files=0,
                java_files=0,
                react_files=0,
                ast_metadata=[{
                    "file_name": "api.py",
                    "functions": [{
                        "name": "list_tasks",
                        "start_line": 4,
                        "end_line": 5,
                        "file_name": "api.py",
                        "docstring": "",
                    }],
                    "classes": [],
                    "imports": ["fastapi.APIRouter"],
                }],
            )
            db.add(repository)
            db.commit()
            db.refresh(repository)
            self.repository_id = repository.id
        self.client = TestClient(self.app)
        token = create_access_token({"sub": str(self.user_id)})
        self.headers = {"Authorization": f"Bearer {token}"}

    def tearDown(self):
        self.client.close()
        settings.DOCUMENTATION_DIR = self.previous_documentation_dir
        self.temporary_directory.cleanup()

    def test_analysis_is_grounded_and_redacts_secrets(self):
        response = self.client.post(
            f"/api/documentation/analyze/{self.repository_id}",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["repository_name"], "Task Organizer")
        self.assertIn("FastAPI", body["frameworks_and_libraries"])
        self.assertTrue(any("GET /tasks" in endpoint for endpoint in body["api_endpoints"]))
        self.assertIn("python app.py", body["setup_instructions"])
        self.assertNotIn("never-include-this-secret", str(body))

    def test_builtin_draft_edits_and_section_regeneration_preserve_other_edits(self):
        created = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={
                "mode": "built_in",
                "style": "academic",
                "details": {"project_title": "Task Organizer Report"},
            },
            headers=self.headers,
        )
        self.assertEqual(created.status_code, 200, created.text)
        draft = created.json()
        abstract = next(item for item in draft["sections"] if item["id"] == "abstract")
        abstract["content"] = "AUTHOR EDIT: verified project summary."
        updated = self.client.put(
            f"/api/documentation/draft/{draft['draft_id']}",
            json={"sections": draft["sections"]},
            headers=self.headers,
        )
        self.assertEqual(updated.status_code, 200, updated.text)

        regenerated = self.client.post(
            f"/api/documentation/draft/{draft['draft_id']}/regenerate/1.1",
            headers=self.headers,
        )
        self.assertEqual(regenerated.status_code, 200, regenerated.text)
        sections = {item["id"]: item["content"] for item in regenerated.json()["sections"]}
        self.assertEqual(sections["abstract"], "AUTHOR EDIT: verified project summary.")
        self.assertIn("Task Organizer", sections["1.1"])

    def test_technical_style_uses_technical_document_sections(self):
        response = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={"mode": "built_in", "style": "technical", "details": {}},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        section_titles = [item["title"] for item in response.json()["sections"]]
        self.assertIn("System Architecture", section_titles)
        self.assertIn("API and Interfaces", section_titles)
        self.assertNotIn("Certificate", section_titles)

    def test_invalid_template_and_unauthorized_repository_are_rejected(self):
        invalid_template = self.client.post(
            "/api/documentation/upload-template",
            data={"repository_id": str(self.repository_id)},
            files={"file": ("template.docx", b"not a docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=self.headers,
        )
        self.assertEqual(invalid_template.status_code, 400)

        other_token = create_access_token({"sub": str(self.user_id + 9999)})
        denied = self.client.post(
            f"/api/documentation/analyze/{self.repository_id}",
            headers={"Authorization": f"Bearer {other_token}"},
        )
        self.assertEqual(denied.status_code, 401)

    @unittest.skipUnless(importlib.util.find_spec("pymupdf"), "PyMuPDF is installed from requirements.txt")
    def test_pdf_template_download_keeps_template_and_appends_team_report(self):
        import pymupdf as fitz

        template_document = fitz.open()
        template_page = template_document.new_page()
        template_page.insert_text((72, 72), "PROJECT REPORT TEMPLATE")
        template_page.insert_text((72, 96), "[Project Title]")
        template_data = template_document.tobytes()
        template_document.close()

        upload = self.client.post(
            "/api/documentation/upload-template",
            data={"repository_id": str(self.repository_id)},
            files={"file": ("college-template.pdf", template_data, "application/pdf")},
            headers=self.headers,
        )
        self.assertEqual(upload.status_code, 200, upload.text)
        self.assertEqual(upload.json()["output_format"], "pdf")

        generated = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={
                "mode": "custom_template",
                "template_id": upload.json()["template_id"],
                "details": {
                    "project_title": "Team Project Report",
                    "student_names": "Alice Example\nBob Example",
                },
            },
            headers=self.headers,
        )
        self.assertEqual(generated.status_code, 200, generated.text)
        finalized = self.client.post(
            f"/api/documentation/finalize/{generated.json()['draft_id']}",
            headers=self.headers,
        )
        self.assertEqual(finalized.status_code, 200, finalized.text)
        self.assertEqual(finalized.json()["output_format"], "pdf")

        download = self.client.get(finalized.json()["download_url"], headers=self.headers)
        self.assertEqual(download.status_code, 200, download.text)
        result = fitz.open(stream=download.content, filetype="pdf")
        self.assertGreater(result.page_count, 1)
        report_text = "\n".join(page.get_text() for page in result)
        self.assertIn("PROJECT REPORT TEMPLATE", report_text)
        self.assertIn("Team Project Report", report_text)
        self.assertIn("Alice Example", report_text)
        self.assertIn("Bob Example", report_text)
        result.close()

    def test_repository_with_no_supported_files_reports_missing_evidence(self):
        for path in self.repository_root.iterdir():
            path.unlink()
        response = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={"mode": "built_in", "style": "academic", "details": {}},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["analysis"]["analyzed_files"], 0)
        self.assertTrue(response.json()["warnings"])

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx is installed from requirements.txt")
    def test_builtin_document_is_a_readable_editable_docx_download(self):
        created = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={"mode": "built_in", "style": "academic", "details": {}},
            headers=self.headers,
        )
        self.assertEqual(created.status_code, 200, created.text)
        draft_id = created.json()["draft_id"]
        finalized = self.client.post(
            f"/api/documentation/finalize/{draft_id}",
            headers=self.headers,
        )
        self.assertEqual(finalized.status_code, 200, finalized.text)
        download = self.client.get(finalized.json()["download_url"], headers=self.headers)
        self.assertEqual(download.status_code, 200, download.text)
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(download.content)))
        from docx import Document
        document = Document(io.BytesIO(download.content))
        self.assertTrue(any("Task Organizer" in paragraph.text for paragraph in document.paragraphs))

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx is installed from requirements.txt")
    def test_custom_template_is_preserved_and_filled(self):
        from docx import Document
        template_buffer = io.BytesIO()
        template_document = Document()
        template_document.add_heading("Project Overview", level=1)
        template_document.add_paragraph("[Project details]")
        template_document.sections[0].header.paragraphs[0].text = "College template header"
        template_document.save(template_buffer)

        upload = self.client.post(
            "/api/documentation/upload-template",
            data={"repository_id": str(self.repository_id)},
            files={
                "file": (
                    "college-template.docx",
                    template_buffer.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            headers=self.headers,
        )
        self.assertEqual(upload.status_code, 200, upload.text)

        generated = self.client.post(
            f"/api/documentation/generate-draft/{self.repository_id}",
            json={
                "mode": "custom_template",
                "style": "academic",
                "template_id": upload.json()["template_id"],
                "details": {},
            },
            headers=self.headers,
        )
        self.assertEqual(generated.status_code, 200, generated.text)
        finalized = self.client.post(
            f"/api/documentation/finalize/{generated.json()['draft_id']}",
            headers=self.headers,
        )
        self.assertEqual(finalized.status_code, 200, finalized.text)
        download = self.client.get(finalized.json()["download_url"], headers=self.headers)
        self.assertEqual(download.status_code, 200, download.text)
        document = Document(io.BytesIO(download.content))
        self.assertEqual(document.sections[0].header.paragraphs[0].text, "College template header")
        self.assertTrue(any("scanned repository" in paragraph.text for paragraph in document.paragraphs))


if __name__ == "__main__":
    unittest.main()
