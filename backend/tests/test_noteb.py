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


@pytest.fixture(scope="module")
def quiz_a(user_a, file_a):
    """Generate a real quiz for file_a so quiz-attempts validation passes."""
    s = user_a["session"]
    r = s.post(f"{API}/generate-quiz/{file_a}?question_count=10", timeout=180)
    assert r.status_code == 200, f"quiz gen failed: {r.status_code} {r.text[:300]}"
    q = r.json()
    assert "questions" in q and len(q["questions"]) > 0
    return q


class TestQuizAttempts:
    def test_create_quiz_attempt_server_recomputes(self, user_a, file_a, quiz_a):
        # Try to cheat: send correct_count=999, total_count=999, all answers=0
        n = len(quiz_a["questions"])
        answers = [0] * n
        payload = {"file_id": file_a, "answers": answers, "correct_count": 999, "total_count": 999}
        r = user_a["session"].post(f"{API}/quiz-attempts", json=payload, timeout=20)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        d = r.json()
        # Server must recompute - correct_count cannot be 999
        assert d["correct_count"] != 999, "Server did not recompute correct_count!"
        assert d["total_count"] == n, f"Server should set total_count={n}, got {d['total_count']}"
        assert 0 <= d["correct_count"] <= n
        # Verify score_percentage matches recomputed correct_count
        expected_score = round((d["correct_count"] / n) * 100, 1)
        assert abs(d["score_percentage"] - expected_score) < 0.5
        assert "id" in d

    def test_create_quiz_attempt_length_mismatch_returns_400(self, user_a, file_a, quiz_a):
        # answers length != questions length should fail
        n = len(quiz_a["questions"])
        bad_payload = {"file_id": file_a, "answers": [0] * (n + 1), "correct_count": 1, "total_count": n + 1}
        r = user_a["session"].post(f"{API}/quiz-attempts", json=bad_payload, timeout=20)
        assert r.status_code == 400, f"expected 400, got {r.status_code} {r.text}"

    def test_create_quiz_attempt_all_correct(self, user_a, file_a, quiz_a):
        # Send the actual correct answers - should get 100% from server
        correct_answers = [q["correct_answer"] for q in quiz_a["questions"]]
        payload = {
            "file_id": file_a,
            "answers": correct_answers,
            "correct_count": 0,  # lie - say 0
            "total_count": len(correct_answers)
        }
        r = user_a["session"].post(f"{API}/quiz-attempts", json=payload, timeout=20)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["correct_count"] == len(correct_answers), "Server should compute all correct"
        assert d["score_percentage"] == 100.0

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


# ============ STREAK TESTS (iteration 6) ============
class TestStreak:
    """GET /api/stats -> streak field tests"""

    def test_streak_field_present_with_required_keys(self, user_a):
        r = user_a["session"].get(f"{API}/stats", timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "streak" in d, "streak field missing in /api/stats response"
        s = d["streak"]
        for k in ["current_streak", "longest_streak", "status", "last_activity_date", "total_study_days"]:
            assert k in s, f"streak.{k} missing"
        assert s["status"] in ("active", "at_risk", "broken")
        assert isinstance(s["current_streak"], int)
        assert isinstance(s["longest_streak"], int)
        assert isinstance(s["total_study_days"], int)

    def test_streak_zero_when_no_attempts(self):
        """Fresh user with no attempts -> status=broken, all counters 0"""
        s = requests.Session()
        email = f"test_streak_zero_{uuid.uuid4().hex[:8]}@noteb.com"
        token = _register(s, email, "test123456", "Streak Zero")
        s.headers.update({"Authorization": f"Bearer {token}"})
        s.cookies.clear()
        try:
            r = s.get(f"{API}/stats", timeout=30)
            assert r.status_code == 200
            st = r.json()["streak"]
            assert st["current_streak"] == 0
            assert st["longest_streak"] == 0
            assert st["total_study_days"] == 0
            assert st["status"] == "broken"
            assert st["last_activity_date"] in (None, "")
        finally:
            s.close()

    def test_streak_active_after_one_attempt_today(self):
        """Fresh user submits 1 quiz attempt today -> current_streak=1, status=active"""
        s = requests.Session()
        email = f"test_streak_active_{uuid.uuid4().hex[:8]}@noteb.com"
        token = _register(s, email, "test123456", "Streak Active")
        s.headers.update({"Authorization": f"Bearer {token}"})
        s.cookies.clear()
        try:
            up = s.post(f"{API}/upload",
                        files={"file": ("TEST_streak.pdf", make_test_pdf(), "application/pdf")},
                        timeout=60)
            assert up.status_code == 200
            fid = up.json()["id"]
            q = s.post(f"{API}/generate-quiz/{fid}?question_count=10", timeout=180)
            assert q.status_code == 200, q.text
            questions = q.json()["questions"]
            n = len(questions)
            r = s.post(f"{API}/quiz-attempts", json={
                "file_id": fid,
                "answers": [0] * n,
                "correct_count": 0,
                "total_count": n,
            }, timeout=20)
            assert r.status_code == 200, r.text

            st = s.get(f"{API}/stats", timeout=30).json()["streak"]
            assert st["current_streak"] == 1, f"expected 1, got {st}"
            assert st["status"] == "active"
            assert st["longest_streak"] >= 1
            assert st["total_study_days"] == 1
            from datetime import datetime as _dt, timezone as _tz
            today = _dt.now(_tz.utc).date().isoformat()
            assert st["last_activity_date"] == today

            # Submit a second attempt SAME day -> streak should still be 1 (unique day count)
            r2 = s.post(f"{API}/quiz-attempts", json={
                "file_id": fid,
                "answers": [0] * n,
                "correct_count": 0,
                "total_count": n,
            }, timeout=20)
            assert r2.status_code == 200
            st2 = s.get(f"{API}/stats", timeout=30).json()["streak"]
            assert st2["current_streak"] == 1, f"same-day attempts should not bump streak, got {st2}"
            assert st2["total_study_days"] == 1, "total_study_days must count unique days only"
            s.delete(f"{API}/files/{fid}", timeout=30)
        finally:
            s.close()

    def test_streak_user_isolation(self, user_a, user_b):
        """User A streak should not appear for user B"""
        a = user_a["session"].get(f"{API}/stats", timeout=30).json()["streak"]
        b = user_b["session"].get(f"{API}/stats", timeout=30).json()["streak"]
        # user_b has no attempts (created files only for upload? no - user_b never uploaded)
        assert b["current_streak"] == 0
        assert b["longest_streak"] == 0
        assert b["total_study_days"] == 0
        assert b["status"] == "broken"
        # user_a has attempts from earlier tests
        assert a["total_study_days"] >= 1
        assert a["status"] in ("active", "at_risk")
