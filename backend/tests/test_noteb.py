"""NoteB backend tests - iteration 4 (Edge TTS + Quiz Attempts + Password Reset + Stats)"""
import os
import uuid
import pytest
import requests
import fitz

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
API = f"{BASE_URL}/api"


def make_test_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Fotosentez. Bitkiler gunes isigi ile karbondioksit ve sudan glikoz ve oksijen uretir. "
        "Klorofil yaprakta bulunur. Denklem: 6CO2 + 6H2O -> C6H12O6 + 6O2."
    )
    page.insert_text((50, 72), text, fontsize=11)
    buf = doc.tobytes()
    doc.close()
    return buf


def _register(s, email, password, name):
    r = s.post(f"{API}/auth/register", json={"email": email, "password": password, "name": name}, timeout=30)
    if r.status_code == 200:
        return r.json()["token"]
    r2 = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r2.status_code == 200
    return r2.json()["token"]


@pytest.fixture(scope="module")
def user_a():
    s = requests.Session()
    email = f"test_a_{uuid.uuid4().hex[:8]}@noteb.com"
    token = _register(s, email, "test123456", "User A")
    s.headers.update({"Authorization": f"Bearer {token}"})
    s.cookies.clear()
    yield {"session": s, "email": email, "token": token, "password": "test123456"}
    s.close()


@pytest.fixture(scope="module")
def user_b():
    s = requests.Session()
    email = f"test_b_{uuid.uuid4().hex[:8]}@noteb.com"
    token = _register(s, email, "test123456", "User B")
    s.headers.update({"Authorization": f"Bearer {token}"})
    s.cookies.clear()
    yield {"session": s, "email": email, "token": token}
    s.close()


@pytest.fixture(scope="module")
def file_a(user_a):
    s = user_a["session"]
    r = s.post(f"{API}/upload", files={"file": ("TEST_a.pdf", make_test_pdf(), "application/pdf")}, timeout=60)
    assert r.status_code == 200
    fid = r.json()["id"]
    yield fid
    s.delete(f"{API}/files/{fid}", timeout=30)


class TestEdgeTTS:
    def test_generate_audio_emel(self, user_a, file_a):
        r = user_a["session"].post(f"{API}/generate-audio/{file_a}?voice=tr-TR-EmelNeural", timeout=120)
        assert r.status_code == 200, f"emel fail: {r.status_code} {r.text[:300]}"
        d = r.json()
        assert d["file_id"] == file_a
        assert d["audio_url"].startswith("data:audio/mpeg;base64,")
        assert len(d["audio_url"]) > 5000

    def test_generate_audio_ahmet(self, user_a, file_a):
        r = user_a["session"].post(f"{API}/generate-audio/{file_a}?voice=tr-TR-AhmetNeural", timeout=120)
        assert r.status_code == 200, f"ahmet fail: {r.status_code} {r.text[:300]}"
        assert r.json()["audio_url"].startswith("data:audio/mpeg;base64,")

    def test_invalid_voice_fallback_to_emel(self, user_a, file_a):
        r = user_a["session"].post(f"{API}/generate-audio/{file_a}?voice=invalid-voice", timeout=120)
        assert r.status_code == 200
        assert r.json()["audio_url"].startswith("data:audio/mpeg;base64,")


class TestQuizAttempts:
    def test_create_quiz_attempt(self, user_a, file_a):
        payload = {"file_id": file_a, "answers": [0, 1, 2], "correct_count": 2, "total_count": 3}
        r = user_a["session"].post(f"{API}/quiz-attempts", json=payload, timeout=20)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        d = r.json()
        assert d["file_id"] == file_a
        assert d["correct_count"] == 2
        assert d["total_count"] == 3
        assert abs(d["score_percentage"] - 66.7) < 1
        assert "id" in d

    def test_list_quiz_attempts(self, user_a, file_a):
        r = user_a["session"].get(f"{API}/quiz-attempts", timeout=20)
        assert r.status_code == 200
        attempts = r.json()
        assert isinstance(attempts, list) and len(attempts) >= 1
        assert any(a["file_id"] == file_a for a in attempts)
        for a in attempts:
            assert "_id" not in a

    def test_quiz_attempts_user_isolation(self, user_b, file_a):
        r = user_b["session"].post(f"{API}/quiz-attempts", json={
            "file_id": file_a, "answers": [0], "correct_count": 1, "total_count": 1
        }, timeout=20)
        assert r.status_code == 404
        r2 = user_b["session"].get(f"{API}/quiz-attempts", timeout=20)
        assert r2.status_code == 200
        assert not any(a["file_id"] == file_a for a in r2.json())

    def test_quiz_attempts_requires_auth(self):
        r = requests.get(f"{API}/quiz-attempts", timeout=20)
        assert r.status_code == 401


class TestPasswordReset:
    def test_forgot_password_existing(self, user_a):
        r = requests.post(f"{API}/auth/forgot-password", json={"email": user_a["email"]}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "debug_token" in d and len(d["debug_token"]) > 10
        TestPasswordReset.token = d["debug_token"]

    def test_forgot_password_unknown_email(self):
        r = requests.post(f"{API}/auth/forgot-password", json={"email": "nobody_xyz@noteb.com"}, timeout=20)
        assert r.status_code == 200
        assert "debug_token" not in r.json()

    def test_reset_password_short(self):
        r = requests.post(f"{API}/auth/reset-password", json={"token": "x", "new_password": "abc"}, timeout=20)
        assert r.status_code == 400

    def test_reset_password_invalid_token(self):
        r = requests.post(f"{API}/auth/reset-password", json={"token": "fakefakefake123", "new_password": "newpass123"}, timeout=20)
        assert r.status_code == 400

    def test_reset_password_success_and_token_reuse(self, user_a):
        token = getattr(TestPasswordReset, "token", None)
        assert token
        new_pw = "newpass789"
        r = requests.post(f"{API}/auth/reset-password", json={"token": token, "new_password": new_pw}, timeout=20)
        assert r.status_code == 200, r.text
        rl = requests.post(f"{API}/auth/login", json={"email": user_a["email"], "password": new_pw}, timeout=20)
        assert rl.status_code == 200
        ro = requests.post(f"{API}/auth/login", json={"email": user_a["email"], "password": user_a["password"]}, timeout=20)
        assert ro.status_code == 401
        rr = requests.post(f"{API}/auth/reset-password", json={"token": token, "new_password": "another1"}, timeout=20)
        assert rr.status_code == 400
        user_a["password"] = new_pw


class TestStats:
    def test_stats_requires_auth(self):
        r = requests.get(f"{API}/stats", timeout=20)
        assert r.status_code == 401

    def test_stats_full_response(self, user_a, file_a):
        r = user_a["session"].get(f"{API}/stats", timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ["overview", "files_per_category", "category_performance", "recent_attempts",
                  "score_timeline", "activity_timeline", "top_files"]:
            assert k in d, f"missing key: {k}"
        ov = d["overview"]
        for k in ["total_files", "pdf_count", "pptx_count", "total_categories", "total_audios",
                  "total_quizzes_generated", "total_quiz_attempts", "total_questions_answered",
                  "total_correct_answers", "overall_accuracy", "average_score", "best_score", "worst_score"]:
            assert k in ov, f"missing overview key: {k}"
        assert ov["total_files"] >= 1
        assert ov["total_quiz_attempts"] >= 1

    def test_stats_user_isolation(self, user_b):
        r = user_b["session"].get(f"{API}/stats", timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["overview"]["total_files"] == 0
        assert d["overview"]["total_quiz_attempts"] == 0
        for a in d["recent_attempts"]:
            assert a.get("file_name") != "TEST_a.pdf"
