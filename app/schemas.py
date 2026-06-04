"""
API Schemas - Istek ve cevap veri modelleri.

PYDANTIC NEDIR?
---------------
- Veri dogrulama kutuphanesi
- Gelen isteklerin dogru formatta oldugunu kontrol eder
- Otomatik API dokumantasyonu olusturur (Swagger UI)
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Chat endpoint'i icin istek modeli."""
    message: str = Field(min_length=1, description="Kullanici mesaji")
    session_id: str = Field(default="default", description="Oturum ID'si")
    role: str = Field(default="student", description="Kullanici rolü: student veya advisor")
    student_id: str = Field(default="", description="Ogrenci ID'si (kisilesel cevaplar icin)")

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Bu dönem hangi dersi alayım?",
                "session_id": "demo_session",
                "role": "student",
                "student_id": "202400001",
            }
        }


class SourceInfo(BaseModel):
    """Kaynak bilgisi."""
    source: str = Field(description="Kaynak dosya adi")
    category: str = Field(description="Dokuman kategorisi")
    chunk: str = Field(description="Ilgili metin parcasi")
    distance: float | None = Field(default=None, description="Benzerlik skoru (küçük = daha benzer)")


class ToolTraceItem(BaseModel):
    """Cevabi uretirken calisan adim bilgisi."""
    step: str = Field(description="Calisan adim veya tool adi")
    detail: str = Field(description="Adimin kisa aciklamasi")


class ChatResponse(BaseModel):
    """Chat endpoint'i icin cevap modeli."""
    answer: str = Field(description="LLM cevabi")
    sources: list[SourceInfo] = Field(description="Kullanilan kaynaklar")
    session_id: str = Field(description="Oturum ID'si")
    session_summary: str = Field(default="", description="Oturum özeti")
    tool_trace: list[ToolTraceItem] = Field(default_factory=list, description="Cevap uretim adimlari")

    class Config:
        json_schema_extra = {
            "example": {
                "answer": "Staj için en az 20 iş günü (4 hafta) gerekmektedir. (Kaynak: internship_rules.md)",
                "sources": [
                    {
                        "source": "internship_rules.md",
                        "category": "internship",
                        "chunk": "Staj kuralları: En az 20 iş günü...",
                        "distance": 0.02,
                    }
                ],
                "session_id": "demo_session",
                "session_summary": "Son sorular: Staj için kaç saat lazım?",
                "tool_trace": [
                    {"step": "retrieval", "detail": "internship kategorisinde dokuman arandi"}
                ],
            }
        }
