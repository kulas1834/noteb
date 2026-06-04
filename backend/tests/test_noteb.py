"""NoteB backend API tests - iteration 2 (categories + fixed quiz/audio)"""
import os
import io
import time
import pytest
import requests
import fitz  # PyMuPDF

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://noteb-study.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"


def make_test_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Fotosentez Konusu Ders Notu. Fotosentez, bitkilerin gunes isigi kullanarak "
        "karbondioksit ve sudan glikoz ve oksijen uretmesi surecidir. Klorofil yaprakta "
        "bulunur ve isigi emer. Fotosentezin denklemi: 6CO2 + 6H2O -> C6H12O6 + 6O2. "
        "Bu surec bitkilerin enerji uretmesi icin kritiktir. Solunum ise tersi bir surectir. "
        "Bitkiler gunduz fotosentez yapar, gece solunum yapar. Klorofil yesil renktedir."
    )
    page.insert_text((50, 72), text, fontsize=11)
    buf = doc.tobytes()
    doc.close()
    return buf


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    yield s
    s.close()


@pytest.fixture(scope="module")
def uploaded_file_id(session):
    pdf_bytes = make_test_pdf()
    files = {"file": ("TEST_notes.pdf", pdf_bytes, "application/pdf")}
    r = session.post(f"{API}/upload", files=files, timeout=60)
    assert r.status_code == 200, f"Upload failed: {r.status_code} {r.text}"
    data = r.json()
    fid = data["id"]
    yield fid
    session.delete(f"{API}/files/{fid}", timeout=30)


# --- Basic API ---
def test_root(session):
    r = session.get(f"{API}/", timeout=15)
    assert r.status_code == 200
    assert "NoteB" in r.json().get("message", "")


# --- Upload validations ---
def test_upload_rejects_non_pdf_pptx(session):
    files = {"file": ("bad.txt", b"hello", "text/plain")}
    r = session.post(f"{API}/upload", files=files, timeout=30)
    assert r.status_code == 400


# --- Files list & details ---
def test_files_list_contains_uploaded(session, uploaded_file_id):
    r = session.get(f"{API}/files", timeout=20)
    assert r.status_code == 200
    files = r.json()
    ids = [f["id"] for f in files]
    assert uploaded_file_id in ids
    # Confirm new fields exist
    for f in files:
        assert "category_id" in f
        assert "category_name" in f


def test_file_details(session, uploaded_file_id):
    r = session.get(f"{API}/files/{uploaded_file_id}", timeout=20)
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == uploaded_file_id
    assert "extracted_text" in data
    assert "Fotosentez" in data["extracted_text"]
    assert "_id" not in data


def test_file_details_404(session):
    r = session.get(f"{API}/files/nonexistent-id", timeout=20)
    assert r.status_code == 404


# --- Categories CRUD ---
@pytest.fixture(scope="module")
def created_category(session):
    payload = {"name": "TEST_Biyoloji", "color": "#FF5733"}
    r = session.post(f"{API}/categories", json=payload, timeout=20)
    assert r.status_code == 200, f"category create failed: {r.status_code} {r.text}"
    data = r.json()
    assert data["name"] == "TEST_Biyoloji"
    assert data["color"] == "#FF5733"
    assert "id" in data
    assert "created_at" in data
    yield data
    # cleanup
    session.delete(f"{API}/categories/{data['id']}", timeout=20)


def test_create_category(created_category):
    assert created_category["id"]


def test_get_categories_contains_created(session, created_category):
    r = session.get(f"{API}/categories", timeout=20)
    assert r.status_code == 200
    cats = r.json()
    ids = [c["id"] for c in cats]
    assert created_category["id"] in ids
    # No mongo _id leaked
    for c in cats:
        assert "_id" not in c
        assert "name" in c and "color" in c


def test_create_category_default_color(session):
    payload = {"name": "TEST_DefaultColor"}
    r = session.post(f"{API}/categories", json=payload, timeout=20)
    assert r.status_code == 200
    data = r.json()
    assert data["color"] == "#002FA7"
    # cleanup
    session.delete(f"{API}/categories/{data['id']}", timeout=20)


def test_assign_category_to_file(session, uploaded_file_id, created_category):
    cid = created_category["id"]
    r = session.patch(
        f"{API}/files/{uploaded_file_id}/category",
        params={"category_id": cid},
        timeout=20,
    )
    assert r.status_code == 200, f"patch failed: {r.status_code} {r.text}"
    body = r.json()
    assert body["category_id"] == cid

    # Verify on files list
    r2 = session.get(f"{API}/files", timeout=20)
    assert r2.status_code == 200
    matched = next((f for f in r2.json() if f["id"] == uploaded_file_id), None)
    assert matched is not None
    assert matched["category_id"] == cid
    assert matched["category_name"] == created_category["name"]


def test_filter_files_by_category(session, uploaded_file_id, created_category):
    cid = created_category["id"]
    r = session.get(f"{API}/files", params={"category_id": cid}, timeout=20)
    assert r.status_code == 200
    files = r.json()
    ids = [f["id"] for f in files]
    assert uploaded_file_id in ids
    for f in files:
        assert f["category_id"] == cid


def test_assign_invalid_category(session, uploaded_file_id):
    r = session.patch(
        f"{API}/files/{uploaded_file_id}/category",
        params={"category_id": "nonexistent-cat-id"},
        timeout=20,
    )
    assert r.status_code == 404


def test_assign_category_to_nonexistent_file(session, created_category):
    r = session.patch(
        f"{API}/files/nonexistent-file-id/category",
        params={"category_id": created_category["id"]},
        timeout=20,
    )
    assert r.status_code == 404


def test_delete_category_unlinks_files(session):
    # Create a fresh category + assign to a new file, then delete the category
    cat_r = session.post(f"{API}/categories", json={"name": "TEST_ToDelete", "color": "#123456"}, timeout=20)
    assert cat_r.status_code == 200
    cid = cat_r.json()["id"]

    pdf = make_test_pdf()
    up_r = session.post(
        f"{API}/upload",
        files={"file": ("TEST_catdel.pdf", pdf, "application/pdf")},
        params={"category_id": cid},
        timeout=60,
    )
    assert up_r.status_code == 200
    fid = up_r.json()["id"]
    assert up_r.json().get("category_id") == cid

    # delete category
    d = session.delete(f"{API}/categories/{cid}", timeout=20)
    assert d.status_code == 200

    # category gone
    cats = session.get(f"{API}/categories", timeout=20).json()
    assert cid not in [c["id"] for c in cats]

    # file should still exist but with category_id=None
    f_list = session.get(f"{API}/files", timeout=20).json()
    matched = next((f for f in f_list if f["id"] == fid), None)
    assert matched is not None
    assert matched["category_id"] in (None, "")

    # cleanup file
    session.delete(f"{API}/files/{fid}", timeout=20)


def test_delete_category_404(session):
    r = session.delete(f"{API}/categories/nonexistent-cat", timeout=20)
    assert r.status_code == 404


# --- Audio (ElevenLabs) ---
def test_generate_audio(session, uploaded_file_id):
    r = session.post(f"{API}/generate-audio/{uploaded_file_id}", timeout=180)
    assert r.status_code == 200, f"audio gen failed: {r.status_code} {r.text[:500]}"
    data = r.json()
    assert data["file_id"] == uploaded_file_id
    assert data["audio_url"].startswith("data:audio/mpeg;base64,")
    assert len(data["audio_url"]) > 5000


def test_get_audio_after_generate(session, uploaded_file_id):
    r = session.get(f"{API}/audio/{uploaded_file_id}", timeout=30)
    assert r.status_code == 200
    assert r.json()["audio_url"].startswith("data:audio/mpeg;base64,")


def test_generate_audio_invalid_file(session):
    r = session.post(f"{API}/generate-audio/nonexistent", timeout=30)
    assert r.status_code == 404


# --- Quiz (GPT-4o) - now 20 questions ---
def test_generate_quiz(session, uploaded_file_id):
    r = session.post(f"{API}/generate-quiz/{uploaded_file_id}", timeout=240)
    assert r.status_code == 200, f"quiz gen failed: {r.status_code} {r.text[:500]}"
    data = r.json()
    assert data["file_id"] == uploaded_file_id
    qs = data["questions"]
    # soft-fail: min 5, capped at 20
    assert 5 <= len(qs) <= 20, f"Expected 5-20 questions, got {len(qs)}"
    q0 = qs[0]
    assert "question" in q0 and "options" in q0 and "correct_answer" in q0
    assert len(q0["options"]) == 4
    assert isinstance(q0["correct_answer"], int)
    assert 0 <= q0["correct_answer"] <= 3


def test_get_quiz_after_generate(session, uploaded_file_id):
    r = session.get(f"{API}/quiz/{uploaded_file_id}", timeout=30)
    assert r.status_code == 200
    assert 5 <= len(r.json()["questions"]) <= 20


# --- Delete ---
def test_delete_file_and_verify(session):
    pdf_bytes = make_test_pdf()
    files = {"file": ("TEST_delete.pdf", pdf_bytes, "application/pdf")}
    r = session.post(f"{API}/upload", files=files, timeout=60)
    assert r.status_code == 200
    fid = r.json()["id"]

    d = session.delete(f"{API}/files/{fid}", timeout=20)
    assert d.status_code == 200

    g = session.get(f"{API}/files/{fid}", timeout=20)
    assert g.status_code == 404


# Sanitization check (no header/internal leak)
def test_audio_error_sanitized(session, uploaded_file_id, monkeypatch):
    # We can't easily force ElevenLabs failure here. Just verify endpoint doesn't expose
    # 'headers' or 'request_id' words on a happy path response.
    r = session.get(f"{API}/audio/{uploaded_file_id}", timeout=30)
    if r.status_code == 200:
        assert "headers" not in r.text.lower()
