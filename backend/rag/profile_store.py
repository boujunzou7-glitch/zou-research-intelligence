"""Persistent primary-resume profile cache."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional


PROFILE_DIR = Path("data/profile")
PROFILE_PATH = PROFILE_DIR / "profile.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_profile() -> Optional[Dict]:
    if not PROFILE_PATH.exists():
        return None
    try:
        raw = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return raw if isinstance(raw, dict) else None


def save_profile(profile: Dict) -> Dict:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    data = dict(profile)
    data["updated_at"] = _now_iso()
    tmp_path = PROFILE_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(PROFILE_PATH)
    return data


def clear_profile() -> None:
    if PROFILE_PATH.exists():
        PROFILE_PATH.unlink()


def fallback_profile(filename: str, text: str) -> Dict:
    """Create a conservative profile when the LLM profile builder is unavailable."""
    compact = re.sub(r"\s+", " ", text).strip()
    keywords = []
    for word in (
        "AI", "产品经理", "RAG", "Agent", "数据分析", "B端", "项目管理",
        "Python", "SQL", "大模型", "知识库", "运营", "增长", "用户研究",
    ):
        if word.lower() in compact.lower():
            keywords.append(word)
    return {
        "source": filename,
        "name": "",
        "target_roles": [],
        "strengths": [],
        "weaknesses": [],
        "project_keywords": keywords[:12],
        "resume_summary": compact[:600],
        "generated_by": "fallback",
        "updated_at": _now_iso(),
    }
