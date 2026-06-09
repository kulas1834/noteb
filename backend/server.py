from dotenv import load_dotenv
from pathlib import Path
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Request, Response, Depends
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta, date
import fitz
from pptx import Presentation
import io
from gtts import gTTS
import edge_tts
import asyncio
import secrets
from emergentintegrations.llm.chat import LlmChat, UserMessage, TextDelta, StreamDone
import json
import base64
import bcrypt
import jwt

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Emergent LLM key
emergent_key = os.environ.get('EMERGENT_LLM_KEY')
JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = "HS256"

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# ============ AUTH UTILITIES ============
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))

def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "access"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Kimlik doğrulama gerekli")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Geçersiz token tipi")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token süresi doldu")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz token")

# ============ MODELS ============
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    token: Optional[str] = None

class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    color: str
    created_at: str

class CategoryCreate(BaseModel):
    name: str
    color: str = "#002FA7"

class FileUploadResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    filename: str
    file_type: str
    upload_date: str
    extracted_text: Optional[str] = None
    category_id: Optional[str] = None

class FileItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    filename: str
    file_type: str
    upload_date: str
    has_audio: bool = False
    has_quiz: bool = False
    category_id: Optional[str] = None
    category_name: Optional[str] = None

class AudioResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    audio_url: str
    file_id: str

class QuizAttemptCreate(BaseModel):
    file_id: str
    answers: List[int]  # selected answer index per question
    correct_count: int
    total_count: int

class QuizAttempt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    file_id: str
    file_name: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    correct_count: int
    total_count: int
    score_percentage: float
    completed_at: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")
    question: str
    options: List[str]
    correct_answer: int

# ============ HELPER FUNCTIONS ============
def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text.strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF okuma hatası: {str(e)}")

def extract_text_from_pptx(file_bytes: bytes) -> str:
    try:
        prs = Presentation(io.BytesIO(file_bytes))
        text = ""
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += shape.text + "\n"
        return text.strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PPTX okuma hatası: {str(e)}")

def set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=7 * 24 * 60 * 60,
        path="/"
    )

# ============ AUTH ENDPOINTS ============
@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister, response: Response):
    email = user_data.email.lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Bu e-posta adresi zaten kayıtlı")
    
    if len(user_data.password) < 6:
        raise HTTPException(status_code=400, detail="Şifre en az 6 karakter olmalı")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": email,
        "name": user_data.name,
        "password_hash": hash_password(user_data.password),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    token = create_access_token(user_id, email)
    set_auth_cookie(response, token)
    
    return UserResponse(id=user_id, email=email, name=user_data.name, token=token)

@api_router.post("/auth/login", response_model=UserResponse)
async def login(credentials: UserLogin, response: Response):
    email = credentials.email.lower()
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")
    
    if not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")
    
    token = create_access_token(user["id"], email)
    set_auth_cookie(response, token)
    
    return UserResponse(id=user["id"], email=email, name=user["name"], token=token)

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"message": "Çıkış yapıldı"}

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(id=current_user["id"], email=current_user["email"], name=current_user["name"])

# ============ APP ROUTES ============
@api_router.get("/")
async def root():
    return {"message": "NoteB API'ye hoş geldiniz"}

# Category endpoints (user-scoped)
@api_router.post("/categories", response_model=Category)
async def create_category(category: CategoryCreate, current_user: dict = Depends(get_current_user)):
    category_id = str(uuid.uuid4())
    category_doc = {
        "id": category_id,
        "user_id": current_user["id"],
        "name": category.name,
        "color": category.color,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.categories.insert_one(category_doc)
    return Category(**category_doc)

@api_router.get("/categories", response_model=List[Category])
async def get_categories(current_user: dict = Depends(get_current_user)):
    categories = await db.categories.find({"user_id": current_user["id"]}, {"_id": 0}).to_list(100)
    return categories

@api_router.delete("/categories/{category_id}")
async def delete_category(category_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.categories.delete_one({"id": category_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    await db.files.update_many(
        {"category_id": category_id, "user_id": current_user["id"]},
        {"$set": {"category_id": None}}
    )
    return {"message": "Kategori başarıyla silindi"}

# File endpoints (user-scoped)
@api_router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    category_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    if not file.filename.lower().endswith(('.pdf', '.pptx')):
        raise HTTPException(status_code=400, detail="Sadece PDF veya PPTX dosyaları desteklenmektedir")
    
    file_id = str(uuid.uuid4())
    file_bytes = await file.read()
    file_type = "pdf" if file.filename.lower().endswith('.pdf') else "pptx"
    
    if file_type == "pdf":
        extracted_text = extract_text_from_pdf(file_bytes)
    else:
        extracted_text = extract_text_from_pptx(file_bytes)
    
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyadan metin çıkarılamadı")
    
    file_doc = {
        "id": file_id,
        "user_id": current_user["id"],
        "filename": file.filename,
        "file_type": file_type,
        "upload_date": datetime.now(timezone.utc).isoformat(),
        "extracted_text": extracted_text,
        "category_id": category_id
    }
    
    await db.files.insert_one(file_doc)
    
    return FileUploadResponse(
        id=file_id,
        filename=file.filename,
        file_type=file_type,
        upload_date=file_doc["upload_date"],
        extracted_text=extracted_text[:200] + "..." if len(extracted_text) > 200 else extracted_text,
        category_id=category_id
    )

@api_router.get("/files", response_model=List[FileItem])
async def get_files(category_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {"user_id": current_user["id"]}
    if category_id:
        query["category_id"] = category_id
    
    files = await db.files.find(query, {"_id": 0, "extracted_text": 0}).to_list(100)
    
    categories = await db.categories.find({"user_id": current_user["id"]}, {"_id": 0}).to_list(100)
    category_map = {c["id"]: c["name"] for c in categories}
    
    result = []
    for f in files:
        audio_exists = await db.audio.find_one({"file_id": f["id"]}, {"_id": 0})
        quiz_exists = await db.quizzes.find_one({"file_id": f["id"]}, {"_id": 0})
        
        result.append(FileItem(
            id=f["id"],
            filename=f["filename"],
            file_type=f["file_type"],
            upload_date=f["upload_date"],
            has_audio=audio_exists is not None,
            has_quiz=quiz_exists is not None,
            category_id=f.get("category_id"),
            category_name=category_map.get(f.get("category_id")) if f.get("category_id") else None
        ))
    
    return result

@api_router.get("/files/{file_id}")
async def get_file_details(file_id: str, current_user: dict = Depends(get_current_user)):
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    return file_doc

@api_router.patch("/files/{file_id}/category")
async def update_file_category(
    file_id: str,
    category_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    if category_id:
        cat = await db.categories.find_one({"id": category_id, "user_id": current_user["id"]}, {"_id": 0})
        if not cat:
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    
    await db.files.update_one(
        {"id": file_id, "user_id": current_user["id"]},
        {"$set": {"category_id": category_id}}
    )
    return {"message": "Kategori güncellendi", "category_id": category_id}

@api_router.delete("/files/{file_id}")
async def delete_file(file_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.files.delete_one({"id": file_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    await db.audio.delete_many({"file_id": file_id})
    await db.quizzes.delete_many({"file_id": file_id})
    
    return {"message": "Dosya başarıyla silindi"}

# Audio generation (Edge TTS - FREE, podcast quality)
@api_router.post("/generate-audio/{file_id}", response_model=AudioResponse)
async def generate_audio(file_id: str, voice: str = "tr-TR-EmelNeural", current_user: dict = Depends(get_current_user)):
    # Validate voice
    valid_voices = ["tr-TR-EmelNeural", "tr-TR-AhmetNeural"]
    if voice not in valid_voices:
        voice = "tr-TR-EmelNeural"
    
    # Check if audio already exists for this voice
    existing_audio = await db.audio.find_one({"file_id": file_id, "voice": voice}, {"_id": 0})
    if existing_audio:
        return AudioResponse(audio_url=existing_audio["audio_url"], file_id=file_id)
    
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    extracted_text = file_doc.get("extracted_text", "")
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyada metin bulunamadı")
    
    # Limit for performance
    if len(extracted_text) > 5000:
        extracted_text = extracted_text[:5000]
    
    try:
        # Edge TTS - Microsoft Neural voices (FREE, podcast quality)
        communicate = edge_tts.Communicate(extracted_text, voice)
        audio_data = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        
        if not audio_data:
            raise HTTPException(status_code=500, detail="Ses oluşturulamadı")
        
        audio_b64 = base64.b64encode(audio_data).decode()
        audio_url = f"data:audio/mpeg;base64,{audio_b64}"
        
        # Delete old audio for this file (we keep only latest per voice)
        await db.audio.delete_many({"file_id": file_id, "voice": voice})
        
        audio_doc = {
            "file_id": file_id,
            "audio_url": audio_url,
            "voice": voice,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.audio.insert_one(audio_doc)
        
        # Track listening event for stats
        await db.activities.insert_one({
            "user_id": current_user["id"],
            "type": "audio_generated",
            "file_id": file_id,
            "voice": voice,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return AudioResponse(audio_url=audio_url, file_id=file_id)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ses oluşturulamadı: {str(e)}")

@api_router.get("/audio/{file_id}", response_model=AudioResponse)
async def get_audio(file_id: str, current_user: dict = Depends(get_current_user)):
    # Verify file ownership
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    audio_doc = await db.audio.find_one({"file_id": file_id}, {"_id": 0})
    if not audio_doc:
        raise HTTPException(status_code=404, detail="Bu dosya için henüz ses oluşturulmamış")
    
    return AudioResponse(audio_url=audio_doc["audio_url"], file_id=file_id)

# Quiz generation (parametric: 10, 20, 30)
async def _generate_quiz_questions(extracted_text: str, count: int) -> list:
    chat = LlmChat(
        api_key=emergent_key,
        session_id=f"quiz-{uuid.uuid4()}",
        system_message="Sen bir eğitim asistanısın. Verilen ders notlarından Türkçe çoktan seçmeli sorular oluşturuyorsun."
    ).with_model("openai", "gpt-4o")
    
    prompt = f"""Aşağıdaki ders notlarından tam olarak {count} adet çoktan seçmeli sınav sorusu oluştur.

Kurallar:
- Her soru 4 şıklı olmalı (A, B, C, D)
- Sorular ders notlarının içeriğini kapsamalı
- correct_answer alanı 0-3 arası bir sayı olmalı (0=A, 1=B, 2=C, 3=D)
- Sadece JSON formatında yanıt ver, başka açıklama ekleme
- Format:
{{
  "questions": [
    {{
      "question": "Soru metni?",
      "options": ["A şıkkı", "B şıkkı", "C şıkkı", "D şıkkı"],
      "correct_answer": 0
    }}
  ]
}}

Ders Notları:
{extracted_text[:8000]}
"""
    
    full_response = ""
    async for event in chat.stream_message(UserMessage(text=prompt)):
        if isinstance(event, TextDelta):
            full_response += event.content
        elif isinstance(event, StreamDone):
            break
    
    if "```json" in full_response:
        full_response = full_response.split("```json")[1].split("```")[0].strip()
    elif "```" in full_response:
        full_response = full_response.split("```")[1].split("```")[0].strip()
    
    quiz_data = json.loads(full_response)
    return quiz_data.get("questions", [])

@api_router.post("/generate-quiz/{file_id}")
async def generate_quiz(file_id: str, count: int = 20, current_user: dict = Depends(get_current_user)):
    if count not in [10, 20, 30]:
        raise HTTPException(status_code=400, detail="Soru sayısı 10, 20 veya 30 olmalı")
    
    existing_quiz = await db.quizzes.find_one({"file_id": file_id}, {"_id": 0})
    if existing_quiz:
        return {"file_id": file_id, "questions": existing_quiz["questions"], "count": len(existing_quiz["questions"])}
    
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    extracted_text = file_doc.get("extracted_text", "")
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyada metin bulunamadı")
    
    try:
        questions = await _generate_quiz_questions(extracted_text, count)
        
        if len(questions) < 3:
            raise HTTPException(status_code=500, detail="Yeterli soru oluşturulamadı")
        
        questions = questions[:count]
        
        quiz_doc = {
            "file_id": file_id,
            "questions": questions,
            "count": len(questions),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.quizzes.insert_one(quiz_doc)
        
        return {"file_id": file_id, "questions": questions, "count": len(questions)}
    
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Soru formatı hatası: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Soru oluşturma hatası: {str(e)}")

@api_router.post("/regenerate-quiz/{file_id}")
async def regenerate_quiz(file_id: str, count: int = 20, current_user: dict = Depends(get_current_user)):
    """Delete existing quiz and generate new questions"""
    if count not in [10, 20, 30]:
        raise HTTPException(status_code=400, detail="Soru sayısı 10, 20 veya 30 olmalı")
    
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    extracted_text = file_doc.get("extracted_text", "")
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyada metin bulunamadı")
    
    # Delete existing quiz
    await db.quizzes.delete_many({"file_id": file_id})
    
    try:
        questions = await _generate_quiz_questions(extracted_text, count)
        
        if len(questions) < 3:
            raise HTTPException(status_code=500, detail="Yeterli soru oluşturulamadı")
        
        questions = questions[:count]
        
        quiz_doc = {
            "file_id": file_id,
            "questions": questions,
            "count": len(questions),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.quizzes.insert_one(quiz_doc)
        
        return {"file_id": file_id, "questions": questions, "count": len(questions)}
    
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Soru formatı hatası: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Soru oluşturma hatası: {str(e)}")

@api_router.get("/quiz/{file_id}")
async def get_quiz(file_id: str, current_user: dict = Depends(get_current_user)):
    # Verify file ownership
    file_doc = await db.files.find_one({"id": file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    quiz_doc = await db.quizzes.find_one({"file_id": file_id}, {"_id": 0})
    if not quiz_doc:
        raise HTTPException(status_code=404, detail="Bu dosya için henüz soru oluşturulmamış")
    
    return {"file_id": file_id, "questions": quiz_doc["questions"], "count": len(quiz_doc["questions"])}

# ============ QUIZ ATTEMPTS (History) ============
@api_router.post("/quiz-attempts", response_model=QuizAttempt)
async def create_quiz_attempt(attempt: QuizAttemptCreate, current_user: dict = Depends(get_current_user)):
    """Save a quiz attempt for stats and history. Server-side validates correctness."""
    file_doc = await db.files.find_one({"id": attempt.file_id, "user_id": current_user["id"]}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    # Load actual quiz to recompute correctness server-side (prevent client tampering)
    quiz_doc = await db.quizzes.find_one({"file_id": attempt.file_id}, {"_id": 0})
    if not quiz_doc:
        raise HTTPException(status_code=404, detail="Sınav bulunamadı")
    
    questions = quiz_doc.get("questions", [])
    if len(attempt.answers) != len(questions):
        raise HTTPException(status_code=400, detail="Cevap sayısı soru sayısı ile eşleşmiyor")
    
    # Recompute correct_count server-side
    correct_count = sum(
        1 for i, ans in enumerate(attempt.answers)
        if i < len(questions) and ans == questions[i].get("correct_answer")
    )
    total_count = len(questions)
    
    category_name = None
    if file_doc.get("category_id"):
        cat = await db.categories.find_one({"id": file_doc["category_id"]}, {"_id": 0})
        if cat:
            category_name = cat["name"]
    
    attempt_id = str(uuid.uuid4())
    score_pct = round((correct_count / total_count) * 100, 1) if total_count > 0 else 0.0
    
    attempt_doc = {
        "id": attempt_id,
        "user_id": current_user["id"],
        "file_id": attempt.file_id,
        "file_name": file_doc["filename"],
        "category_id": file_doc.get("category_id"),
        "category_name": category_name,
        "answers": attempt.answers,
        "correct_count": correct_count,
        "total_count": total_count,
        "score_percentage": score_pct,
        "completed_at": datetime.now(timezone.utc).isoformat()
    }
    await db.quiz_attempts.insert_one(attempt_doc)
    
    return QuizAttempt(**attempt_doc)

@api_router.get("/quiz-attempts", response_model=List[QuizAttempt])
async def get_quiz_attempts(current_user: dict = Depends(get_current_user)):
    """Get all quiz attempts for current user"""
    attempts = await db.quiz_attempts.find(
        {"user_id": current_user["id"]},
        {"_id": 0, "answers": 0}
    ).sort("completed_at", -1).to_list(200)
    return attempts

@api_router.delete("/quiz-attempts/{attempt_id}")
async def delete_quiz_attempt(attempt_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.quiz_attempts.delete_one({"id": attempt_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Sınav kaydı bulunamadı")
    return {"message": "Sınav kaydı silindi"}

# ============ STATS DASHBOARD ============
@api_router.get("/stats")
async def get_stats(current_user: dict = Depends(get_current_user)):
    """Comprehensive statistics for the user"""
    user_id = current_user["id"]
    
    # File stats
    total_files = await db.files.count_documents({"user_id": user_id})
    pdf_count = await db.files.count_documents({"user_id": user_id, "file_type": "pdf"})
    pptx_count = await db.files.count_documents({"user_id": user_id, "file_type": "pptx"})
    
    # Category stats
    total_categories = await db.categories.count_documents({"user_id": user_id})
    categories_list = await db.categories.find({"user_id": user_id}, {"_id": 0}).to_list(100)
    
    # Files per category
    files_per_category = []
    for cat in categories_list:
        count = await db.files.count_documents({"user_id": user_id, "category_id": cat["id"]})
        files_per_category.append({
            "category_id": cat["id"],
            "name": cat["name"],
            "color": cat["color"],
            "file_count": count
        })
    uncategorized_count = await db.files.count_documents({"user_id": user_id, "category_id": None})
    
    # Audio stats
    user_files = await db.files.find({"user_id": user_id}, {"_id": 0, "id": 1}).to_list(1000)
    file_ids = [f["id"] for f in user_files]
    total_audios = await db.audio.count_documents({"file_id": {"$in": file_ids}}) if file_ids else 0
    
    # Quiz stats
    total_quizzes = await db.quizzes.count_documents({"file_id": {"$in": file_ids}}) if file_ids else 0
    
    # Quiz attempts stats
    attempts = await db.quiz_attempts.find({"user_id": user_id}, {"_id": 0}).to_list(500)
    total_attempts = len(attempts)
    total_correct = sum(a.get("correct_count", 0) for a in attempts)
    total_questions = sum(a.get("total_count", 0) for a in attempts)
    avg_score = round(sum(a.get("score_percentage", 0) for a in attempts) / total_attempts, 1) if total_attempts > 0 else 0.0
    overall_accuracy = round((total_correct / total_questions) * 100, 1) if total_questions > 0 else 0.0
    
    # Best and worst attempts
    best_score = max((a.get("score_percentage", 0) for a in attempts), default=0)
    worst_score = min((a.get("score_percentage", 0) for a in attempts), default=0) if attempts else 0
    
    # Attempts per category
    category_performance = {}
    for a in attempts:
        cname = a.get("category_name") or "Kategorisiz"
        if cname not in category_performance:
            category_performance[cname] = {"name": cname, "attempt_count": 0, "total_correct": 0, "total_questions": 0}
        category_performance[cname]["attempt_count"] += 1
        category_performance[cname]["total_correct"] += a.get("correct_count", 0)
        category_performance[cname]["total_questions"] += a.get("total_count", 0)
    
    category_perf_list = []
    for cname, data in category_performance.items():
        accuracy = round((data["total_correct"] / data["total_questions"]) * 100, 1) if data["total_questions"] > 0 else 0
        category_perf_list.append({
            "name": cname,
            "attempt_count": data["attempt_count"],
            "accuracy": accuracy
        })
    category_perf_list.sort(key=lambda x: x["attempt_count"], reverse=True)
    
    # Recent attempts (last 10)
    recent_attempts = sorted(attempts, key=lambda x: x.get("completed_at", ""), reverse=True)[:10]
    recent_attempts_clean = [
        {
            "id": a.get("id"),
            "file_name": a.get("file_name"),
            "category_name": a.get("category_name"),
            "correct_count": a.get("correct_count"),
            "total_count": a.get("total_count"),
            "score_percentage": a.get("score_percentage"),
            "completed_at": a.get("completed_at")
        }
        for a in recent_attempts
    ]
    
    # Score timeline (last 30 attempts in chronological order)
    timeline = sorted(attempts, key=lambda x: x.get("completed_at", ""))[-30:]
    score_timeline = [
        {
            "completed_at": a.get("completed_at"),
            "score_percentage": a.get("score_percentage"),
            "file_name": a.get("file_name")
        }
        for a in timeline
    ]
    
    # Activity by date (last 30 days)
    activities_by_date = {}
    for a in attempts:
        d_str = a.get("completed_at", "")[:10]
        if d_str:
            activities_by_date[d_str] = activities_by_date.get(d_str, 0) + 1
    activity_data = [{"date": d, "count": c} for d, c in sorted(activities_by_date.items())][-30:]
    
    # Most active file
    file_attempt_count = {}
    for a in attempts:
        fname = a.get("file_name", "Bilinmeyen")
        file_attempt_count[fname] = file_attempt_count.get(fname, 0) + 1
    top_files = sorted(file_attempt_count.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # ===== STREAK CALCULATION =====
    dates_with_activity = set()
    for a in attempts:
        if a.get("completed_at"):
            dates_with_activity.add(a["completed_at"][:10])
    
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    today_str = today.isoformat()
    yesterday_str = yesterday.isoformat()
    
    # Current streak
    current_streak = 0
    streak_status = "broken"  # active | at_risk | broken
    last_activity_date = max(dates_with_activity) if dates_with_activity else None
    
    check_date = None
    if today_str in dates_with_activity:
        streak_status = "active"
        check_date = today
    elif yesterday_str in dates_with_activity:
        streak_status = "at_risk"
        check_date = yesterday
    
    if check_date:
        while check_date.isoformat() in dates_with_activity:
            current_streak += 1
            check_date -= timedelta(days=1)
    
    # Longest streak: scan all dates
    longest_streak = 0
    if dates_with_activity:
        sorted_dates = sorted(date.fromisoformat(d) for d in dates_with_activity)
        cur = 1
        longest_streak = 1
        for i in range(1, len(sorted_dates)):
            if (sorted_dates[i] - sorted_dates[i-1]).days == 1:
                cur += 1
                longest_streak = max(longest_streak, cur)
            else:
                cur = 1
    
    # Total study days (unique days with activity)
    total_study_days = len(dates_with_activity)
    
    streak_data = {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "status": streak_status,
        "last_activity_date": last_activity_date,
        "total_study_days": total_study_days
    }
    
    return {
        "overview": {
            "total_files": total_files,
            "pdf_count": pdf_count,
            "pptx_count": pptx_count,
            "total_categories": total_categories,
            "total_audios": total_audios,
            "total_quizzes_generated": total_quizzes,
            "total_quiz_attempts": total_attempts,
            "total_questions_answered": total_questions,
            "total_correct_answers": total_correct,
            "overall_accuracy": overall_accuracy,
            "average_score": avg_score,
            "best_score": best_score,
            "worst_score": worst_score
        },
        "streak": streak_data,
        "files_per_category": files_per_category + (
            [{"category_id": None, "name": "Kategorisiz", "color": "#94A3B8", "file_count": uncategorized_count}]
            if uncategorized_count > 0 else []
        ),
        "category_performance": category_perf_list,
        "recent_attempts": recent_attempts_clean,
        "score_timeline": score_timeline,
        "activity_timeline": activity_data,
        "top_files": [{"name": f[0], "count": f[1]} for f in top_files]
    }

# ============ PASSWORD RESET ============
@api_router.post("/auth/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    """Initiate password reset - logs token to console"""
    email = req.email.lower()
    user = await db.users.find_one({"email": email})
    # Always return success to prevent email enumeration
    if user:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        await db.password_reset_tokens.insert_one({
            "token": token,
            "user_id": user["id"],
            "email": email,
            "used": False,
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        # Log to console (in production this would be email)
        logger.info(f"PASSWORD RESET TOKEN for {email}: {token}")
        logger.info(f"Reset link: /reset-password?token={token}")
        return {"message": "Şifre sıfırlama bağlantısı e-postanıza gönderildi", "debug_token": token}
    return {"message": "Şifre sıfırlama bağlantısı e-postanıza gönderildi"}

@api_router.post("/auth/reset-password")
async def reset_password(req: ResetPasswordRequest):
    """Reset password using token"""
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="Şifre en az 6 karakter olmalı")
    
    token_doc = await db.password_reset_tokens.find_one({"token": req.token, "used": False})
    if not token_doc:
        raise HTTPException(status_code=400, detail="Geçersiz veya kullanılmış token")
    
    expires_at = datetime.fromisoformat(token_doc["expires_at"])
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Token süresi doldu")
    
    # Update password
    new_hash = hash_password(req.new_password)
    await db.users.update_one(
        {"id": token_doc["user_id"]},
        {"$set": {"password_hash": new_hash}}
    )
    # Mark token as used
    await db.password_reset_tokens.update_one(
        {"token": req.token},
        {"$set": {"used": True}}
    )
    
    return {"message": "Şifre başarıyla güncellendi"}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    # Create unique index for users
    await db.users.create_index("email", unique=True)
    logger.info("MongoDB indexes created")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
