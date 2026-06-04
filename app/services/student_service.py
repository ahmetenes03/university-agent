"""
Student Service - Ogrenci profil verilerini yonetir.

NE YAPIYOR?
-----------
- Mock ogrenci verilerini okur (data/mock/students.json)
- Ogrenci profili sorgular
- Tamamlanan dersleri, GPA'yi, kalan kredileri hesaplar
- RAG servisine ogrenci baglamini saglar

NEDEN AYRI SERVIS?
------------------
- RAG dokuman arar, yapisal veriyle calismaz
- Transkript yapisal veri (tablo) -> JSON'dan okunmali
- RAG + Student Service birlesince kisileslestirilmis cevaplar uretilir
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[2]
MOCK_DIR = BASE_DIR / "data" / "mock"

GRADE_POINTS = {
    "AA": 4.0,
    "BA": 3.5,
    "BB": 3.0,
    "CB": 2.5,
    "CC": 2.0,
    "DC": 1.5,
    "DD": 1.0,
    "FF": 0.0,
}

TAG_LABELS = {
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
}

TAG_KEYWORDS = {
    "math": ["matematik", "lineer", "cebir", "ayrik", "diferansiyel", "sayisal", "analiz", "olasılık", "olasilik"],
    "statistics": ["istatistik", "veri bilimi", "veri madenciligi", "data", "probability"],
    "ai": ["yapay zeka", "makine ogrenmesi", "machine learning", "derin ogrenme", "nlp", "dogal dil", "zeka"],
    "software": ["programlama", "yazilim", "nesne", "tasarim", "uygulama", "mobil"],
    "systems": ["isletim", "sistem", "mimari", "mikroislemci", "gomulu", "bulut"],
    "hardware": ["devre", "elektronik", "mikroislemci", "gomulu", "sayisal mantik"],
    "database": ["veritabani", "database"],
    "web": ["web"],
    "network": ["ag", "ağ", "bulut", "network"],
    "theory": ["otomata", "ayrik", "algoritma", "teori"],
    "management": ["muhendisligi", "yonetim", "giris", "girisimcilik", "etik"],
    "language": ["dil", "ingilizce", "turk dili", "mesleki yabanci"],
}

TAG_COMPATIBILITY = {
    "ai": {"ai", "math", "statistics", "theory", "software"},
    "statistics": {"statistics", "math", "ai"},
    "theory": {"theory", "math", "software"},
    "systems": {"systems", "network", "hardware", "software"},
    "network": {"network", "systems"},
    "database": {"database", "software", "statistics"},
    "web": {"web", "software", "database"},
    "software": {"software", "web", "database", "theory"},
}


class StudentService:
    """Ogrenci profil servisi."""

    def __init__(self):
        self.students: list[dict[str, Any]] = []
        self.courses: list[dict[str, Any]] = []
        self._load_students()
        self._load_courses()

    def _load_students(self) -> None:
        """Mock ogrenci verilerini yukle."""
        students_file = MOCK_DIR / "students.json"
        if students_file.exists():
            try:
                data = json.loads(students_file.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.students = data
                else:
                    self.students = [data]
            except (json.JSONDecodeError, IOError):
                self.students = []

    def _load_courses(self) -> None:
        """Ders kataloğunu yukle."""
        courses_file = MOCK_DIR / "courses.json"
        if courses_file.exists():
            try:
                data = json.loads(courses_file.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.courses = data
            except (json.JSONDecodeError, IOError):
                self.courses = []

    def get_student(self, student_id: str) -> dict[str, Any] | None:
        """Ogrenci profilini getir."""
        for student in self.students:
            if student.get("student_id") == student_id:
                return student
        # ID verilmemisse ilk ogrenciyi dondur
        if self.students and not student_id:
            return self.students[0]
        return None

    def get_completed_courses(self, student_id: str) -> list[dict[str, Any]]:
        """Ogrencinin tamamladigi dersleri getir."""
        student = self.get_student(student_id)
        if not student:
            return []
        return student.get("completed_courses", [])

    def get_course_codes(self, student_id: str) -> set[str]:
        """Ogrencinin gectigi ders kodlarini getir."""
        courses = self.get_completed_courses(student_id)
        return {c["code"] for c in courses if c.get("passed", False)}

    def get_remaining_credits(self, student_id: str) -> int:
        """Kalan kredi sayisini hesapla."""
        student = self.get_student(student_id)
        if not student:
            return 0
        required = student.get("required_credits", 240)
        completed = student.get("completed_credits", 0)
        return max(required - completed, 0)

    def has_passed(self, student_id: str, course_code: str) -> bool:
        """Ogrenci belirli bir dersi gecti mi?"""
        course_codes = self.get_course_codes(student_id)
        return course_code.upper() in {c.upper() for c in course_codes}

    def get_student_context(self, student_id: str) -> str:
        """
        LLM'e gonderilecek ogrenci baglamini olustur.

        Bu metin RAG context'ine eklenir.
        Boylece LLM ogrencinin durumunu bilir.
        """
        student = self.get_student(student_id)
        if not student:
            return "Ogrenci profili bulunamadi."

        completed = student.get("completed_courses", [])
        course_list = ", ".join(c["code"] for c in completed)

        context = (
            f"Ogrenci Bilgileri:\n"
            f"- Ad: {student.get('name', 'Bilinmiyor')}\n"
            f"- Bolum: {student.get('department', 'Bilinmiyor')}\n"
            f"- Donem: {student.get('semester', '?')}\n"
            f"- GPA: {student.get('current_gpa', 0)}\n"
            f"- Tamamlanan Kredi: {student.get('completed_credits', 0)}/{student.get('required_credits', 240)}\n"
            f"- Kalan Kredi: {self.get_remaining_credits(student_id)}\n"
            f"- Tamamlanan Dersler: {course_list}\n"
            f"- Risk Durumu: {'Risk yok' if not student.get('risk_flags') else ', '.join(student['risk_flags'])}\n"
        )

        return context

    def list_students(self) -> list[dict[str, Any]]:
        """Mevcut ogrencilerin listesini getir."""
        return [
            {
                "student_id": s.get("student_id"),
                "name": s.get("name"),
                "department": s.get("department"),
                "advisor_id": s.get("advisor_id", ""),
                "advisor_name": s.get("advisor_name", ""),
                "current_gpa": s.get("current_gpa"),
                "gpa": s.get("current_gpa"),
                "completed_credits": s.get("completed_credits", 0),
                "required_credits": s.get("required_credits", 240),
                "semester": s.get("semester"),
                "remaining_requirements": s.get("remaining_requirements", []),
                "risk_flags": s.get("risk_flags", []),
            }
            for s in self.students
        ]

    # ------------------------------------------------------------------ #
    #  Ders ve Onkosul Islemleri
    # ------------------------------------------------------------------ #

    def get_course(self, course_code: str) -> dict[str, Any] | None:
        """Ders bilgisini getir."""
        for course in self.courses:
            if course.get("code", "").upper() == course_code.upper():
                return course
        return None

    def check_prerequisites(self, student_id: str, course_code: str) -> dict[str, Any]:
        """
        Bir dersin onkosullarini kontrol et.

        Returns:
        {
            "course": "BM308",
            "prerequisites_met": True,
            "missing_prerequisites": ["BM201"],
            "can_take": True
        }
        """
        course = self.get_course(course_code)
        if not course:
            return {"course": course_code, "error": "Ders bulunamadi"}

        prerequisites = course.get("prerequisites", [])
        if not prerequisites:
            return {
                "course": course_code,
                "course_name": course.get("name", ""),
                "prerequisites_met": True,
                "missing_prerequisites": [],
                "can_take": True,
                "message": "Onkosul yok, alinabilir.",
            }

        completed_codes = self.get_course_codes(student_id)
        missing = [p for p in prerequisites if p.upper() not in {c.upper() for c in completed_codes}]

        return {
            "course": course_code,
            "course_name": course.get("name", ""),
            "prerequisites_met": len(missing) == 0,
            "missing_prerequisites": missing,
            "can_take": len(missing) == 0,
            "message": "Onkosullar tamamlandı, alinabilir." if not missing
                else f"Eksik onkosullar: {', '.join(missing)}",
        }

    def get_eligible_courses(self, student_id: str, semester: int | None = None) -> list[dict[str, Any]]:
        """
        Ogrencinin alabilecegi dersleri getir.

        Ongorulen donem verilmisse o donemin derslerini kontrol et.
        Verilmemisse bir sonraki donemin derslerini getir.
        """
        student = self.get_student(student_id)
        if not student:
            return []

        target_semester = semester or (student.get("semester", 1) + 1)

        eligible = []
        for course in self.courses:
            course_semester = course.get("semester", 0)
            # Yaz dersleri (semester=0) veya hedef donem dersleri
            if course_semester == 0 or course_semester == target_semester:
                prereq_check = self.check_prerequisites(student_id, course["code"])
                if prereq_check.get("can_take", False):
                    eligible.append({
                        "code": course["code"],
                        "name": course["name"],
                        "credits": course["credits"],
                        "semester": course_semester,
                        "prerequisites": course.get("prerequisites", []),
                    })

        return eligible

    def get_graduation_progress(self, student_id: str) -> dict[str, Any]:
        """
        Mezuniyet ilerlemesini hesapla.

        Returns:
        {
            "completed_credits": 144,
            "required_credits": 240,
            "progress_percent": 60.0,
            "remaining_credits": 96,
            "completed_courses_count": 35,
            "total_courses": 50,
            "remaining_courses": ["BM402", ...]
        }
        """
        student = self.get_student(student_id)
        if not student:
            return {"error": "Ogrenci bulunamadi"}

        completed_credits = student.get("completed_credits", 0)
        required_credits = student.get("required_credits", 240)
        completed_codes = self.get_course_codes(student_id)

        # Kalan dersleri bul
        remaining_courses = []
        for course in self.courses:
            if course["code"].upper() not in {c.upper() for c in completed_codes}:
                remaining_courses.append(course["code"])

        progress = round((completed_credits / required_credits) * 100, 1) if required_credits > 0 else 0

        return {
            "completed_credits": completed_credits,
            "required_credits": required_credits,
            "progress_percent": progress,
            "remaining_credits": max(required_credits - completed_credits, 0),
            "completed_courses_count": len(completed_codes),
            "total_courses": len(self.courses),
            "remaining_courses_count": len(remaining_courses),
            "remaining_courses": remaining_courses,
        }

    # ------------------------------------------------------------------ #
    #  Basari Profili ve Ders Onerisi
    # ------------------------------------------------------------------ #

    def _grade_point(self, grade: str | None) -> float | None:
        """Harf notunu 4'lük sisteme cevir."""
        if not grade:
            return None
        return GRADE_POINTS.get(str(grade).strip().upper())

    def _infer_course_tags(self, course: dict[str, Any]) -> list[str]:
        """Ders adi/aciklamasindan kaba alan etiketleri cikar."""
        text = " ".join(
            str(course.get(key, ""))
            for key in ("code", "name", "description")
        ).lower()

        tags = []
        for tag, keywords in TAG_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                tags.append(tag)

        return tags or ["software"]

    def _catalog_course_for_completed(self, completed_course: dict[str, Any]) -> dict[str, Any]:
        """Transkript dersini katalog bilgisiyle zenginlestir."""
        catalog_course = self.get_course(completed_course.get("code", ""))
        if not catalog_course:
            return completed_course
        return {**catalog_course, **completed_course}

    def _matched_strength_tags(self, course_tags: list[str], strong_tags: set[str]) -> list[str]:
        """Aday ders etiketlerini ogrencinin guclu alanlariyla eslestir."""
        matched: set[str] = set()
        for course_tag in course_tags:
            compatible = TAG_COMPATIBILITY.get(course_tag, {course_tag})
            matched.update(tag for tag in strong_tags if tag in compatible)
        return sorted(matched)

    def get_strength_profile(self, student_id: str) -> dict[str, Any]:
        """
        Transkripte gore alan bazli basari profilini hesapla.

        LLM'e tahmin yaptirmak yerine harf notlarini sayiya cevirip ders
        etiketleri uzerinden deterministik bir profil uretir.
        """
        student = self.get_student(student_id)
        if not student:
            return {"error": "Ogrenci bulunamadi"}

        buckets: dict[str, list[dict[str, Any]]] = {}
        for completed in student.get("completed_courses", []):
            if not completed.get("passed", False):
                continue

            point = self._grade_point(completed.get("grade"))
            if point is None:
                continue

            enriched = self._catalog_course_for_completed(completed)
            for tag in self._infer_course_tags(enriched):
                buckets.setdefault(tag, []).append({
                    "code": completed.get("code"),
                    "name": completed.get("name"),
                    "grade": completed.get("grade"),
                    "point": point,
                    "credits": completed.get("credits", 0),
                })

        areas = []
        for tag, courses in buckets.items():
            weighted_total = sum(item["point"] * max(item.get("credits", 0), 1) for item in courses)
            credit_total = sum(max(item.get("credits", 0), 1) for item in courses)
            average = weighted_total / credit_total if credit_total else 0
            areas.append({
                "tag": tag,
                "label": TAG_LABELS.get(tag, tag),
                "score": round(average, 2),
                "course_count": len(courses),
                "evidence": sorted(courses, key=lambda item: item["point"], reverse=True)[:5],
            })

        areas.sort(key=lambda item: (item["score"], item["course_count"]), reverse=True)

        return {
            "student_id": student_id,
            "strong_areas": [area for area in areas if area["score"] >= 3.0][:5],
            "all_areas": areas,
        }

    def recommend_electives_by_strength(self, student_id: str, semester: int | None = None) -> dict[str, Any]:
        """
        Gecmis not paternine gore gelecek donem secmeli alan onerisi uret.

        Bu fonksiyon ders secimini LLM'e birakmaz; once transkriptten guclu
        alanlari hesaplar, sonra gelecek donem secmeli slotlarini bu alanlarla
        eslestirir.
        """
        student = self.get_student(student_id)
        if not student:
            return {"error": "Ogrenci bulunamadi"}

        target_semester = semester or (student.get("semester", 1) + 1)
        strength_profile = self.get_strength_profile(student_id)
        strong_areas = strength_profile.get("strong_areas", [])
        strong_tags = {area["tag"] for area in strong_areas[:4]}

        elective_candidates = []
        for course in self.courses:
            course_semester = course.get("semester", 0)
            name = str(course.get("name", "")).lower()
            code = str(course.get("code", "")).upper()
            description = str(course.get("description", "")).lower()
            is_elective = (
                code.startswith(("SEC", "SD", "ALN"))
                or "seçmeli" in name
                or "secmeli" in name
                or "seçmeli" in description
                or "secmeli" in description
            )
            if not is_elective or course_semester != target_semester:
                continue

            tags = self._infer_course_tags(course)
            matched_tags = self._matched_strength_tags(tags, strong_tags)
            score = sum(
                area["score"]
                for area in strong_areas
                if area["tag"] in matched_tags
            )

            elective_candidates.append({
                "code": course.get("code"),
                "name": course.get("name"),
                "credits": course.get("credits"),
                "semester": course_semester,
                "description": course.get("description", ""),
                "tags": tags,
                "matched_strengths": matched_tags,
                "fit_score": round(score, 2),
            })

        elective_candidates.sort(key=lambda item: (item["fit_score"], item["credits"] or 0), reverse=True)

        recommended_focus = []
        for area in strong_areas:
            if area["tag"] in {"math", "statistics", "ai", "theory"}:
                recommended_focus.append({
                    "area": area["label"],
                    "reason": f"Bu alandaki not ortalaman {area['score']} ve transkriptinde guclu kanit var.",
                    "evidence": area["evidence"][:4],
                })

        if not recommended_focus:
            recommended_focus = [
                {
                    "area": area["label"],
                    "reason": f"Bu alandaki not ortalaman {area['score']} ile iyi gorunuyor.",
                    "evidence": area["evidence"][:4],
                }
                for area in strong_areas[:3]
            ]

        strong_area_tags = {area["tag"] for area in strong_areas}
        if {"math", "statistics"} & strong_area_tags:
            evidence = []
            for area in strong_areas:
                if area["tag"] in {"math", "statistics"}:
                    evidence.extend(area["evidence"][:2])
            recommended_focus.insert(0, {
                "area": "yapay zeka/veri bilimi",
                "reason": "Matematik ve/veya istatistik derslerindeki basarin bu alanla iyi eslesiyor.",
                "evidence": evidence[:4],
            })

        return {
            "student_id": student_id,
            "student_name": student.get("name"),
            "current_semester": student.get("semester"),
            "target_semester": target_semester,
            "strong_areas": strong_areas,
            "recommended_focus": recommended_focus[:4],
            "candidate_electives": elective_candidates,
            "note": (
                "Bu oneri transkriptteki basari paternine ve ders katalogundaki "
                "secimlik slotlara gore uretilir. Gercek acilan ders listesi ayrica kontrol edilmelidir."
            ),
        }
