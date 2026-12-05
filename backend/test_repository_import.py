import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi import HTTPException

from app.config import settings
from app.services.repository_service import RepositoryService


class GitHubImportTests(unittest.TestCase):
    def setUp(self):
        self.previous_upload_dir = settings.UPLOAD_DIR
        self.temporary_directory = tempfile.TemporaryDirectory()
        settings.UPLOAD_DIR = str(Path(self.temporary_directory.name) / "uploads")

    def tearDown(self):
        settings.UPLOAD_DIR = self.previous_upload_dir
        self.temporary_directory.cleanup()

    @patch("app.services.repository_service.httpx.Client")
    def test_interrupted_github_connection_has_actionable_error(self, client_factory):
        client = client_factory.return_value.__enter__.return_value
        client.get.side_effect = httpx.ReadError(
            "[WinError 10053] An established connection was aborted",
            request=httpx.Request("GET", "https://api.github.com/repos/owner/repo/zipball"),
        )

        with self.assertRaises(HTTPException) as raised:
            RepositoryService.upload_github_repository(
                "https://github.com/owner/repo",
                current_user=SimpleNamespace(id=1),
                db=None,
            )

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("connection to GitHub was interrupted", raised.exception.detail)
        self.assertIn("download the repository as a ZIP", raised.exception.detail)
        self.assertNotIn("WinError", raised.exception.detail)

    @patch("app.services.repository_service.httpx.Client")
    def test_github_timeout_suggests_retry_or_zip_upload(self, client_factory):
        client = client_factory.return_value.__enter__.return_value
        client.get.side_effect = httpx.ReadTimeout(
            "Timed out",
            request=httpx.Request("GET", "https://api.github.com/repos/owner/repo/zipball"),
        )

        with self.assertRaises(HTTPException) as raised:
            RepositoryService.upload_github_repository(
                "https://github.com/owner/repo",
                current_user=SimpleNamespace(id=1),
                db=None,
            )

        self.assertEqual(raised.exception.status_code, 504)
        self.assertIn("download the repository as a ZIP", raised.exception.detail)


if __name__ == "__main__":
    unittest.main()
