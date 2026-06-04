"""NoteB backend tests - iteration 3 (Auth + gTTS + Quiz parametric + Regenerate + User isolation)"""
import os
import uuid
import pytest
import requests
import fitz  # PyMuPDF

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
API = f"{BASE_URL}/api"


def make_test_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Fotosentez Konusu. Fotosentez, bitkilerin gunes isigi ile karbondioksit ve sudan "
        "glikoz ve oksijen uretmesi surecidir. Klorofil yaprakta bulunur ve isigi emer. "
        "Denklem: 6CO2 + 6H2O -> C6H12O6 + 6O2. Bitkiler gunduz fotosentez yapar."
    )
    page.insert_text((50, 72), text, fontsize=11)
    buf = doc.tobytes()
    doc.close()
    return buf


def _register_or_login(s: requests.Session, email: str, password: str, name: str) -> str:
    r = s.post(f"{API}/auth/register", json={"email": email, "password": password, "name": name}, timeout=30)
    if r.status_code == 200:
        return r.json()["token"]
    # already exists -> login
    r2 = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r2.status_code == 200, f"login failed: {r2.status_code} {r2.text}"
    return r2.json()["token"]


# ============ AUTH FIXTURES ============
@pytest.fixture(scope="module")
def user_a():
    s = requests.Session()
    email = f"test_a_{uuid.uuid4().hex[:8]}@noteb.com"
    token = _register_or_login(s, email, "test123456", "User A")
    s.headers.update({"Authorization": f"Bearer {token}"})
    s.cookies.clear()  # rely strictly on Bearer header
    yield {"session": s, "email": email, "token": token}
    s.close()


@pytest.fixture(scope="module")
def user_b():
    s = requests.Session()
    email = f"test_b_{uuid.uuid4().hex[:8]}@noteb.com"
    token = _register_or_login(s, email, "test123456", "User B")
    s.headers.update({"Authorization": f"Bearer {token}"})
    s.cookies.clear()
    yield {"session": s, "email": email, "token": token}
    s.close()


@pytest.fixture(scope="module")
def file_a(user_a):
    s = user_a["session"]
    r = s.post(f"{API}/upload", files={"file": ("TEST_a.pdf", make_test_pdf(), "application/pdf")}, timeout=60)
    assert r.status_code == 200, f"upload A failed: {r.status_code} {r.text}"
    fid = r.json()["id"]
    yield fid
    s.delete(f"{API}/files/{fid}", timeout=30)


# ============ AUTH TESTS ============
class TestAuth:
    def test_register_success(self):
        s = requests.Session()
        email = f"test_reg_{uuid.uuid4().hex[:8]}@noteb.com"
        r = s.post(f"{API}/auth/register", json={"email": email, "password": "test123456", "name": "Reg User"}, timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["email"] == email
        assert d["name"] == "Reg User"
        assert isinstance(d.get("token"), str) and len(d["token"]) > 20
        assert "id" in d

    def test_register_duplicate_email(self, user_a):
        s = requests.Session()
        r = s.post(f"{API}/auth/register", json={"email": user_a["email"], "password": "test123456", "name": "Dup"}, timeout=30)
        assert r.status_code == 400

    def test_register_short_password(self):
        s = requests.Session()
        email = f"test_short_{uuid.uuid4().hex[:8]}@noteb.com"
        r = s.post(f"{API}/auth/register", json={"email": email, "password": "abc", "name": "Short"}, timeout=30)
        assert r.status_code == 400

    def test_login_success(self, user_a):
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json={"email": user_a["email"], "password": "test123456"}, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["email"] == user_a["email"]
        assert isinstance(d.get("token"), str)

    def test_login_bad_password(self, user_a):
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json={"email": user_a["email"], "password": "wrongpass"}, timeout=30)
        assert r.status_code == 401

    def test_login_nonexistent_email(self):
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json={"email": "noone_xyz@noteb.com", "password": "whatever"}, timeout=30)
        assert r.status_code == 401

    def test_me_with_token(self, user_a):
        r = user_a["session"].get(f"{API}/auth/me", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["email"] == user_a["email"]

    def test_me_without_token(self):
        s = requests.Session()
        r = s.get(f"{API}/auth/me", timeout=20)
        assert r.status_code == 401

    def test_me_invalid_token(self):
        s = requests.Session()
        s.headers.update({"Authorization": "Bearer not.a.real.token"})
        r = s.get(f"{API}/auth/me", timeout=20)
        assert r.status_code == 401

    def test_logout(self, user_a):
        # logout doesn't invalidate JWT tokens (stateless), but endpoint should respond OK
        r = user_a["session"].post(f"{API}/auth/logout", timeout=20)
        assert r.status_code == 200


# ============ PROTECTED ENDPOINTS REQUIRE AUTH ============
class TestProtected:
    def test_files_requires_auth(self):
        s = requests.Session()
        r = s.get(f"{API}/files", timeout=20)
        assert r.status_code == 401

    def test_categories_requires_auth(self):
        s = requests.Session()
        r = s.get(f"{API}/categories", timeout=20)
        assert r.status_code == 401

    def test_upload_requires_auth(self):
        s = requests.Session()
        r = s.post(f"{API}/upload", files={"file": ("x.pdf", make_test_pdf(), "application/pdf")}, timeout=30)
        assert r.status_code == 401


# ============ USER ISOLATION ============
class TestIsolation:
    def test_user_b_cannot_see_user_a_files(self, user_a, user_b, file_a):
        files_a = user_a["session"].get(f"{API}/files", timeout=20).json()
        assert file_a in [f["id"] for f in files_a]

        files_b = user_b["session"].get(f"{API}/files", timeout=20).json()
        assert file_a not in [f["id"] for f in files_b]

    def test_user_b_cannot_access_user_a_file_details(self, user_b, file_a):
        r = user_b["session"].get(f"{API}/files/{file_a}", timeout=20)
        assert r.status_code == 404

    def test_user_b_cannot_delete_user_a_file(self, user_b, file_a):
        r = user_b["session"].delete(f"{API}/files/{file_a}", timeout=20)
        assert r.status_code == 404

    def test_user_b_cannot_see_user_a_categories(self, user_a, user_b):
        # User A creates category
        cr = user_a["session"].post(f"{API}/categories", json={"name": "TEST_iso_a", "color": "#112233"}, timeout=20)
        assert cr.status_code == 200
        cid = cr.json()["id"]
        try:
            b_cats = user_b["session"].get(f"{API}/categories", timeout=20).json()
            assert cid not in [c["id"] for c in b_cats]
            # B cannot delete A's category
            dr = user_b["session"].delete(f"{API}/categories/{cid}", timeout=20)
            assert dr.status_code == 404
        finally:
            user_a["session"].delete(f"{API}/categories/{cid}", timeout=20)


# ============ CATEGORIES (regression) ============
class TestCategories:
    def test_create_and_list_category(self, user_a):
        s = user_a["session"]
        r = s.post(f"{API}/categories", json={"name": "TEST_Bio", "color": "#FF5733"}, timeout=20)
        assert r.status_code == 200
        cid = r.json()["id"]
        try:
            lst = s.get(f"{API}/categories", timeout=20).json()
            assert cid in [c["id"] for c in lst]
            for c in lst:
                assert "_id" not in c
        finally:
            s.delete(f"{API}/categories/{cid}", timeout=20)


# ============ FILES ============
class TestFiles:
    def test_upload_rejects_non_pdf(self, user_a):
        r = user_a["session"].post(f"{API}/upload", files={"file": ("bad.txt", b"hello", "text/plain")}, timeout=20)
        assert r.status_code == 400

    def test_file_details(self, user_a, file_a):
        r = user_a["session"].get(f"{API}/files/{file_a}", timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert d["id"] == file_a
        assert "extracted_text" in d
        assert "_id" not in d

    def test_files_list_has_uploaded(self, user_a, file_a):
        files = user_a["session"].get(f"{API}/files", timeout=20).json()
        assert file_a in [f["id"] for f in files]


# ============ gTTS AUDIO ============
class TestAudio:
    def test_generate_audio_gtts(self, user_a, file_a):
        r = user_a["session"].post(f"{API}/generate-audio/{file_a}", timeout=120)
        assert r.status_code == 200, f"audio fail: {r.status_code} {r.text[:300]}"
        d = r.json()
        assert d["file_id"] == file_a
        assert d["audio_url"].startswith("data:audio/mpeg;base64,")
        assert len(d["audio_url"]) > 1000

    def test_get_audio_after_generate(self, user_a, file_a):
        r = user_a["session"].get(f"{API}/audio/{file_a}", timeout=30)
        assert r.status_code == 200
        assert r.json()["audio_url"].startswith("data:audio/mpeg;base64,")

    def test_audio_user_isolation(self, user_b, file_a):
        r = user_b["session"].get(f"{API}/audio/{file_a}", timeout=30)
        assert r.status_code == 404


# ============ QUIZ PARAMETRIC ============
@pytest.fixture(scope="module")
def file_for_quiz(user_a):
    s = user_a["session"]
    r = s.post(f"{API}/upload", files={"file": ("TEST_quiz.pdf", make_test_pdf(), "application/pdf")}, timeout=60)
    assert r.status_code == 200
    fid = r.json()["id"]
    yield fid
    s.delete(f"{API}/files/{fid}", timeout=30)


class TestQuiz:
    def test_invalid_count_returns_400(self, user_a, file_for_quiz):
        r = user_a["session"].post(f"{API}/generate-quiz/{file_for_quiz}?count=15", timeout=30)
        assert r.status_code == 400

    def test_invalid_count_5_returns_400(self, user_a, file_for_quiz):
        r = user_a["session"].post(f"{API}/generate-quiz/{file_for_quiz}?count=5", timeout=30)
        assert r.status_code == 400

    def test_generate_quiz_count_10(self, user_a, file_for_quiz):
        r = user_a["session"].post(f"{API}/generate-quiz/{file_for_quiz}?count=10", timeout=240)
        assert r.status_code == 200, f"quiz gen fail: {r.status_code} {r.text[:300]}"
        d = r.json()
        # First call - persisted with up to 10
        assert 3 <= len(d["questions"]) <= 10
        q = d["questions"][0]
        assert "question" in q and len(q["options"]) == 4
        assert 0 <= q["correct_answer"] <= 3

    def test_get_quiz_persisted(self, user_a, file_for_quiz):
        r = user_a["session"].get(f"{API}/quiz/{file_for_quiz}", timeout=20)
        assert r.status_code == 200
        assert len(r.json()["questions"]) >= 3

    def test_regenerate_quiz_count_10(self, user_a, file_for_quiz):
        r = user_a["session"].post(f"{API}/regenerate-quiz/{file_for_quiz}?count=10", timeout=240)
        assert r.status_code == 200
        d = r.json()
        assert 3 <= len(d["questions"]) <= 10

    def test_regenerate_quiz_invalid_count(self, user_a, file_for_quiz):
        r = user_a["session"].post(f"{API}/regenerate-quiz/{file_for_quiz}?count=7", timeout=30)
        assert r.status_code == 400

    def test_quiz_user_isolation(self, user_b, file_for_quiz):
        r = user_b["session"].get(f"{API}/quiz/{file_for_quiz}", timeout=20)
        assert r.status_code == 404
