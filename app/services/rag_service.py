"""
RAG Service - Retrieval-Augmented Generation pipeline.

RAG NEDIR?
----------
Retrieval-Augmented Generation = "Once bilgi bul, sonra cevap uret"

LLM'ler egitim verilerinden sonraki bilgileri bilmezler.
Universitenin kurallarini, ders bilgilerini bilemezler.

RAG bu sorunu cozer:
1. Soruyu al
2. Dokumanlarda en ilgili parcayi bul (Retrieval)
3. "Iste ilgili bilgi: [X]. Buna gore cevapla" de (Augmentation)
4. LLM cevap uretir (Generation)

BU DOSYA NE YAPIYOR?
--------------------
1. ChromaDB'den ilgili dokuman parcalarini bulur
2. LLM'e gonderilecek "context" metnini hazirlar
3. LLM'i cagirip cevabi alir
4. Kaynak bilgisiyle birlikte dondurur
5. Konusma gecmisini memory'de tutar
"""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.services.chroma_store import ChromaVectorStore
from app.services.llm_client import get_llm
from app.services.memory import ConversationMemory
from app.services.student_service import StudentService


# LLM'e verilen sistem prompt'u
# Bu prompt LLM'e nasil davranmasi gerektigini soyler
RAG_SYSTEM_PROMPT = """
Sen bir universite ogrenci asistanisin. Gorevin, universite dokumanlarina 
dayanarak ogrencilere ve danismanlara dogru, kaynakli cevaplar vermektir.

KURALLAR:
1. SADECE sana verilen dokuman bilgilerine dayanarak cevap ver.
2. Dokumanlarda yoksa "Bu bilgi dokumanlarda bulunamadi. Daha detayli bilgi 
   icin bolum sekreterligine danismanizi oneririm" de.
3. ASLA bilgi uydurma. Dokumanlarda olmayan bir sey varsa bilmiyorum de.
4. Turkce cevap ver.
5. Kisa, net ve anlasilir ol. Gereksiz detay verme.
6. Liste halinde cevap verilebiliyorsa madde isaretleri kullan.
7. Cevabinin sonunda kaynagi belirt: "(Kaynak: dosya_adi.md)"
8. Eger birden fazla kaynak varsa hepsini belirt: 
   "(Kaynaklar: dosya1.md, dosya2.md)"
9. Ogrenci rolunde ise samimi ama profesyonel ol.
10. Danisman rolunde ise daha resmi ve ozet bilgi ver.

ONEMli: Eger soru akademik bir konu degilse (hava durumu, yemek tarifi vs.)
kibarca "Ben sadece universite konularinda yardimci olabilirim" de.
"""


class RAGService:
    """RAG pipeline servisi."""

    def __init__(self):
        self.vector_store = ChromaVectorStore()
        self.memory = ConversationMemory()
        self.student_service = StudentService()

    def ask(self, question: str, session_id: str, user_role: str = "student", student_id: str = "", top_k: int = 3) -> dict[str, Any]:
        """
        Soru sor, RAG ile cevap al.

        ADIMLAR:
        1. Ogrenci profilini al (varsa)
        2. ChromaDB'den ilgili dokuman parcalarini bul
        3. LLM'e gonderilecek context'i hazirla (ogrenci + dokuman)
        4. Onceki konusma gecmisini ekle (memory)
        5. LLM'i cagir
        6. Cevabi memory'e kaydet
        7. Cevap + kaynak bilgisi dondur
        """
        tool_trace: list[dict[str, str]] = []

        if self._is_elective_recommendation_question(question):
            result = self._answer_elective_recommendation(question, session_id, user_role, student_id)
            return result

        # ADIM 1: Ogrenci profilini al
        student_context = ""
        if student_id:
            student_context = self.student_service.get_student_context(student_id)
            # Mezuniyet ilerlemesini ekle
            progress = self.student_service.get_graduation_progress(student_id)
            if "error" not in progress:
                student_context += (
                    f"\nMezuniyet Ilerlemesi:\n"
                    f"- Tamamlanan: {progress['completed_credits']}/{progress['required_credits']} AKTS ({progress['progress_percent']}%)\n"
                    f"- Kalan: {progress['remaining_credits']} AKTS, {progress['remaining_courses_count']} ders\n"
                )

        # ADIM 2: Dokumanlarda ara
        category = self._infer_document_category(question)
        results = self._safe_document_search(question, top_k=top_k, category=category)
        if category:
            tool_trace.append({
                "step": "category_routing",
                "detail": f"Soru '{category}' kategorisine yonlendirildi.",
            })
        tool_trace.append({
            "step": "retrieval",
            "detail": f"{len(results)} dokuman parcasi bulundu.",
        })

        # ADIM 3: Context hazirla (ogrenci + dokuman)
        context = self._build_context(results, student_context)

        # ADIM 4: Onceki konusma gecmisini al
        history = self.memory.get_history(session_id)

        # ADIM 5: LLM'e gonder
        answer = self._call_llm(question, context, history, user_role, student_context)

        # ADIM 6: Cevabi memory'e kaydet
        self.memory.add_message(session_id, "user", question, user_role)
        self.memory.add_message(session_id, "assistant", answer, user_role)

        # ADIM 7: Sonuc dondur
        return {
            "answer": answer,
            "sources": [
                {
                    "source": r["source"],
                    "category": r["category"],
                    "chunk": r["chunk"],
                    "distance": r.get("distance"),
                }
                for r in results
            ],
            "context_used": context,
            "session_summary": self.memory.get_session_summary(session_id),
            "student_context": student_context if student_context else None,
            "tool_trace": tool_trace,
        }

    def _infer_document_category(self, question: str) -> str | None:
        """Soruya gore ChromaDB kategori filtresi sec."""
        normalized = question.lower()
        category_keywords = {
            "internship": ("staj", "işyeri", "isyeri", "mesleki eğitim", "mesleki egitim"),
            "graduation": ("mezun", "mezuniyet", "kredi kaldi", "kredi kaldı"),
            "curriculum": ("mufredat", "müfredat", "donem", "dönem", "ders plani", "ders planı"),
            "courses": ("ders", "onkosul", "önkoşul", "akts"),
            "regulations": ("yonetmelik", "yönetmelik", "usul", "esas"),
            "registration": ("kayit", "kayıt", "ders kaydi", "ders kaydı"),
        }
        for category, keywords in category_keywords.items():
            if any(keyword in normalized for keyword in keywords):
                return category
        return None

    def _safe_document_search(self, question: str, top_k: int, category: str | None = None) -> list[dict[str, Any]]:
        """
        Dokuman aramasini kategori filtresiyle dener.

        Kategori filtresi hic sonuc getirmezse genel aramaya duser. ChromaDB
        lokal state'i bozulursa chat endpoint'inin tamamen 500 vermemesi icin
        bos sonuc dondurur.
        """
        try:
            if category:
                results = self.vector_store.search(question, top_k=top_k, category=category)
                if results:
                    return results
            return self.vector_store.search(question, top_k=top_k)
        except Exception:
            return []

    def _is_elective_recommendation_question(self, question: str) -> bool:
        """Secmeli ders onerisi sorularini RAG yerine akademik tool'a yonlendir."""
        normalized = question.lower()
        elective_terms = ("seçmeli", "secmeli", "ders", "secimlik")
        recommendation_terms = ("öner", "oner", "almalı", "almali", "alsam", "hangisi", "hangi")
        return (
            any(term in normalized for term in elective_terms)
            and any(term in normalized for term in recommendation_terms)
        )

    def _extract_semester(self, question: str) -> int | None:
        """Soru icinden '6. donem' gibi hedef donem bilgisini yakala."""
        normalized = question.lower()
        match = re.search(r"(\d+)\s*\.?\s*(donem|dönem)", normalized)
        if match:
            return int(match.group(1))
        return None

    def _answer_elective_recommendation(self, question: str, session_id: str, user_role: str, student_id: str) -> dict[str, Any]:
        """Transkript basari paternine gore secmeli ders onerisi cevabi uret."""
        recommendation = self.student_service.recommend_electives_by_strength(
            student_id=student_id,
            semester=self._extract_semester(question),
        )

        if recommendation.get("error"):
            answer = recommendation["error"]
        else:
            answer = self._call_llm_for_elective_recommendation(
                question=question,
                recommendation=recommendation,
                user_role=user_role,
            )

        self.memory.add_message(session_id, "user", question, user_role)
        self.memory.add_message(session_id, "assistant", answer, user_role)

        return {
            "answer": answer,
            "sources": [
                {
                    "source": "data/mock/students.json",
                    "category": "student_profile",
                    "chunk": "Transkriptteki tamamlanan dersler, harf notlari ve AKTS bilgileri kullanildi.",
                    "distance": None,
                },
                {
                    "source": "data/mock/courses.json",
                    "category": "course_catalog",
                    "chunk": "Hedef donemdeki secmeli ders slotlari ve ders aciklamalari kullanildi.",
                    "distance": None,
                },
            ],
            "context_used": recommendation,
            "session_summary": self.memory.get_session_summary(session_id),
            "student_context": self.student_service.get_student_context(student_id) if student_id else None,
            "tool_trace": [
                {
                    "step": "intent_router",
                    "detail": "Soru secmeli/ders onerisi olarak siniflandirildi.",
                },
                {
                    "step": "academic_recommendation_tool",
                    "detail": "Transkript not paterni ve ders katalogu uzerinden oneri hesaplandi.",
                },
                {
                    "step": "llm_explanation",
                    "detail": "Hesaplanan tool sonucu LLM ile dogal cevaba donusturuldu.",
                },
            ],
        }

    def _format_elective_recommendation_answer(self, recommendation: dict[str, Any]) -> str:
        """Tool sonucunu kullaniciya okunabilir akademik cevaba cevir."""
        target_semester = recommendation["target_semester"]
        strong_areas = recommendation.get("strong_areas", [])
        focus = recommendation.get("recommended_focus", [])
        candidates = recommendation.get("candidate_electives", [])

        lines = [
            f"Transkriptindeki not paternine gore {target_semester}. donem secmeli tercihinde once guclu oldugun alanlara bakmak mantikli.",
            "",
        ]

        if strong_areas:
            lines.append("Guclu gorunen alanlarin:")
            for area in strong_areas[:4]:
                evidence = ", ".join(
                    f"{item['code']} {item['grade']}"
                    for item in area.get("evidence", [])[:3]
                )
                lines.append(f"- {area['label']}: ortalama {area['score']} ({evidence})")
            lines.append("")

        if focus:
            lines.append("Bu yuzden oncelik vermeni onerecegim secmeli alanlar:")
            for index, item in enumerate(focus[:4], start=1):
                lines.append(f"{index}. {item['area']} - {item['reason']}")
            lines.append("")

        if candidates:
            lines.append(f"{target_semester}. donem katalogunda gorunen secmeli slot/adayi:")
            for course in candidates:
                matched_labels = [
                    self.student_service_tag_label(tag)
                    for tag in course.get("matched_strengths", [])
                ]
                matched = ", ".join(matched_labels)
                detail = f" -> guclu alan eslesmesi: {matched}" if matched else ""
                lines.append(
                    f"- {course['code']} - {course['name']} ({course['credits']} AKTS): "
                    f"{course.get('description', '-')}{detail}"
                )
            lines.append("")
        else:
            lines.append(
                f"{target_semester}. donem icin katalogda net secmeli ders adi yerine secmeli slot bilgisi yoksa, "
                "acilan ders listesini ayrica kontrol etmek gerekir."
            )
            lines.append("")

        lines.extend([
            "Kisa sonuc: Matematik/istatistik/teori/veri tarafinda acilan secmeli varsa onu oncelemen daha mantikli gorunuyor. "
            "Cunku transkriptinde bu alanlara yakin derslerde AA/BA agirligi var.",
            "",
            "Not: Bu kesin kayit karari degil; gercek acilan secmeli listesi ve kontenjan bilgisi ayrica kontrol edilmeli.",
            "(Kaynaklar: data/mock/students.json, data/mock/courses.json)",
        ])

        return "\n".join(lines)

    def _call_llm_for_elective_recommendation(self, question: str, recommendation: dict[str, Any], user_role: str) -> str:
        """
        Deterministik tool sonucunu LLM'e aciklat.

        Hesap ve ders secimi Python tarafinda yapilir; LLM sadece bu veriyi
        dogal, danisman gibi ve kaynak sinirlarini asmayacak sekilde anlatir.
        """
        llm = get_llm()
        role_text = "ogrenci" if user_role == "student" else "danisman"
        recommendation_json = json.dumps(recommendation, ensure_ascii=False, indent=2)

        system_prompt = """
Sen universite ogrencilerine akademik ders secimi konusunda yardim eden bir asistansin.
Sana verilen JSON, sistemin transkript ve ders katalogu uzerinden hesapladigi GERCEK veridir.

Kurallar:
1. Hesaplari degistirme, yeni not veya yeni ders uydurma.
2. JSON'da aday ders sadece SEC302/SEC304 gibi slot ise, bunu "slot/adayi" olarak anlat; kesin acilan ders adiymis gibi davranma.
3. Ogrencinin guclu alanlarini kanit derslerle acikla.
4. "Sistemimiz", "analizimiz", "hazirlandi" gibi yapay ifadeler kullanma.
5. Cevap dogal, net ve danisman gibi olsun; template hissi verme.
6. Gereksiz uzun yazma. En fazla 5-7 kisa paragraf veya madde kullan.
7. "Kesin kayit karari degil, acilan ders listesi kontrol edilmeli" uyarisini kisa ekle.
8. Turkce cevap ver.
9. Son satirda kaynaklari belirt: "(Kaynaklar: data/mock/students.json, data/mock/courses.json)"
""".strip()

        user_prompt = (
            f"KULLANICI ROLU: {role_text}\n"
            f"KULLANICI SORUSU: {question}\n\n"
            f"HESAPLANMIS AKADEMIK ONERI VERISI:\n{recommendation_json}\n\n"
            "Bu veriye dayanarak kullaniciya ders/secimlik alan onerisi ver."
        )

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ])
        return str(response.content).strip()

    def student_service_tag_label(self, tag: str) -> str:
        """StudentService icindeki alan etiketlerini cevapta kullan."""
        return {
            "math": "matematiksel/analitik",
            "statistics": "istatistik ve veri",
            "ai": "yapay zeka/veri bilimi",
            "software": "yazilim gelistirme",
            "systems": "sistemler ve mimari",
            "hardware": "donanim/gomulu sistemler",
            "database": "veritabani",
            "web": "web teknolojileri",
            "network": "ag ve bulut",
            "theory": "teorik bilgisayar bilimi",
            "management": "proje/yonetim",
            "language": "dil ve iletisim",
        }.get(tag, tag)

    def _build_context(self, results: list[dict[str, Any]], student_context: str = "") -> str:
        """
        LLM'e gonderilecek context metnini hazirla.

        FORMAT:
        OGRENCI BILGILERI:
        - Ad: ...
        - GPA: ...
        - Tamamlanan Dersler: ...

        --- Kaynak: dosya_adi.md (kategori) ---
        Dokuman parcasi buraya...
        """
        parts = []

        # Ogrenci baglamini ekle (varsa)
        if student_context:
            parts.append(f"OGRENCI BILGILERI:\n{student_context}")

        # Dokuman baglamini ekle
        if not results:
            if not student_context:
                return "Ilgili dokuman bulunamadi. Lutfen farkli bir soru deneyin."
        else:
            for r in results:
                parts.append(
                    f"--- Kaynak: {r['source']} ({r['category']}) ---\n"
                    f"{r['chunk']}"
                )

        return "\n\n".join(parts)

    def _call_llm(self, question: str, context: str, history: list[dict[str, str]], user_role: str, student_context: str = "") -> str:
        """LLM'i cagir ve cevap al."""
        llm = get_llm()

        # Mesajlari hazirla
        messages = [
            SystemMessage(content=RAG_SYSTEM_PROMPT.strip()),
        ]

        # Onceki konusma gecmisini ekle
        for msg in history[-8:]:  # Son 8 mesaji al
            if msg["role"] == "user":
                messages.append(HumanMessage(content=f"[Kullanici: {msg['content']}]"))
            elif msg["role"] == "assistant":
                messages.append(HumanMessage(content=f"[Asistan onceki cevabi: {msg['content']}]"))

        # Rol bilgisini ekle
        role_text = "ogrenci" if user_role == "student" else "danisman"

        # Ogrenci baglamini vurgula
        student_note = ""
        if student_context:
            student_note = (
                "\n\nONEMli: Sana verilen OGRENCI BILGILERI bu kullanicinin gercek akademik durumudur. "
                "Cevabini bu bilgilere gore kisileselir. Ogrencinin tamamladigi dersleri, "
                "GPA'sini ve kalan gereksinimlerini goz onunde bulundur."
            )

        # Guncel soru + context
        full_prompt = (
            f"DOKUMAN BILGISI:\n{context}{student_note}\n\n"
            f"KULLANICI ROLU: {role_text}\n\n"
            f"SORU: {question}\n\n"
            f"Bu dokuman bilgisine dayanarak, {role_text} rolune uygun sekilde soruyu cevapla."
        )
        messages.append(HumanMessage(content=full_prompt))

        response = llm.invoke(messages)
        return str(response.content).strip()

    def get_stats(self) -> dict[str, Any]:
        """Veritabani ve memory istatistikleri."""
        vs_stats = self.vector_store.get_stats()
        return {
            "total_chunks": vs_stats["total_chunks"],
            "persist_directory": vs_stats["persist_directory"],
            "active_sessions": self.memory.get_session_count(),
            "sessions": self.memory.list_sessions(),
        }
