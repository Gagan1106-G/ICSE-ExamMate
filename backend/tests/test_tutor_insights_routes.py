"""Ensure analytics endpoints are registered in the application, not merely importable."""
import os
import sys
import types
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "route-registration-test-only")

# Route-registration tests never call the model provider. Keep this test runnable
# in minimal CI environments where the optional OpenAI SDK is not installed.
try:
    import openai  # noqa: F401
except ModuleNotFoundError:
    provider_stub = types.ModuleType("openai")
    provider_stub.AsyncOpenAI = type("AsyncOpenAI", (), {})
    sys.modules["openai"] = provider_stub

# Route-registration checks do not execute authentication. Keep them runnable in
# minimal CI environments that omit python-jose, while normal app runs continue
# to import and use the real authentication router when the dependency exists.
try:
    import jose  # noqa: F401
except ModuleNotFoundError:
    from fastapi import APIRouter
    auth_stub = types.ModuleType("app.api.auth")
    auth_stub.router = APIRouter(prefix="/api/auth", tags=["Authentication"])
    auth_stub.get_current_student = lambda: None
    auth_stub.get_current_reviewer = lambda: None
    sys.modules["app.api.auth"] = auth_stub


class TutorInsightsRouteRegistrationTests(unittest.TestCase):
    def test_subject_scoped_insight_routes_are_in_openapi(self):
        from app.main import app

        paths = app.openapi().get("paths", {})
        self.assertIn("/api/tutor/insights/subject-coverage", paths)
        self.assertIn("/api/tutor/insights/repeated-questions", paths)
        self.assertIn("/api/tutor/insights/paper-analysis", paths)
        self.assertIn("/api/documents/{document_id}/file", paths)
        self.assertIn("/api/documents/generate-practice-paper", paths)

    def test_repeated_and_analysis_routes_accept_subject_id(self):
        from app.main import app

        paths = app.openapi().get("paths", {})
        for path in (
            "/api/tutor/insights/repeated-questions",
            "/api/tutor/insights/paper-analysis",
        ):
            parameters = paths[path]["get"].get("parameters", [])
            self.assertIn("subject_id", {item["name"] for item in parameters})
