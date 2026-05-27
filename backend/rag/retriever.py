"""RAG retriever backed by a local FAISS index."""
import os
import shutil
from typing import Iterable, List, Optional

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBED_MODEL,
    FAISS_INDEX_PATH,
    TOP_K,
)

_embeddings = None
_vectorstore = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        try:
            _embeddings = HuggingFaceEmbeddings(
                model_name=EMBED_MODEL,
                model_kwargs={"local_files_only": True},
            )
        except Exception:
            _embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return _embeddings


def _split_documents(texts: List[str], metadatas: List[dict]):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    base_metadatas = metadatas or [{}] * len(texts)
    enriched_metadatas = []
    for i, text in enumerate(texts):
        meta = dict(base_metadatas[i])
        meta.setdefault("doc_type", infer_doc_type(meta.get("source", ""), text))
        enriched_metadatas.append(meta)
    return splitter.create_documents(texts, metadatas=enriched_metadatas)


def infer_doc_type(source: str = "", text: str = "") -> str:
    """Best-effort document type for retrieval routing."""
    haystack = f"{source}\n{text[:3000]}".lower()
    if any(x in haystack for x in ("岗位职责", "任职要求", "职位描述", "jd", "job description")):
        return "jd"
    if any(x in haystack for x in ("简历", "resume", "cv", "教育经历", "工作经历", "项目经历", "求职意向")):
        return "resume"
    if any(x in haystack for x in ("面经", "面试", "interview", "大厂", "产品经理", "ai 产品")):
        return "interview"
    if any(x in haystack for x in ("行测", "笔试", "国企", "央企", "科技岗", "资料分析", "判断推理")):
        return "exam"
    return "general"


def add_documents(texts: List[str], metadatas: List[dict] = None) -> int:
    """Split documents, add them to FAISS, and persist the index."""
    global _vectorstore

    docs = _split_documents(texts, metadatas or [{}] * len(texts))

    emb = get_embeddings()
    if _vectorstore is None:
        _vectorstore = FAISS.from_documents(docs, emb)
    else:
        _vectorstore.add_documents(docs)

    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    _vectorstore.save_local(FAISS_INDEX_PATH)
    return len(docs)


def count_chunks(text: str, metadata: Optional[dict] = None) -> int:
    return len(_split_documents([text], [metadata or {}]))


def rebuild(records: List[dict]) -> int:
    """Rebuild the FAISS index from the full-text docstore records."""
    global _vectorstore

    texts = []
    metadatas = []
    for record in records:
        text = record.get("text", "")
        if not text.strip():
            continue
        texts.append(text)
        metadatas.append(
            {
                "source": record.get("filename", "未知来源"),
                "doc_id": record.get("doc_id", ""),
                "doc_type": record.get("doc_type") or infer_doc_type(record.get("filename", ""), text),
                "is_primary_resume": bool(record.get("is_primary_resume")),
            }
        )

    if os.path.exists(FAISS_INDEX_PATH):
        shutil.rmtree(FAISS_INDEX_PATH)
    _vectorstore = None
    if not texts:
        return 0

    docs = _split_documents(texts, metadatas)
    emb = get_embeddings()
    _vectorstore = FAISS.from_documents(docs, emb)
    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    _vectorstore.save_local(FAISS_INDEX_PATH)
    return len(docs)


def _ensure_vectorstore() -> bool:
    global _vectorstore
    if _vectorstore is not None:
        return True
    if not os.path.exists(FAISS_INDEX_PATH):
        return False
    emb = get_embeddings()
    _vectorstore = FAISS.load_local(
        FAISS_INDEX_PATH,
        emb,
        allow_dangerous_deserialization=True,
    )
    return True


def _matches_type(doc, include: Optional[Iterable[str]], exclude: Optional[Iterable[str]]) -> bool:
    source = doc.metadata.get("source", "")
    doc_type = doc.metadata.get("doc_type") or infer_doc_type(source, doc.page_content)
    if include and doc_type not in include:
        return False
    if exclude and doc_type in exclude:
        return False
    return True


def search(
    query: str,
    k: int = TOP_K,
    include_types: Optional[List[str]] = None,
    exclude_types: Optional[List[str]] = None,
) -> List[dict]:
    """Return the most relevant chunks, optionally filtered by document type."""
    try:
        if not _ensure_vectorstore():
            return []

        fetch_k = max(k * 4, 12) if (include_types or exclude_types) else k
        results = _vectorstore.similarity_search(query, k=fetch_k)
        if include_types or exclude_types:
            results = [
                doc for doc in results
                if _matches_type(doc, include_types, exclude_types)
            ][:k]
    except Exception as exc:
        print(f"[retriever] search failed: {exc}")
        return []

    return [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source", "未知来源"),
            "doc_id": doc.metadata.get("doc_id", ""),
            "doc_type": doc.metadata.get("doc_type") or infer_doc_type(doc.metadata.get("source", ""), doc.page_content),
            "is_primary_resume": bool(doc.metadata.get("is_primary_resume")),
        }
        for doc in results
    ]


def has_documents() -> bool:
    return _vectorstore is not None or os.path.exists(FAISS_INDEX_PATH)
