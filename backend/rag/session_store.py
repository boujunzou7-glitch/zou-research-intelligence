"""Lightweight local session records for interview practice."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List


SESSION_DIR = Path("data/sessions")
CURRENT_SESSION = SESSION_DIR / "interview_current.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_current() -> Dict:
    if not CURRENT_SESSION.exists():
        return {"type": "interview", "turns": [], "created_at": _now_iso()}
    try:
        raw = json.loads(CURRENT_SESSION.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"type": "interview", "turns": [], "created_at": _now_iso()}
    if not isinstance(raw, dict):
        return {"type": "interview", "turns": [], "created_at": _now_iso()}
    raw.setdefault("type", "interview")
    raw.setdefault("turns", [])
    raw.setdefault("created_at", _now_iso())
    return raw


def append_interview_turn(query: str, answer: str, sources: List[str]) -> Dict:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    session = _load_current()
    session["turns"].append(
        {
            "query": query,
            "answer": answer,
            "sources": sources,
            "created_at": _now_iso(),
        }
    )
    session["updated_at"] = _now_iso()
    tmp_path = CURRENT_SESSION.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(CURRENT_SESSION)
    return session


def current_interview_session() -> Dict:
    return _load_current()
