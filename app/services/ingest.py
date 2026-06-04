"""
Document Ingestion - Dokumanlari ChromaDB'ye yukleme.

NASIL KULLANILIR?
-----------------
python -m app.services.ingest           # Normal yukleme
python -m app.services.ingest --reset   # Sil ve yeniden yukle

DESTEKLENEN DOSYA TURLERI:
--------------------------
- .md (Markdown)
- .txt (Duz metin)
- .pdf (PDF dokumanlar - pypdf ile)

PDF HAKKINDA NOTLAR:
--------------------
- Metin tabanli PDF'ler sorunsuz okunur
- Taratilmis/resim tabanli PDF'ler okunamaz (OCR gerekir)
- PDF'ler otomatik olarak metne cevrilir
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from app.services.chroma_store import ChromaVectorStore

BASE_DIR = Path(__file__).resolve().parents[2]
DOCUMENTS_DIR = BASE_DIR / "data" / "documents"


def _categorize_file(filename: str) -> str:
    """
    Dosya adına göre kategori belirle.
    
    Kategori onemlidir: Arama yaparken belirli kategorilerde 
    filtreleme yapabiliriz. Ornegin sadece staj dokumanlarinda ara.
    """
    name = filename.lower()

    if "staj" in name or "internship" in name:
        return "internship"
    if "mezuniyet" in name or "graduation" in name:
        return "graduation"
    if "mufredat" in name or "curriculum" in name:
        return "curriculum"
    if "ders" in name or "course" in name or "katalog" in name or "catalog" in name:
        return "courses"
    if "yonetmelik" in name or "regulation" in name or "yonetmel" in name:
        return "regulations"
    if "sinav" in name or "exam" in name or "not" in name or "grade" in name:
        return "grading"
    if "kayit" in name or "registration" in name or "ders_kayit" in name:
        return "registration"

    return "general"


def _read_pdf(file_path: Path) -> str:
    """PDF dosyasini metne cevir."""
    try:
        reader = PdfReader(str(file_path))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n\n".join(text_parts)
    except Exception as e:
        print(f"  [HATA] PDF okuma hatasi: {file_path.name} -> {e}")
        return ""


def load_documents_from_directory(directory: Path) -> list[dict[str, Any]]:
    """Klasordeki tum desteklenen dosyalari oku (.md, .txt, .pdf)."""
    documents = []

    if not directory.exists():
        print(f"[HATA] Dokuman klasoru bulunamadi: {directory}")
        print(f"[BILGI] Bu klasoru olustur ve dokumanlarini ekle: {directory}")
        return documents

    supported_extensions = (".md", ".txt", ".pdf")
    files = [f for f in directory.iterdir() if f.suffix in supported_extensions]

    if not files:
        print(f"[UYARI] {directory} klasorunde .md, .txt veya .pdf dosyasi bulunamadi!")
        print(f"[BILGI] Dokumanlarini bu klasore ekle (.md, .txt veya .pdf formatinda)")
        return documents

    print(f"\n[{len(files)} dosya bulundu]")
    for file_path in sorted(files):
        category = _categorize_file(file_path.name)

        if file_path.suffix == ".pdf":
            content = _read_pdf(file_path)
            if content.strip():
                documents.append({
                    "content": content,
                    "source": file_path.name,
                    "category": category,
                })
                char_count = len(content)
                page_count = len(PdfReader(str(file_path)).pages)
                print(f"  [OK] {file_path.name} -> {category} ({page_count} sayfa, {char_count} karakter)")
            else:
                print(f"  [HATA] {file_path.name} -> Metin cikarilamadi (taratilmis PDF olabilir)")
        else:
            content = file_path.read_text(encoding="utf-8")
            if content.strip():
                documents.append({
                    "content": content,
                    "source": file_path.name,
                    "category": category,
                })
                char_count = len(content)
                print(f"  [OK] {file_path.name} -> {category} ({char_count} karakter)")
            else:
                print(f"  [BOS] {file_path.name} -> Bos dosya, atlandi")

    return documents


def run_ingestion(reset: bool = False) -> dict[str, Any]:
    """Ana ingestion fonksiyonu."""
    print("=" * 60)
    print("  Universite Dokuman Yukleme Sistemi")
    print("=" * 60)

    store = ChromaVectorStore()

    if reset:
        print("\n[Eski veriler temizleniyor...]")
        store.clear()
        print("[OK] Eski veriler silindi")

    print(f"\n[Dokumanlar okunuyor: {DOCUMENTS_DIR}]")
    documents = load_documents_from_directory(DOCUMENTS_DIR)

    if not documents:
        print("\n[UYARI] Yuklenecek dokuman bulunamadi!")
        print(f"[BILGI] Dokumanlarini su klasore ekle: {DOCUMENTS_DIR}")
        return {"chunks_loaded": 0, "documents_found": 0}

    print(f"\n[{len(documents)} dokuman ChromaDB'ye yukleniyor...]")
    print("[BILGI] Ilk yuklemede embedding modeli indirilebilir (79MB)")
    print("[BILGI] Bu islem birkaç dakika surebilir, lutfen bekleyin...\n")
    
    chunk_count = store.ingest_documents(documents)

    stats = store.get_stats()
    print("\n" + "=" * 60)
    print("  Yukleme Tamamlandi!")
    print("=" * 60)
    print(f"  [OK] {len(documents)} dokuman islendi")
    print(f"  [OK] {chunk_count} parca (chunk) olusturuldu")
    print(f"  [OK] Toplam parca sayisi: {stats['total_chunks']}")
    print(f"  [OK] Veri dizini: {stats['persist_directory']}")
    print("=" * 60)

    return {
        "chunks_loaded": chunk_count,
        "documents_found": len(documents),
        "total_chunks": stats["total_chunks"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dokumanlari ChromaDB'ye yukle")
    parser.add_argument("--reset", action="store_true", help="Eski verileri sil ve yeniden yukle")
    args = parser.parse_args()

    run_ingestion(reset=args.reset)
