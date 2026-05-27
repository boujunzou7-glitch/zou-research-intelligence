"""Persistent full-text document store.

FAISS stores chunks for retrieval; this module stores complete parsed text so
features such as resume rewriting and full-document editing survive restarts.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


DOCSTORE_DIR = Path("data/docstore")
DOCSTORE_PATH = DOCSTORE_DIR / "documents.json"
VALID_DOC_TYPES = {"resume", "jd", "interview", "exam", "general"}

_store: Dict[str, Dict] = {}
_loaded = False


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_doc_type(doc_type: str = "general") -> str:
    return doc_type if doc_type in VALID_DOC_TYPES else "general"


def _new_doc_id() -> str:
    return uuid.uuid4().hex[:12]


def _normalize_record(filename: str, value: Dict) -> Optional[Dict]:
    if not isinstance(value, dict) or not isinstance(value.get("text"), str):
        return None

    record = dict(value)
    record["filename"] = str(record.get("filename") or filename)
    record["text"] = record["text"]
    record["doc_id"] = str(record.get("doc_id") or _new_doc_id())
    record["doc_type"] = normalize_doc_type(str(record.get("doc_type") or "general"))
    record["is_primary_resume"] = bool(record.get("is_primary_resume")) and record["doc_type"] == "resume"
    record["chunk_count"] = int(record.get("chunk_count") or 0)
    record["created_at"] = record.get("created_at") or _now_iso()
    record["updated_at"] = record.get("updated_at") or record["created_at"]
    return record


def _load() -> None:
    global _loaded, _store
    if _loaded:
        return
    if DOCSTORE_PATH.exists():
        try:
            raw = json.loads(DOCSTORE_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                normalized = {}
                for name, value in raw.items():
                    record = _normalize_record(str(name), value)
                    if record:
                        normalized[record["filename"]] = record
                _store = normalized
        except json.JSONDecodeError:
            _store = {}
    _loaded = True


def _flush() -> None:
    DOCSTORE_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = DOCSTORE_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(_store, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    tmp_path.replace(DOCSTORE_PATH)


def save(
    filename: str,
    text: str,
    doc_type: str = "general",
    is_primary_resume: bool = False,
    chunk_count: int = 0,
) -> Dict:
    _load()
    previous = _store.get(filename, {})
    normalized_type = normalize_doc_type(doc_type)
    if is_primary_resume and normalized_type == "resume":
        for record in _store.values():
            record["is_primary_resume"] = False

    _store[filename] = {
        "filename": filename,
        "doc_id": previous.get("doc_id") or _new_doc_id(),
        "doc_type": normalized_type,
        "is_primary_resume": bool(is_primary_resume) and normalized_type == "resume",
        "chunk_count": int(chunk_count or 0),
        "text": text,
        "created_at": previous.get("created_at") or _now_iso(),
        "updated_at": _now_iso(),
    }
    _flush()
    return dict(_store[filename])


def get(filename: str) -> Optional[str]:
    _load()
    record = _store.get(filename)
    return record.get("text") if record else None


def get_record(filename: str) -> Optional[Dict[str, str]]:
    _load()
    record = _store.get(filename)
    return dict(record) if record else None


def list_docs() -> List[str]:
    _load()
    return list(_store.keys())


def list_records(include_text: bool = False) -> List[Dict]:
    _load()
    records = []
    for record in _store.values():
        item = dict(record)
        if not include_text:
            item.pop("text", None)
        records.append(item)
    return sorted(records, key=lambda r: r.get("updated_at", ""), reverse=True)


def records_for_index() -> List[Dict]:
    return list_records(include_text=True)


def primary_resume() -> Optional[Dict]:
    _load()
    for record in _store.values():
        if record.get("is_primary_resume") and record.get("doc_type") == "resume":
            return dict(record)
    for record in _store.values():
        if record.get("doc_type") == "resume":
            return dict(record)
    return None


def ensure_primary_resume() -> Optional[Dict]:
    _load()
    selected = primary_resume()
    if not selected:
        return None
    if selected.get("is_primary_resume"):
        return selected
    return set_primary_resume(selected["filename"])


def set_primary_resume(filename: str) -> Optional[Dict]:
    _load()
    if filename not in _store or _store[filename].get("doc_type") != "resume":
        return None
    for record in _store.values():
        record["is_primary_resume"] = False
    _store[filename]["is_primary_resume"] = True
    _store[filename]["updated_at"] = _now_iso()
    _flush()
    return dict(_store[filename])


def has_docs() -> bool:
    _load()
    return bool(_store)


def delete(filename: str) -> bool:
    _load()
    if filename not in _store:
        return False
    del _store[filename]
    _flush()
    return True
