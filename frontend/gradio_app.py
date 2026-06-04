"""
Gradio Frontend - Profesyonel chat arayuzu.

GRADIO NEDIR?
-------------
- AI/ML uygulamalari icin optimize edilmis UI framework
- Modern chat arayuzleri, dosya yukleme, tema destegi
- Streamlit'ten cok daha profesyonel gorunur

NASIL CALISTIRILIR?
-------------------
python frontend/gradio_app.py
"""

from __future__ import annotations

import json
import uuid
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import gradio as gr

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


def get_json(url: str) -> dict[str, Any] | list | None:
    """GET istegi gonder."""
    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return None


def get_student_profile(student_id: str, api_base: str) -> str:
    """Ogrenci profilini markdown olarak getir."""
    if not student_id:
        return "⚠️ Lutfen bir ogrenci ID girin"

    students = get_json(f"{api_base.rstrip('/')}/students")
    if not students:
        return "❌ API'ye baglanilamadi"

    student = None
    for s in students:
        if s.get("student_id") == student_id:
            student = s
            break

    if not student:
        return f"❌ Ogrenci bulunamadi: {student_id}"

    progress = get_json(f"{api_base.rstrip('/')}/students/{student_id}/progress")
    eligible = get_json(f"{api_base.rstrip('/')}/students/{student_id}/eligible-courses")

    html = f"""
### 👤 {student.get('name', '')}
| Bilgi | Deger |
|-------|-------|
| **Ogrenci No** | {student.get('student_id')} |
| **Bolum** | {student.get('department', '-')} |
| **GPA** | {student.get('current_gpa', 0)} |
| **Donem** | {student.get('semester', 0)} |
| **Tamamlanan Kredi** | {student.get('completed_credits', 0)}/{student.get('required_credits', 240)} |
"""

    if progress and "error" not in progress:
        html += f"""
| **Ilerleme** | {progress['progress_percent']}% |
| **Kalan Ders** | {progress['remaining_courses_count']} |
"""

    html += "\n---\n"

    if eligible:
        html += "\n### 📚 Alinabilecek Dersler\n"
        for c in eligible:
            prereq_text = f" (Onkosul: {', '.join(c['prerequisites'])})" if c.get("prerequisites") else ""
            html += f"- **{c['code']}** - {c['name']} ({c['credits']} AKTS){prereq_text}\n"

    return html


def chat_with_rag(
    message: str,
    history: list[tuple[str | None, str | None]],
    session_id: str,
    role: str,
    student_id: str,
    api_base: str,
) -> list[tuple[str | None, str | None]]:
    """RAG servisine soru sor ve cevabi dondur."""
    if not message.strip():
        return history

    try:
        payload = {
            "message": message,
            "session_id": session_id,
            "role": role,
            "student_id": student_id,
        }
        result = post_json(f"{api_base.rstrip('/')}/chat", payload)
        history.append((message, result["answer"]))
    except RuntimeError as exc:
        history.append((message, f"❌ Hata: {exc}"))

    return history


def update_profile(student_id: str, api_base: str) -> str:
    """Profil panelini guncelle."""
    return get_student_profile(student_id, api_base)


def create_app() -> gr.Blocks:
    """Gradio arayuzunu olustur."""

    theme = gr.themes.Soft(
        primary_hue="blue",
        secondary_hue="slate",
        font=gr.themes.GoogleFont("Inter"),
    )

    with gr.Blocks(
        title="Universite Asistan",
    ) as app:
        gr.Markdown(
            """
            # 🎓 Universite Asistan
            Dokumanlara dayali RAG chatbot — Soru sor, kaynakli cevap al
            """,
            elem_classes=["main-header"],
        )

        session_id = gr.State(value=str(uuid.uuid4()))

        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    label="Sohbet",
                    height=500,
                    avatar_images=("👤", "🎓"),
                )
                msg = gr.Textbox(
                    label="Sorunu yaz...",
                    placeholder="Ornek: Bu donem hangi dersi almaliyim?",
                    lines=2,
                )
                with gr.Row():
                    clear_btn = gr.Button("🗑️ Temizle", variant="secondary")
                    send_btn = gr.Button("📤 Gonder", variant="primary")

            with gr.Column(scale=1):
                gr.Markdown("### ⚙️ Ayarlar")

                api_base = gr.Textbox(
                    label="API URL",
                    value=DEFAULT_API_BASE,
                    lines=1,
                )

                role = gr.Radio(
                    choices=["student", "advisor"],
                    value="student",
                    label="Rol",
                )

                student_id = gr.Textbox(
                    label="Ogrenci ID",
                    value="232923049",
                    lines=1,
                )

                profile_btn = gr.Button("🔄 Profili Yukle", variant="secondary")

                gr.Markdown("---")
                profile_display = gr.Markdown(
                    value="💡 Profili yuklemek icin butona basin",
                    elem_classes=["profile-box"],
                )

        msg.submit(
            fn=chat_with_rag,
            inputs=[msg, chatbot, session_id, role, student_id, api_base],
            outputs=[chatbot],
        ).then(lambda: "", outputs=[msg])

        send_btn.click(
            fn=chat_with_rag,
            inputs=[msg, chatbot, session_id, role, student_id, api_base],
            outputs=[chatbot],
        ).then(lambda: "", outputs=[msg])

        clear_btn.click(
            fn=lambda: [],
            outputs=[chatbot],
        )

        profile_btn.click(
            fn=update_profile,
            inputs=[student_id, api_base],
            outputs=[profile_display],
        )

        student_id.change(
            fn=update_profile,
            inputs=[student_id, api_base],
            outputs=[profile_display],
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.launch(
        server_name="127.0.0.1",
        server_port=7861,
        theme=gr.themes.Soft(
            primary_hue="blue",
            secondary_hue="slate",
            font=gr.themes.GoogleFont("Inter"),
        ),
        css="""
        .main-header {
            text-align: center;
            margin-bottom: 10px;
        }
        .profile-box {
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            padding: 15px;
            background: #f8f9fa;
        }
        """,
    )
