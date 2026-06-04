"""
LLM Client - Google Gemini ile bağlantı.

NE YAPIYOR?
-----------
- Gemini API'ye bağlanır
- Mesajları gönderir, cevapları alır
- Temperature=0.2 ile tutarlı cevaplar üretir

NEDEN GEMINI?
-------------
- Ucretsiz tier generous
- Turkce destegi iyi
- Fast versiyonu hizli yanit verir
"""

from __future__ import annotations

import os

from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-2.5-flash-lite"


def get_llm(model: str | None = None) -> ChatGoogleGenerativeAI:
    """Gemini LLM instance'i olustur."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY veya GOOGLE_API_KEY bulunamadi. .env dosyasina ekle.")

    return ChatGoogleGenerativeAI(
        model=model or DEFAULT_MODEL,
        google_api_key=api_key,
        temperature=0.2,
    )
