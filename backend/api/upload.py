"""
文档上传接口
支持 .txt / .pdf / .md 文件
解析文本 → 切分 → 写入FAISS向量库
"""
import io
from fastapi import APIRouter, BackgroundTasks, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from backend.agent import nodes
from backend.rag import retriever, docstore, profile_store

router = APIRouter()


def parse_text(content: bytes, filename: str) -> str:
    lower_name = filename.lower()
    if lower_name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF解析失败: {e}")
    elif lower_name.endswith(".docx"):
        try:
            from docx import Document
            doc = Document(io.BytesIO(content))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Word文档解析失败: {e}")
    else:
        # txt / md — 尝试 utf-8，失败则 gbk
        for enc in ("utf-8", "gbk", "latin-1"):
            try:
                return content.decode(enc)
            except UnicodeDecodeError:
                continue
        raise HTTPException(status_code=400, detail="文件编码无法识别")


async def _refresh_profile_if_needed(record: dict) -> dict | None:
    if record.get("doc_type") != "resume" or not record.get("is_primary_resume"):
        return profile_store.load_profile()
    profile = await nodes.run_profile_builder(record.get("text", ""), record["filename"])
    return profile_store.save_profile(profile)


def _save_fallback_profile(record: dict) -> dict | None:
    if record.get("doc_type") != "resume" or not record.get("is_primary_resume"):
        return profile_store.load_profile()
    profile = profile_store.fallback_profile(record["filename"], record.get("text", ""))
    return profile_store.save_profile(profile)


async def _build_profile_background(filename: str) -> None:
    record = docstore.get_record(filename)
    if not record or record.get("doc_type") != "resume" or not record.get("is_primary_resume"):
        return
    await _refresh_profile_if_needed(record)


def _rebuild_index() -> int:
    return retriever.rebuild(docstore.records_for_index())


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    doc_type: str = Form("general"),
    is_primary_resume: bool = Form(False),
):
    allowed = {".txt", ".pdf", ".md", ".docx"}
    filename = file.filename or "document"
    suffix  = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if suffix not in allowed:
        raise HTTPException(status_code=400, detail=f"仅支持 {allowed} 格式")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:   # 10MB 限制
        raise HTTPException(status_code=400, detail="文件不能超过 10MB")

    text = parse_text(content, filename)
    if not text.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    normalized_type = docstore.normalize_doc_type(doc_type)
    if doc_type == "auto":
        normalized_type = retriever.infer_doc_type(filename, text)
    if normalized_type == "resume" and not docstore.primary_resume():
        is_primary_resume = True

    chunk_count = retriever.count_chunks(
        text,
        {
            "source": filename,
            "doc_type": normalized_type,
            "is_primary_resume": is_primary_resume,
        },
    )
    record = docstore.save(
        filename,
        text,
        doc_type=normalized_type,
        is_primary_resume=is_primary_resume,
        chunk_count=chunk_count,
    )
    total_chunks = _rebuild_index()
    profile = _save_fallback_profile(record)
    if record.get("doc_type") == "resume" and record.get("is_primary_resume"):
        background_tasks.add_task(_build_profile_background, record["filename"])
    record.pop("text", None)

    return JSONResponse({
        "status":  "ok",
        "file":    filename,
        "doc":     record,
        "profile": profile,
        "chunks":  chunk_count,
        "total_chunks": total_chunks,
        "message": f"成功导入 {chunk_count} 个文本段落"
    })


@router.get("/docs/status")
async def docs_status():
    docstore.ensure_primary_resume()
    docs = docstore.list_records()
    return {
        "has_documents": retriever.has_documents() or bool(docs),
        "documents": docs,
        "profile": profile_store.load_profile(),
    }


@router.post("/docs/{filename}/primary")
async def set_primary_resume(filename: str):
    record = docstore.set_primary_resume(filename)
    if not record:
        raise HTTPException(status_code=404, detail="未找到可设为主简历的文档")
    profile = await _refresh_profile_if_needed(record)
    record.pop("text", None)
    return {"status": "ok", "doc": record, "profile": profile}


@router.delete("/docs/{filename}")
async def delete_document(filename: str):
    deleted = docstore.delete(filename)
    if not deleted:
        raise HTTPException(status_code=404, detail="文档不存在")
    total_chunks = _rebuild_index()
    primary = docstore.ensure_primary_resume()
    if primary:
        profile = await _refresh_profile_if_needed(docstore.get_record(primary["filename"]))
    else:
        profile_store.clear_profile()
        profile = None
    return {
        "status": "ok",
        "documents": docstore.list_records(),
        "total_chunks": total_chunks,
        "profile": profile,
    }
