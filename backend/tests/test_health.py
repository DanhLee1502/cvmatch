from fastapi.testclient import TestClient

from app.main import app
from app.services.matching.skill_normalizer import normalize_all


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_normalize_skills():
    assert normalize_all(["ReactJS", "react.js", "Python"]) == ["Python", "React"]
