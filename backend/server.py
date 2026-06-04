from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import fitz
from pptx import Presentation
import io
from elevenlabs import ElevenLabs
from emergentintegrations.llm.chat import LlmChat, UserMessage, TextDelta, StreamDone
import json
import base64

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# ElevenLabs client
elevenlabs_api_key = os.environ.get('ELEVENLABS_API_KEY')
eleven_client = ElevenLabs(api_key=elevenlabs_api_key)

# Emergent LLM key
emergent_key = os.environ.get('EMERGENT_LLM_KEY')

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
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

class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")
    question: str
    options: List[str]
    correct_answer: int

class QuizResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    file_id: str
    questions: List[QuizQuestion]

# Helper functions
def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF file"""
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
    """Extract text from PPTX file"""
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

# Routes
@api_router.get("/")
async def root():
    return {"message": "NoteB API'ye hoş geldiniz"}

# Category endpoints
@api_router.post("/categories", response_model=Category)
async def create_category(category: CategoryCreate):
    """Create a new category"""
    category_id = str(uuid.uuid4())
    category_doc = {
        "id": category_id,
        "name": category.name,
        "color": category.color,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.categories.insert_one(category_doc)
    return Category(**category_doc)

@api_router.get("/categories", response_model=List[Category])
async def get_categories():
    """Get all categories"""
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    return categories

@api_router.delete("/categories/{category_id}")
async def delete_category(category_id: str):
    """Delete a category"""
    result = await db.categories.delete_one({"id": category_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    
    # Remove category from all files
    await db.files.update_many(
        {"category_id": category_id},
        {"$set": {"category_id": None}}
    )
    
    return {"message": "Kategori başarıyla silindi"}

@api_router.post("/upload", response_model=FileUploadResponse)
async def upload_file(file: UploadFile = File(...), category_id: Optional[str] = None):
    """Upload PDF or PPTX file"""
    if not file.filename.lower().endswith(('.pdf', '.pptx')):
        raise HTTPException(status_code=400, detail="Sadece PDF veya PPTX dosyaları desteklenmektedir")
    
    file_id = str(uuid.uuid4())
    file_bytes = await file.read()
    file_type = "pdf" if file.filename.lower().endswith('.pdf') else "pptx"
    
    # Extract text
    if file_type == "pdf":
        extracted_text = extract_text_from_pdf(file_bytes)
    else:
        extracted_text = extract_text_from_pptx(file_bytes)
    
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyadan metin çıkarılamadı")
    
    # Save to database
    file_doc = {
        "id": file_id,
        "filename": file.filename,
        "file_type": file_type,
        "upload_date": datetime.now(timezone.utc).isoformat(),
        "extracted_text": extracted_text,
        "file_data": base64.b64encode(file_bytes).decode('utf-8'),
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
async def get_files(category_id: Optional[str] = None):
    """Get all uploaded files, optionally filtered by category"""
    query = {}
    if category_id:
        query["category_id"] = category_id
    
    files = await db.files.find(query, {"_id": 0, "file_data": 0, "extracted_text": 0}).to_list(100)
    
    # Get all categories for lookup
    categories = await db.categories.find({}, {"_id": 0}).to_list(100)
    category_map = {c["id"]: c["name"] for c in categories}
    
    result = []
    for f in files:
        # Check if audio exists
        audio_exists = await db.audio.find_one({"file_id": f["id"]}, {"_id": 0})
        # Check if quiz exists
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
async def get_file_details(file_id: str):
    """Get file details"""
    file_doc = await db.files.find_one({"id": file_id}, {"_id": 0, "file_data": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    return file_doc

@api_router.patch("/files/{file_id}/category")
async def update_file_category(file_id: str, category_id: Optional[str] = None):
    """Assign a category to a file"""
    file_doc = await db.files.find_one({"id": file_id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    # Validate category exists if provided
    if category_id:
        cat = await db.categories.find_one({"id": category_id}, {"_id": 0})
        if not cat:
            raise HTTPException(status_code=404, detail="Kategori bulunamadı")
    
    await db.files.update_one(
        {"id": file_id},
        {"$set": {"category_id": category_id}}
    )
    
    return {"message": "Kategori güncellendi", "category_id": category_id}

@api_router.post("/generate-audio/{file_id}", response_model=AudioResponse)
async def generate_audio(file_id: str):
    """Generate audio from file text using ElevenLabs"""
    # Check if audio already exists
    existing_audio = await db.audio.find_one({"file_id": file_id}, {"_id": 0})
    if existing_audio:
        return AudioResponse(
            audio_url=existing_audio["audio_url"],
            file_id=file_id
        )
    
    # Get file
    file_doc = await db.files.find_one({"id": file_id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    extracted_text = file_doc.get("extracted_text", "")
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyada metin bulunamadı")
    
    # Limit text length for TTS (max 5000 chars for demo)
    if len(extracted_text) > 5000:
        extracted_text = extracted_text[:5000] + "..."
    
    try:
        # Generate audio using ElevenLabs
        audio_generator = eleven_client.text_to_speech.convert(
            text=extracted_text,
            voice_id="pNInz6obpgDQGcFmaJgB",  # Adam voice
            model_id="eleven_multilingual_v2"
        )
        
        # Collect audio data
        audio_data = b""
        for chunk in audio_generator:
            audio_data += chunk
        
        # Convert to base64
        audio_b64 = base64.b64encode(audio_data).decode()
        audio_url = f"data:audio/mpeg;base64,{audio_b64}"
        
        # Save to database
        audio_doc = {
            "file_id": file_id,
            "audio_url": audio_url,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.audio.insert_one(audio_doc)
        
        return AudioResponse(audio_url=audio_url, file_id=file_id)
    
    except Exception as e:
        error_msg = str(e)
        # Sanitize error - don't leak internal headers/details
        if "detected_unusual_activity" in error_msg or "free tier" in error_msg.lower():
            raise HTTPException(status_code=500, detail="ElevenLabs ücretsiz planınız bu sunucudan kullanılamıyor. Lütfen ödemeli plana geçin veya başka bir TTS sağlayıcısı seçin.")
        if "missing_permissions" in error_msg or "401" in error_msg:
            raise HTTPException(status_code=500, detail="ElevenLabs API anahtarı yetkisi eksik. Lütfen text_to_speech izni olan bir anahtar kullanın.")
        if "quota" in error_msg.lower():
            raise HTTPException(status_code=500, detail="ElevenLabs kotası doldu. Lütfen daha sonra tekrar deneyin.")
        raise HTTPException(status_code=500, detail="Ses oluşturulamadı. Lütfen tekrar deneyin.")

@api_router.get("/audio/{file_id}", response_model=AudioResponse)
async def get_audio(file_id: str):
    """Get generated audio for a file"""
    audio_doc = await db.audio.find_one({"file_id": file_id}, {"_id": 0})
    if not audio_doc:
        raise HTTPException(status_code=404, detail="Bu dosya için henüz ses oluşturulmamış")
    
    return AudioResponse(
        audio_url=audio_doc["audio_url"],
        file_id=file_id
    )

@api_router.post("/generate-quiz/{file_id}")
async def generate_quiz(file_id: str):
    """Generate 50 multiple choice questions using GPT-4o"""
    # Check if quiz already exists
    existing_quiz = await db.quizzes.find_one({"file_id": file_id}, {"_id": 0})
    if existing_quiz:
        return {"file_id": file_id, "questions": existing_quiz["questions"]}
    
    # Get file
    file_doc = await db.files.find_one({"id": file_id}, {"_id": 0})
    if not file_doc:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    extracted_text = file_doc.get("extracted_text", "")
    if not extracted_text:
        raise HTTPException(status_code=400, detail="Dosyada metin bulunamadı")
    
    try:
        # Create LLM chat
        chat = LlmChat(
            api_key=emergent_key,
            session_id=f"quiz-{file_id}",
            system_message="Sen bir eğitim asistanısın. Verilen ders notlarından Türkçe çoktan seçmeli sorular oluşturuyorsun."
        ).with_model("openai", "gpt-4o")
        
        prompt = f"""Aşağıdaki ders notlarından tam olarak 20 adet çoktan seçmeli sınav sorusu oluştur.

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
        
        # Stream and collect response
        full_response = ""
        async for event in chat.stream_message(UserMessage(text=prompt)):
            if isinstance(event, TextDelta):
                full_response += event.content
            elif isinstance(event, StreamDone):
                break
        
        # Parse JSON response
        # Remove markdown code blocks if present
        if "```json" in full_response:
            full_response = full_response.split("```json")[1].split("```")[0].strip()
        elif "```" in full_response:
            full_response = full_response.split("```")[1].split("```")[0].strip()
        
        quiz_data = json.loads(full_response)
        questions = quiz_data.get("questions", [])
        
        if len(questions) < 5:
            raise HTTPException(status_code=500, detail="Yeterli soru oluşturulamadı")
        
        # Save to database (use whatever we got, up to 20)
        quiz_doc = {
            "file_id": file_id,
            "questions": questions[:20],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.quizzes.insert_one(quiz_doc)
        
        return {"file_id": file_id, "questions": questions[:20]}
    
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"JSON parse hatası: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Soru oluşturma hatası: {str(e)}")

@api_router.get("/quiz/{file_id}")
async def get_quiz(file_id: str):
    """Get quiz for a file"""
    quiz_doc = await db.quizzes.find_one({"file_id": file_id}, {"_id": 0})
    if not quiz_doc:
        raise HTTPException(status_code=404, detail="Bu dosya için henüz soru oluşturulmamış")
    
    return {"file_id": file_id, "questions": quiz_doc["questions"]}

@api_router.delete("/files/{file_id}")
async def delete_file(file_id: str):
    """Delete a file and its associated data"""
    result = await db.files.delete_one({"id": file_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    
    # Delete associated audio and quiz
    await db.audio.delete_many({"file_id": file_id})
    await db.quizzes.delete_many({"file_id": file_id})
    
    return {"message": "Dosya başarıyla silindi"}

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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()