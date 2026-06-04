"""NoteB backend API tests"""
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
    assert data["filename"] == "TEST_notes.pdf"
    assert data["file_type"] == "pdf"
    assert "id" in data
    fid = data["id"]
    yield fid
    # cleanup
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
    ids = [f["id"] for f in r.json()]
    assert uploaded_file_id in ids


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


# --- Audio (ElevenLabs) ---
def test_generate_audio(session, uploaded_file_id):
    r = session.post(f"{API}/generate-audio/{uploaded_file_id}", timeout=180)
    assert r.status_code == 200, f"audio gen failed: {r.status_code} {r.text[:500]}"
    data = r.json()
    assert data["file_id"] == uploaded_file_id
    assert data["audio_url"].startswith("data:audio/mpeg;base64,")
    # length > a few KB
    assert len(data["audio_url"]) > 5000


def test_get_audio_after_generate(session, uploaded_file_id):
    r = session.get(f"{API}/audio/{uploaded_file_id}", timeout=30)
    assert r.status_code == 200
    assert r.json()["audio_url"].startswith("data:audio/mpeg;base64,")


def test_generate_audio_invalid_file(session):
    r = session.post(f"{API}/generate-audio/nonexistent", timeout=30)
    assert r.status_code == 404


# --- Quiz (GPT-4o) ---
def test_generate_quiz(session, uploaded_file_id):
    r = session.post(f"{API}/generate-quiz/{uploaded_file_id}", timeout=240)
    assert r.status_code == 200, f"quiz gen failed: {r.status_code} {r.text[:500]}"
    data = r.json()
    assert data["file_id"] == uploaded_file_id
    qs = data["questions"]
    assert len(qs) == 50, f"Expected 50 questions, got {len(qs)}"
    q0 = qs[0]
    assert "question" in q0 and "options" in q0 and "correct_answer" in q0
    assert len(q0["options"]) == 4
    assert isinstance(q0["correct_answer"], int)
    assert 0 <= q0["correct_answer"] <= 3


def test_get_quiz_after_generate(session, uploaded_file_id):
    r = session.get(f"{API}/quiz/{uploaded_file_id}", timeout=30)
    assert r.status_code == 200
    assert len(r.json()["questions"]) == 50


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
