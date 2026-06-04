"""
ChromaDB Vector Store - Dokumanlari vektor olarak saklama ve arama.

RAG'IN TEMEL PARCASI:
1. Dokumanlari parcalara (chunk) bol
2. Her parcayi embedding (sayisal vektor) cevir
3. ChromaDB'ye kaydet
4. Soru geldiginde en benzer parcayi bul

EMBEDDING NEDIR?
----------------
Metni sayilara cevirme islemi. "staj" ve "internship" farkli kelimeler
ama anlam olarak benzer. Embedding bunu anlar ve yakin vektorler atar.

CHROMADB NEDIR?
---------------
- Local calisan vektor veritabani
- Embedding hesaplamasini otomatik yapar
- Kurulumu kolay, production'a uygun
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings

BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_PERSIST_DIR = BASE_DIR / "data" / "chroma_store"


class ChromaVectorStore:
    """ChromaDB ile dokuman saklama ve arama."""

    def __init__(self, collection_name: str = "university_docs"):
        CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(CHROMA_PERSIST_DIR),
            settings=Settings(anonymized_telemetry=False),
        )

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """
        Metni kucuk parcalara bol.

        Gelismis chunking stratejisi:
        1. Once basliklara gore bol (## Baslik gibi)
        2. Baslik yoksa paragraflara gore bol (\n\n)
        3. Paragraf da yoksa sabit boyutlu chunk'lara bol

        Bu sayede anlam butunlugu olan parcalar bir arada kalir.
        """
        # 1. Markdown basliklarina gore bol
        sections = re.split(r'\n(?=#{1,3}\s)', text)
        sections = [s.strip() for s in sections if s.strip()]

        if len(sections) > 1:
            # Basliklara gore bolunmus, her section'i ayri chunk yap
            chunks = []
            for section in sections:
                if len(section) <= chunk_size:
                    chunks.append(section)
                else:
                    # Section cok buyukse paragraflara bol
                    sub_chunks = self._chunk_by_paragraphs(section, chunk_size, overlap)
                    chunks.extend(sub_chunks)
            return chunks

        # 2. Paragraflara gore bol
        return self._chunk_by_paragraphs(text, chunk_size, overlap)

    def _chunk_by_paragraphs(self, text: str, chunk_size: int, overlap: int) -> list[str]:
        """Paragraflara gore chunk'lara bol."""
        paragraphs = text.split('\n\n')
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        chunks = []
        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) <= chunk_size:
                current_chunk += ("\n\n" if current_chunk else "") + para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                # Paragraf tek basina chunk_size'dan buyukse karakter bazinda bol
                if len(para) > chunk_size:
                    sub_chunks = self._fixed_size_chunk(para, chunk_size, overlap)
                    chunks.extend(sub_chunks)
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks if chunks else self._fixed_size_chunk(text, chunk_size, overlap)

    def _fixed_size_chunk(self, text: str, chunk_size: int, overlap: int) -> list[str]:
        """Sabir boyutlu chunk'lara bol (fallback)."""
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end - overlap
        return chunks

    def ingest_documents(self, documents: list[dict[str, Any]]) -> int:
        """
        Dokumanlari parcalayip ChromaDB'ye yukle.

        HER DOKUMAN FORMATI:
        {
            "content": "dokuman metni...",
            "source": "dosya_adi.md",
            "category": "curriculum",  # staj, ders, mezuniyet...
        }
        """
        all_chunks: list[str] = []
        all_ids: list[str] = []
        all_metadatas: list[dict[str, str]] = []

        for doc in documents:
            content = doc["content"]
            source = doc.get("source", "unknown")
            category = doc.get("category", "general")

            chunks = self._chunk_text(content)

            for chunk in chunks:
                chunk_id = str(uuid.uuid4())
                all_chunks.append(chunk)
                all_ids.append(chunk_id)
                all_metadatas.append({
                    "source": source,
                    "category": category,
                })

        if all_chunks:
            self.collection.upsert(
                documents=all_chunks,
                ids=all_ids,
                metadatas=all_metadatas,
            )

        return len(all_chunks)

    def search(self, query: str, top_k: int = 3, category: str | None = None) -> list[dict[str, Any]]:
        """
        Soruya en ilgili dokuman parcalarini bul.

        NASIL CALISIR?
        --------------
        1. Soruyu embedding'e cevir (otomatik)
        2. Veritabanindaki embedding'lerle karsilastir
        3. En benzer top_k parcayi dondur
        """
        where_filter = None
        if category:
            where_filter = {"category": category}

        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        matches = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else None
                matches.append({
                    "chunk": doc,
                    "source": metadata.get("source", "unknown"),
                    "category": metadata.get("category", "general"),
                    "distance": distance,
                })

        return matches

    def get_stats(self) -> dict[str, Any]:
        """Veritabaninda kac dokuman parcasi var?"""
        return {
            "total_chunks": self.collection.count(),
            "persist_directory": str(CHROMA_PERSIST_DIR),
        }

    def clear(self) -> None:
        """Tum verileri sil (test amacli)."""
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"},
        )
