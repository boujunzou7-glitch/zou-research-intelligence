"""
RAG Pipeline:
  文档 → 切分(chunk) → embedding → FAISS向量库 → 相似度检索 → 返回top-k段落
"""
import os
from typing import List
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.config import EMBED_MODEL, FAISS_INDEX_PATH, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K

_embeddings   = None
_vectorstore  = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        # 首次运行会自动下载 ~80MB 的模型
        _embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return _embeddings


def add_documents(texts: List[str], metadatas: List[dict] = None) -> int:
    """切分文本并存入FAISS，返回新增chunk数量"""
    global _vectorstore

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    docs = splitter.create_documents(texts, metadatas=metadatas or [{}] * len(texts))

    emb = get_embeddings()
    if _vectorstore is None:
        _vectorstore = FAISS.from_documents(docs, emb)
    else:
        _vectorstore.add_documents(docs)

    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    _vectorstore.save_local(FAISS_INDEX_PATH)
    return len(docs)


def search(query: str, k: int = TOP_K) -> List[str]:
    """检索最相关的 k 个文本段落"""
    global _vectorstore

    if _vectorstore is None:
        if os.path.exists(FAISS_INDEX_PATH):
            emb = get_embeddings()
            _vectorstore = FAISS.load_local(
                FAISS_INDEX_PATH, emb, allow_dangerous_deserialization=True
            )
        else:
            return []

    results = _vectorstore.similarity_search(query, k=k)
    return [
        {"content": doc.page_content, "source": doc.metadata.get("source", "未知来源")}
        for doc in results
    ]


def has_documents() -> bool:
    return _vectorstore is not None or os.path.exists(FAISS_INDEX_PATH)
