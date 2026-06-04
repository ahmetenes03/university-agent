"""
Conversation Memory - Kalici konusma gecmisi.

MEMORY NEDIR?
-------------
LLM'ler stateless'tir. Her istek onlar icin "ilk istek"tir.
Onceki konusmalari hatirlamazlar.

Memory bu sorunu cozer:
- Her mesaji kaydeder
- Yeni soru geldiginde onceki mesajlari da gonderir
- Boylece LLM "biraz once soyledigine gore" diyebilir

BU IMPLEMENTASYON:
------------------
- JSON dosyaya kaydetme (sunucu kapaninca silinmez)
- Her session_id icin ayri mesaj gecmisi
- Son N mesaji dondurur (context window siniri)
- Mesaj ozetleme (uzun konusmalarda)
- Session metadata (rol, olusturma zamani, mesaj sayisi)

ILERIDE NE YAPILABILIR?
-----------------------
- Onemli bilgileri cikar (ogrenci hedefleri, tercihler...)
- Vector-based memory search (onceki konusmalarda ara)
- Long-term user profile olustur
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[2]
MEMORY_DIR = BASE_DIR / "data" / "memory"


@dataclass
class Message:
    """Tek bir mesaj."""
    role: str  # "user" veya "assistant"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Session:
    """Bir konusma oturumu."""
    session_id: str
    user_role: str = "student"  # student veya advisor
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    messages: list[Message] = field(default_factory=list)

    def add_message(self, role: str, content: str) -> None:
        """Mesaj ekle."""
        self.messages.append(Message(role=role, content=content))

    def get_recent(self, limit: int = 10) -> list[dict[str, str]]:
        """Son N mesaji dondur."""
        recent = self.messages[-limit:]
        return [{"role": m.role, "content": m.content, "timestamp": m.timestamp} for m in recent]

    def get_summary(self) -> str:
        """Konusma ozeti olustur (basit)."""
        if not self.messages:
            return "Henuz konusma yok."
        
        user_messages = [m.content for m in self.messages if m.role == "user"]
        if not user_messages:
            return "Henuz soru sorulmadi."
        
        # Son 3 soruyu ozetle
        recent_questions = user_messages[-3:]
        return f"Son sorular: {'; '.join(recent_questions)}"

    def message_count(self) -> int:
        return len(self.messages)


class ConversationMemory:
    """Kalici konusma gecmisi yonetimi (JSON dosya tabanli)."""

    def __init__(self, max_messages: int = 20, summary_threshold: int = 15):
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        self.sessions: dict[str, Session] = {}
        self.max_messages = max_messages
        self.summary_threshold = summary_threshold  # Bu sayidan sonra ozetle

        # Varsa eski session'lari yukle
        self._load_all_sessions()

    def _get_session_path(self, session_id: str) -> Path:
        """Session dosya yolunu dondur."""
        # Guvenli dosya adi (slash vs ozel karakterleri kaldir)
        safe_id = session_id.replace("/", "_").replace("\\", "_")
        return MEMORY_DIR / f"{safe_id}.json"

    def _load_session(self, session_id: str) -> Session | None:
        """Tek bir session'i dosyadan yukle."""
        path = self._get_session_path(session_id)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            session = Session(
                session_id=data["session_id"],
                user_role=data.get("user_role", "student"),
                created_at=data.get("created_at", datetime.now().isoformat()),
                messages=[Message(**m) for m in data.get("messages", [])],
            )
            return session
        except (json.JSONDecodeError, KeyError):
            return None

    def _save_session(self, session_id: str) -> None:
        """Session'i dosyaya kaydet."""
        if session_id not in self.sessions:
            return

        session = self.sessions[session_id]
        data = {
            "session_id": session.session_id,
            "user_role": session.user_role,
            "created_at": session.created_at,
            "messages": [asdict(m) for m in session.messages],
        }

        path = self._get_session_path(session_id)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def _load_all_sessions(self) -> None:
        """Tum session'lari dosyalardan yukle."""
        if not MEMORY_DIR.exists():
            return

        for file_path in MEMORY_DIR.glob("*.json"):
            session_id = file_path.stem
            session = self._load_session(session_id)
            if session:
                self.sessions[session_id] = session

    def add_message(self, session_id: str, role: str, content: str, user_role: str = "student") -> None:
        """Bir mesaji session'a ekle."""
        if session_id not in self.sessions:
            self.sessions[session_id] = Session(
                session_id=session_id,
                user_role=user_role,
            )

        session = self.sessions[session_id]
        session.add_message(role, content)

        # Eski mesajlari sil (memory limit)
        if len(session.messages) > self.max_messages:
            # Son max_messages kadarini tut
            session.messages = session.messages[-self.max_messages:]

        # Dosyaya kaydet
        self._save_session(session_id)

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        """Bir session'in mesaj gecmisini dondur."""
        if session_id not in self.sessions:
            # Dosyadan yuklemeyi dene
            session = self._load_session(session_id)
            if session:
                self.sessions[session_id] = session
            else:
                return []

        return self.sessions[session_id].get_recent(self.max_messages)

    def get_session(self, session_id: str) -> Session | None:
        """Session objesini dondur (detayli bilgi icin)."""
        if session_id not in self.sessions:
            return self._load_session(session_id)
        return self.sessions[session_id]

    def get_session_summary(self, session_id: str) -> str:
        """Bir session'in ozetini dondur."""
        session = self.get_session(session_id)
        if not session:
            return "Session bulunamadi."
        return session.get_summary()

    def clear_session(self, session_id: str) -> None:
        """Bir session'in gecmisini sil (dosya dahil)."""
        if session_id in self.sessions:
            del self.sessions[session_id]

        path = self._get_session_path(session_id)
        if path.exists():
            path.unlink()

    def list_sessions(self) -> list[dict[str, Any]]:
        """Tum session'larin listesini dondur."""
        result = []
        for sid, session in self.sessions.items():
            result.append({
                "session_id": sid,
                "user_role": session.user_role,
                "created_at": session.created_at,
                "message_count": session.message_count(),
                "summary": session.get_summary(),
            })
        return result

    def get_session_count(self) -> int:
        """Aktif session sayisi."""
        return len(self.sessions)
