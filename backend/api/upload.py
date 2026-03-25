"""
文档上传接口
支持 .txt / .pdf / .md 文件
解析文本 → 切分 → 写入FAISS向量库
"""
import io
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from backend.rag import retriever

router = APIRouter()


def parse_text(content: bytes, filename: str) -> str:
    if filename.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF解析失败: {e}")
    elif filename.endswith(".docx"):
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


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    allowed = {".txt", ".pdf", ".md", ".docx"}
    suffix  = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""

    if suffix not in allowed:
        raise HTTPException(status_code=400, detail=f"仅支持 {allowed} 格式")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:   # 10MB 限制
        raise HTTPException(status_code=400, detail="文件不能超过 10MB")

    text = parse_text(content, file.filename)
    if not text.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    chunk_count = retriever.add_documents(
        [text],
        metadatas=[{"source": file.filename}]
    )

    return JSONResponse({
        "status":  "ok",
        "file":    file.filename,
        "chunks":  chunk_count,
        "message": f"成功导入 {chunk_count} 个文本段落"
    })


@router.get("/docs/status")
async def docs_status():
    return {"has_documents": retriever.has_documents()}
