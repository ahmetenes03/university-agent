"""
Streamlit Frontend - Güzellestirilmis chat arayuzu.

STREAMLIT NEDIR?
----------------
- Python ile web arayuzu olusturma kutuphanesi
- Kod yazarak hizli UI yapabilirsin
- Data Science / AI projelerinde populer

NASIL CALISTIRILIR?
-------------------
streamlit run frontend/app.py
"""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st

DEFAULT_API_BASE = "http://127.0.0.1:8000"


def post_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST istegi gonder."""
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"API baglantisi kurulamadi: {exc.reason}") from exc


def get_json(url: str) -> dict[str, Any]:
    """GET istegi gonder."""
    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return {}


def render_sources(sources: list[dict[str, Any]]) -> None:
    """Kaynaklari güzel bir sekilde göster."""
    if not sources:
        return

    with st.expander(f"📚 Kaynaklar ({len(sources)})"):
        for i, src in enumerate(sources, 1):
            col1, col2 = st.columns([1, 3])
            with col1:
                st.markdown(f"**Kaynak {i}**")
                st.caption(f"`{src['source']}`")
                st.caption(f"📁 {src['category']}")
                if src.get("distance") is not None:
                    st.caption(f"🎯 Benzerlik: {1 - src['distance']:.1%}")
            with col2:
                st.markdown(f"> {src['chunk']}")
            if i < len(sources):
                st.divider()


def main() -> None:
    st.set_page_config(
        page_title="Universite Asistan",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Custom CSS
    st.markdown("""
        <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: 700;
            color: #1f77b4;
            text-align: center;
            margin-bottom: 0.5rem;
        }
        .sub-header {
            font-size: 1rem;
            color: #666;
            text-align: center;
            margin-bottom: 2rem;
        }
        .stChatMessage {
            border-radius: 12px;
            padding: 1rem;
        }
        </style>
    """, unsafe_allow_html=True)

    # Session state baslat
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "api_base" not in st.session_state:
        st.session_state.api_base = DEFAULT_API_BASE

    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Ayarlar")
        
        api_base = st.text_input(
            "API URL",
            value=st.session_state.api_base,
            help="Backend API adresi",
        )
        st.session_state.api_base = api_base

        session_id = st.text_input(
            "Session ID",
            value="demo_session",
            help="Her session ayri konusma gecmisi tutar",
        )

        role = st.selectbox(
            "Rol",
            options=["student", "advisor"],
            index=0,
            help="Ogrenci veya danisman rolü",
        )

        student_id = st.text_input(
            "Ogrenci ID",
            value="202400001",
            help="Kisilesel cevaplar icin ogrenci ID",
        )

        # Ogrenci profilini goster
        if student_id:
            students_data = get_json(f"{api_base.rstrip('/')}/students")
            if students_data:
                for s in students_data:
                    if s.get("student_id") == student_id:
                        st.divider()
                        st.markdown("### 👤 Ogrenci Profili")
                        st.markdown(f"**{s.get('name', '')}**")
                        st.caption(f"{s.get('department', '')}")
                        st.metric("GPA", s.get("gpa", 0))
                        st.metric("Donem", s.get("semester", 0))
                        break

            # Mezuniyet ilerlemesi
            progress_data = get_json(f"{api_base.rstrip('/')}/students/{student_id}/progress")
            if progress_data and "error" not in progress_data:
                st.divider()
                st.markdown("### 🎓 Mezuniyet Ilerlemesi")
                st.progress(progress_data.get("progress_percent", 0) / 100)
                st.caption(
                    f"{progress_data.get('completed_credits', 0)}/{progress_data.get('required_credits', 0)} AKTS "
                    f"({progress_data.get('progress_percent', 0)}%)"
                )
                st.metric("Kalan Ders", progress_data.get("remaining_courses_count", 0))

            # Alinabilecek dersler
            eligible_data = get_json(f"{api_base.rstrip('/')}/students/{student_id}/eligible-courses")
            if eligible_data:
                st.divider()
                st.markdown("### 📚 Alinabilecek Dersler")
                for course in eligible_data:
                    with st.expander(f"{course['code']} - {course['name']}"):
                        st.caption(f"AKTS: {course['credits']} | Donem: {course['semester']}")
                        if course.get("prerequisites"):
                            st.caption(f"Onkosullar: {', '.join(course['prerequisites'])}")
                        else:
                            st.caption("Onkosul yok")

        st.divider()

        # API saglik kontrolu
        health = get_json(f"{api_base.rstrip('/')}/health")
        if health.get("status") == "ok":
            st.success("✅ API Bagli")
        else:
            st.error("❌ API Bagli Degil")

        # Stats
        stats = get_json(f"{api_base.rstrip('/')}/stats")
        if stats:
            st.divider()
            st.markdown("### 📊 Istatistikler")
            st.metric("Dokuman Parcalari", stats.get("total_chunks", 0))
            st.metric("Aktif Session", stats.get("active_sessions", 0))

        st.divider()

        # Dokuman ekleme bilgisi
        st.markdown("### 📝 Dokuman Ekleme")
        st.markdown(
            "1. `data/documents/` klasorune `.md` veya `.txt` dosyasi ekle\n"
            "2. Terminalde `python -m app.services.ingest --reset` calistir\n"
            "3. Frontend'den soru sor"
        )

        # Temizle butonu
        if st.button("🗑️ Session Gecmisini Temizle", type="secondary"):
            try:
                post_json(f"{api_base.rstrip('/')}/memory/clear?session_id={session_id}", {})
                st.session_state.messages = []
                st.success("Session gecmisi temizlendi!")
                st.rerun()
            except Exception as e:
                st.error(f"Temizleme hatasi: {e}")

    # Ana baslik
    st.markdown('<p class="main-header">🎓 Universite Asistan</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Dokumanlara dayali RAG chatbot — Soru sor, kaynakli cevap al</p>', unsafe_allow_html=True)

    # Chat gecmisi
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # Chat input
    if user_input := st.chat_input("Sorunu yaz..."):
        # Kullanici mesajini ekle
        st.session_state.messages.append({"role": "user", "content": user_input})

        with st.chat_message("user"):
            st.markdown(user_input)

        # API'ye gonder
        with st.chat_message("assistant"):
            with st.spinner("🔍 Dokumanlarda araniyorum..."):
                try:
                    payload = {
                        "message": user_input,
                        "session_id": session_id,
                        "role": role,
                        "student_id": student_id,
                    }
                    result = post_json(f"{api_base.rstrip('/')}/chat", payload)

                    # Cevabi goster
                    st.markdown(result["answer"])

                    # Kaynaklari goster
                    if result.get("sources"):
                        render_sources(result["sources"])

                    # Mesaji kaydet
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": result["answer"],
                    })

                    # Rerun to update sidebar stats
                    st.rerun()

                except RuntimeError as exc:
                    error_msg = f"❌ Hata: {exc}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                    })


if __name__ == "__main__":
    main()
