"""
FastAPI Ana Uygulama - API endpoint'leri.

FASTAPI NEDIR?
--------------
- Modern Python web framework
- Otomatik API dokumantasyonu (Swagger UI)
- Asenkron destek
- Tip guvenligi

ENDPOINT'LER:
-------------
GET  /health        -> Sunucu saglik kontrolu
POST /chat          -> RAG ile soru-cevap
GET  /stats         -> ChromaDB ve memory istatistikleri
POST /memory/clear  -> Oturum gecmisini sil
GET  /memory/sessions -> Aktif oturumlarin listesi
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import ChatRequest, ChatResponse
from app.services.rag_service import RAGService

app = FastAPI(
    title="Universite RAG Chatbot",
    version="1.0.0",
    description="Universite dokumanlarina dayali RAG chatbot API'si",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RAG servisini baslat
rag_service = RAGService()


@app.get("/health")
def health() -> dict[str, str]:
    """Sunucu saglik kontrolu."""
    return {"status": "ok", "service": "Universite RAG Chatbot"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    RAG ile soru-cevap.

    NASIL CALISIR?
    --------------
    1. Kullanicidan soru al
    2. ChromaDB'den ilgili dokumanlari bul
    3. LLM'e gonder
    4. Cevabi dondur + kaynaklari ekle
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Mesaj bos olamaz")

    try:
        result = rag_service.ask(
            question=request.message,
            session_id=request.session_id,
            user_role=request.role,
            student_id=request.student_id,
            top_k=3,
        )

        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            session_id=request.session_id,
            session_summary=result.get("session_summary", ""),
            tool_trace=result.get("tool_trace", []),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sunucu hatasi: {str(e)}")


@app.get("/stats")
def stats() -> dict:
    """ChromaDB ve memory istatistikleri."""
    return rag_service.get_stats()


@app.post("/memory/clear")
def clear_memory(session_id: str) -> dict[str, str]:
    """Bir oturumun konusma gecmisini sil."""
    rag_service.memory.clear_session(session_id)
    return {"status": "cleared", "session_id": session_id}


@app.get("/memory/sessions")
def list_sessions() -> list[dict]:
    """Aktif oturumlarin listesini getir."""
    return rag_service.memory.list_sessions()


@app.get("/students")
def list_students() -> list[dict]:
    """Mevcut ogrenci profillerini getir."""
    return rag_service.student_service.list_students()


@app.get("/students/{student_id}/progress")
def get_graduation_progress(student_id: str) -> dict:
    """Ogrencinin mezuniyet ilerlemesini getir."""
    return rag_service.student_service.get_graduation_progress(student_id)


@app.get("/students/{student_id}/eligible-courses")
def get_eligible_courses(student_id: str, semester: int | None = None) -> list[dict]:
    """Ogrencinin alabilecegi dersleri getir."""
    return rag_service.student_service.get_eligible_courses(student_id, semester)


@app.get("/students/{student_id}/elective-recommendations")
def get_elective_recommendations(student_id: str, semester: int | None = None) -> dict:
    """Transkript basari paternine gore secmeli ders onerileri getir."""
    return rag_service.student_service.recommend_electives_by_strength(student_id, semester)


@app.get("/students/{student_id}/check-prereq/{course_code}")
def check_prerequisite(student_id: str, course_code: str) -> dict:
    """Bir dersin onkosul durumunu kontrol et."""
    return rag_service.student_service.check_prerequisites(student_id, course_code)
