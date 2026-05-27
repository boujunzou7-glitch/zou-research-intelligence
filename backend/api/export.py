"""
文档导出接口
POST /api/export → 返回文件下载流
支持格式：.md / .txt / .docx
"""
import io
from fastapi import APIRouter
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel

router = APIRouter()


class ExportRequest(BaseModel):
    content:  str
    filename: str = "document"
    format:   str = "md"    # "md" | "txt" | "docx"


@router.post("/export")
async def export_document(req: ExportRequest):
    fmt = req.format.lower().lstrip(".")
    if fmt not in ("md", "txt", "docx"):
        return JSONResponse({"error": "format 必须是 md / txt / docx"}, status_code=400)

    # 净化文件名
    safe = "".join(c for c in req.filename if c.isalnum() or c in "-_ .").strip()
    # 去掉原始扩展名，后面统一加
    for ext in (".md", ".txt", ".docx", ".pdf"):
        if safe.lower().endswith(ext):
            safe = safe[: -len(ext)]
    safe = safe or "document"

    if fmt == "docx":
        try:
            from docx import Document
            doc = Document()
            for line in req.content.split("\n"):
                s = line.strip()
                if not s:
                    doc.add_paragraph("")
                elif s.startswith("### "):
                    doc.add_heading(s[4:], level=3)
                elif s.startswith("## "):
                    doc.add_heading(s[3:], level=2)
                elif s.startswith("# "):
                    doc.add_heading(s[2:], level=1)
                elif s.startswith(("- ", "• ")):
                    p = doc.add_paragraph(style="List Bullet")
                    p.add_run(s[2:])
                else:
                    doc.add_paragraph(s)
            buf = io.BytesIO()
            doc.save(buf)
            buf.seek(0)
            return StreamingResponse(
                buf,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="{safe}.docx"'},
            )
        except Exception as e:
            return JSONResponse({"error": f"生成 DOCX 失败: {e}"}, status_code=500)

    # md / txt
    mime = "text/markdown; charset=utf-8" if fmt == "md" else "text/plain; charset=utf-8"
    return StreamingResponse(
        io.BytesIO(req.content.encode("utf-8")),
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{safe}.{fmt}"'},
    )
