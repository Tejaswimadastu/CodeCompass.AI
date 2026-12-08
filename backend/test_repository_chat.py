import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import HTTPException
import httpx

from app.config import settings
from app.services.repository_chat_service import RepositoryChatService
from app.services.semantic_search_service import SemanticSearchService


class RepositoryChatTests(unittest.TestCase):
    def setUp(self):
        self.previous_api_key = settings.OPENAI_API_KEY
        self.previous_base_url = settings.OPENAI_BASE_URL
        self.previous_model = settings.OPENAI_MODEL
        settings.OPENAI_API_KEY = "test-key"
        settings.OPENAI_BASE_URL = "https://provider.example/v1/"
        settings.OPENAI_MODEL = "test-model"

    def tearDown(self):
        settings.OPENAI_API_KEY = self.previous_api_key
        settings.OPENAI_BASE_URL = self.previous_base_url
        settings.OPENAI_MODEL = self.previous_model

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_chat_uses_repository_context_and_returns_sources(self, post, search):
        source = {
            "file_name": "auth.py",
            "relative_path": "backend/auth.py",
            "snippet": "def authenticate_user():\n    return True",
            "start_line": 10,
            "end_line": 11,
            "symbol": "authenticate_user",
            "kind": "function",
            "description": None,
            "score": 0.9,
        }
        search.return_value = [source]
        provider_response = Mock()
        provider_response.json.return_value = {
            "choices": [{"message": {"content": "Authentication is handled in backend/auth.py."}}]
        }
        post.return_value = provider_response

        result = RepositoryChatService.chat_repository(
            3,
            7,
            "Where is authentication handled?",
            [{"role": "user", "content": "Tell me about this project."}],
            None,
        )

        self.assertIn("Authentication is handled", result["answer"])
        self.assertEqual(result["sources"], [source])
        self.assertEqual(search.call_args.args[2], "Tell me about this project. Where is authentication handled?")
        self.assertEqual(post.call_args.args[0], "https://provider.example/v1/chat/completions")
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "test-model")
        self.assertIn("backend/auth.py", payload["messages"][-1]["content"])
        self.assertIn("Where is authentication handled?", payload["messages"][-1]["content"])

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_chat_works_locally_without_provider_api_key(self, post, search):
        settings.OPENAI_API_KEY = ""
        source = {
            "file_name": "README.md",
            "relative_path": "README.md",
            "snippet": "# Task App\nManage tasks and reminders.",
            "start_line": 1,
            "end_line": 2,
            "symbol": None,
            "kind": "code",
            "description": None,
            "score": 10.0,
        }
        search.return_value = [source]

        result = RepositoryChatService.chat_repository(
            3, 7, "What does this project do?", [], None
        )

        post.assert_not_called()
        self.assertEqual(result["repository_id"], 3)
        self.assertEqual(result["sources"], [source])
        self.assertIn("README.md", result["answer"])

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_chat_ignores_assistant_history_for_retrieval_query(self, post, search):
        settings.OPENAI_API_KEY = ""
        search.return_value = []

        RepositoryChatService.chat_repository(
            3,
            7,
            "How is authentication implemented?",
            [
                {"role": "user", "content": "What does this project do?"},
                {"role": "assistant", "content": "Long assistant answer mentioning database and scheduler."},
            ],
            None,
        )

        self.assertEqual(
            search.call_args.args[2],
            "What does this project do? How is authentication implemented?",
        )
        post.assert_not_called()

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_quota_error_returns_actionable_provider_message(self, post, search):
        search.return_value = []
        post.return_value = httpx.Response(
            429,
            request=httpx.Request("POST", "https://provider.example/v1/chat/completions"),
            json={
                "error": {
                    "code": "insufficient_quota",
                    "message": "Quota exceeded for Gemini API.",
                }
            },
        )

        with self.assertRaises(HTTPException) as raised:
            RepositoryChatService.chat_repository(3, 7, "What does this project do?", [], None)

        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("no available API quota", raised.exception.detail)
        self.assertIn("Quota exceeded for Gemini API", raised.exception.detail)

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_bad_request_includes_provider_error_details(self, post, search):
        search.return_value = []
        post.return_value = httpx.Response(
            400,
            request=httpx.Request("POST", "https://provider.example/v1/chat/completions"),
            json={
                "error": {
                    "status": "INVALID_ARGUMENT",
                    "message": "Model gemini-example is not supported.",
                }
            },
        )

        with self.assertRaises(HTTPException) as raised:
            RepositoryChatService.chat_repository(3, 7, "What does this project do?", [], None)

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("Model gemini-example is not supported", raised.exception.detail)
        self.assertIn("INVALID_ARGUMENT", raised.exception.detail)

    @patch.object(SemanticSearchService, "retrieve_chat_context")
    @patch("app.services.repository_chat_service.httpx.post")
    def test_bad_request_includes_plain_text_provider_body_without_api_key(self, post, search):
        search.return_value = []
        post.return_value = httpx.Response(
            400,
            request=httpx.Request("POST", "https://provider.example/v1/chat/completions"),
            text="Invalid model. key=AIzaSyA123456789012345678901234567890",
        )

        with self.assertRaises(HTTPException) as raised:
            RepositoryChatService.chat_repository(3, 7, "What does this project do?", [], None)

        self.assertIn("Invalid model", raised.exception.detail)
        self.assertIn("[REDACTED_API_KEY]", raised.exception.detail)
        self.assertNotIn("AIzaSyA123456789012345678901234567890", raised.exception.detail)

    @patch("app.services.semantic_search_service._embedding_model")
    @patch.object(SemanticSearchService, "_get_repository")
    def test_chat_context_retrieval_uses_code_and_readme_without_embeddings(
        self, get_repository, embedding_model
    ):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "README.md").write_text(
                "# Sample project\nA task manager for organizing team work.",
                encoding="utf-8",
            )
            (root / "auth.py").write_text(
                "def verify_jwt(token):\n    return decode_jwt(token)\n",
                encoding="utf-8",
            )
            get_repository.return_value = SimpleNamespace(
                id=1,
                extracted_path=str(root),
                ast_metadata=[],
            )

            overview = SemanticSearchService.retrieve_chat_context(
                1, 1, "What does this project do?", 5, None
            )
            architecture = SemanticSearchService.retrieve_chat_context(
                1, 1, "Explain how the application works.", 5, None
            )
            auth = SemanticSearchService.retrieve_chat_context(
                1, 1, "How does JWT authentication work?", 5, None
            )

        self.assertEqual(overview[0]["relative_path"], "README.md")
        self.assertEqual(architecture[0]["relative_path"], "README.md")
        self.assertEqual(auth[0]["relative_path"], "auth.py")
        embedding_model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
