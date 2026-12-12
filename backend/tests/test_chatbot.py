import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from groq import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, RateLimitError

from app import config
from app.main import app, chat_history
from app.rag.retriever import retrieve_context
from app.rag.store import get_client, sync_collection


class ChatbotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.path_patch = patch.object(config, "CHROMA_DIR", Path(cls.temp.name))
        cls.path_patch.start()
        get_client.cache_clear()
        # Real Chroma embeddings and queries; no mocked retriever.
        sync_collection("university_faq", [
            "Comment consulter les notes ? Les notes sont dans votre espace étudiant.",
            "Comment s’inscrire ? Remplissez le formulaire sur la plateforme officielle.",
        ], ["notes", "inscription"], [{"source": "faq.json"}] * 2)
        sync_collection("university_documents", [
            "La bibliothèque ouvre à 8h et ferme à 18h.",
        ], ["library"], [{"source": "guide.pdf", "page": 2}])

    @classmethod
    def tearDownClass(cls):
        cls.path_patch.stop()
        get_client.cache_clear()
        cls.temp.cleanup()

    def setUp(self):
        self.environment = patch.dict(os.environ, {"GROQ_API_KEY": "audit-placeholder", "GROQ_MODEL": "test-model"})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        chat_history.clear()
        self.client = TestClient(app)

    def test_retriever_selects_faq_answer(self):
        context = retrieve_context("Comment consulter les notes ?", top_k=1)
        self.assertIn("espace étudiant", context)
        self.assertIn("faq.json", context)
        self.assertNotIn("bibliothèque", context)

    def test_retriever_selects_pdf_with_page(self):
        context = retrieve_context("La bibliothèque ouvre à quelle heure ?", top_k=1)
        self.assertIn("guide.pdf, page 2", context)
        self.assertIn("18h", context)

    def test_reindex_is_idempotent_and_replaces_obsolete_chunks(self):
        args = ("test_reindex", ["Un document de test"], ["current"], [{"source": "test"}])
        sync_collection("test_reindex", ["Ancien document"], ["old"], [{"source": "test"}])
        self.assertEqual(sync_collection(*args), 1)
        self.assertEqual(sync_collection(*args), 1)
        self.assertEqual(get_client().get_collection("test_reindex").get()["ids"], ["current"])

    def test_empty_index_returns_actionable_error(self):
        with patch("app.rag.retriever.COLLECTION_NAMES", ("not_indexed",)):
            response = self.client.post("/chat", json={"question": "Bonjour"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("indexation", response.json()["detail"])

    def test_missing_key_does_not_break_startup(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            self.assertEqual(self.client.get("/").status_code, 200)
            self.assertEqual(self.client.get("/docs").status_code, 200)
            response = self.client.post("/chat", json={"question": "Bonjour"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("GROQ_API_KEY", response.json()["detail"])

    def test_blank_and_oversized_questions_are_rejected(self):
        for question in ("   ", "a" * 2001):
            with self.subTest(question_length=len(question)):
                self.assertEqual(self.client.post("/chat", json={"question": question}).status_code, 422)

    def test_provider_receives_retrieved_context_and_configured_model(self):
        with patch("app.services.llm_service.Groq") as factory:
            provider = factory.return_value.__enter__.return_value
            provider.chat.completions.create.return_value = SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Consultez votre espace étudiant."))]
            )
            response = self.client.post("/chat", json={"question": "  Comment consulter les notes ?  "})
            request = provider.chat.completions.create.call_args.kwargs
        self.assertEqual(response.status_code, 200)
        self.assertIn("espace étudiant", request["messages"][1]["content"])
        self.assertEqual(request["model"], "test-model")
        self.assertEqual(self.client.get("/history").json()["history"][0]["question"], "Comment consulter les notes ?")
        self.client.delete("/history")
        self.assertEqual(self.client.get("/history").json()["history"], [])

    def test_provider_failures_have_public_messages(self):
        request = httpx.Request("POST", "https://api.groq.com/test")
        errors = [
            (AuthenticationError("private", response=httpx.Response(401, request=request), body=None), 503),
            (RateLimitError("private", response=httpx.Response(429, request=request), body=None), 429),
            (APITimeoutError(request=request), 504),
            (APIConnectionError(request=request), 503),
            (APIStatusError("private", response=httpx.Response(500, request=request), body=None), 502),
        ]
        for error, status in errors:
            with self.subTest(error=type(error).__name__), patch("app.services.llm_service.Groq") as factory:
                factory.return_value.__enter__.return_value.chat.completions.create.side_effect = error
                response = self.client.post("/chat", json={"question": "Bonjour"})
                self.assertEqual(response.status_code, status)
                self.assertIsInstance(response.json()["detail"], str)
                self.assertNotIn("private", response.text)

    def test_empty_provider_response_is_handled(self):
        with patch("app.services.llm_service.Groq") as factory:
            factory.return_value.__enter__.return_value.chat.completions.create.return_value = SimpleNamespace(choices=[])
            response = self.client.post("/chat", json={"question": "Bonjour"})
        self.assertEqual(response.status_code, 502)


if __name__ == "__main__":
    unittest.main()
