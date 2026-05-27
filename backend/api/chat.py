"""Streaming chat API for the job assistant."""
import json
from collections import Counter
from typing import Dict, List

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.agent import nodes
from backend.rag import docstore, session_store

router = APIRouter()

EDIT_KEYWORDS = ["修改", "编辑", "改写", "重写", "润色", "调整", "优化这份", "帮我改"]
EDIT_TARGET_CUES = ["这份", "文档", "文件", "原文", "全文", "简历", "doc", "document", "resume"]
GENERATE_KEYWORDS = ["帮我写", "生成一份", "生成一个", "写一篇", "写一份", "创建文档", "新建文档"]


class ChatRequest(BaseModel):
    query: str
    history: List[Dict] = Field(default_factory=list)
    images: List[str] = Field(default_factory=list)
    mode: str = "general"


def sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def is_edit_intent(query: str) -> bool:
    has_action = any(keyword in query for keyword in EDIT_KEYWORDS)
    has_target = any(cue.lower() in query.lower() for cue in EDIT_TARGET_CUES)
    return has_action and has_target and docstore.has_docs()


def is_generate_intent(query: str) -> bool:
    return any(keyword in query for keyword in GENERATE_KEYWORDS)


def primary_source(docs: List[Dict]) -> str:
    if not docs:
        return ""
    return Counter(d.get("source", "") for d in docs).most_common(1)[0][0]


async def agent_stream(query: str, history: List[Dict], images: List[str], mode: str):
    mode = nodes.normalize_mode(mode)

    try:
        edit_mode = is_edit_intent(query)
        gen_mode = (not edit_mode) and is_generate_intent(query)

        if edit_mode:
            yield sse({"type": "step", "node": "planner", "label": "理解修改指令..."})
            plan = await nodes.run_planner(query, mode)
            yield sse({"type": "step_done", "node": "planner", "content": plan})

            yield sse({"type": "step", "node": "retriever", "label": "定位目标文档..."})
            docs = await nodes.run_retriever(query, mode)
            source = primary_source(docs)
            yield sse(
                {
                    "type": "step_done",
                    "node": "retriever",
                    "count": len(docs),
                    "label": f"定位到 {source}" if source else "未找到文档",
                }
            )

            original = docstore.get(source) or ""
            if not original:
                yield sse({"type": "step", "node": "analyst", "label": "分析信息..."})
                analysis = await nodes.run_analyst(query, docs, plan, mode=mode)
                yield sse({"type": "step_done", "node": "analyst", "content": analysis})
                yield sse({"type": "step", "node": "writer", "label": "生成答案..."})
                async for token in nodes.stream_writer(query, docs, analysis, plan, history, mode=mode):
                    yield sse({"type": "token", "content": token})
                yield sse({"type": "done", "sources": []})
                return

            yield sse({"type": "step", "node": "editor", "label": f"修改 {source}..."})
            edited = await nodes.run_editor(query, original, source, mode)
            yield sse({"type": "step_done", "node": "editor", "content": ""})
            yield sse(
                {
                    "type": "edited_doc",
                    "content": edited,
                    "source": source,
                    "label": f"已修改：{source}",
                }
            )
            yield sse({"type": "done", "sources": [source]})
            return

        if gen_mode:
            yield sse({"type": "step", "node": "planner", "label": "规划文档结构..."})
            plan = await nodes.run_planner(query, mode)
            yield sse({"type": "step_done", "node": "planner", "content": plan})

            yield sse({"type": "step", "node": "writer", "label": "生成文档内容..."})
            full_content = ""
            async for token in nodes.stream_writer(query, [], plan, plan, history, mode=mode):
                full_content += token
                yield sse({"type": "token", "content": token})
            yield sse({"type": "step_done", "node": "writer", "content": ""})
            yield sse(
                {
                    "type": "edited_doc",
                    "content": full_content,
                    "source": "generated_doc",
                    "label": "生成文档",
                }
            )
            yield sse({"type": "done", "sources": []})
            return

        yield sse({"type": "step", "node": "planner", "label": "规划分析问题..."})
        plan = await nodes.run_planner(query, mode)
        yield sse({"type": "step_done", "node": "planner", "content": plan})

        yield sse({"type": "step", "node": "retriever", "label": "检索相关资料..."})
        docs = await nodes.run_retriever(query, mode)
        yield sse(
            {
                "type": "step_done",
                "node": "retriever",
                "count": len(docs),
                "label": f"找到 {len(docs)} 个相关片段" if docs else "暂无资料，基于模型知识回答",
            }
        )

        image_analysis = ""
        if images:
            yield sse({"type": "step", "node": "image_analyst", "label": f"解析 {len(images)} 张图片..."})
            image_analysis = await nodes.run_image_analyst(query, images, mode)
            yield sse({"type": "step_done", "node": "image_analyst", "content": image_analysis})

        yield sse({"type": "step", "node": "analyst", "label": "分析整合信息..."})
        analysis = await nodes.run_analyst(query, docs, plan, image_analysis, mode)
        yield sse({"type": "step_done", "node": "analyst", "content": analysis})

        yield sse({"type": "step", "node": "writer", "label": "生成最终答案..."})
        full_text = ""
        async for token in nodes.stream_writer(query, docs, analysis, plan, history, mode=mode):
            full_text += token
            yield sse({"type": "token", "content": token})

        sources = list(dict.fromkeys(d.get("source", "") for d in docs)) if docs else []
        extra = {}
        if mode == "interview":
            session = session_store.append_interview_turn(query, full_text, sources)
            extra["session_turns"] = len(session.get("turns", []))
        yield sse({"type": "done", "sources": sources, **extra})

    except Exception as exc:
        yield sse({"type": "error", "message": str(exc)})


@router.post("/chat")
async def chat(req: ChatRequest):
    if not req.query.strip():
        return {"error": "问题不能为空"}

    return StreamingResponse(
        agent_stream(req.query, req.history, req.images, req.mode),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.get("/interview/session")
async def interview_session():
    return session_store.current_interview_session()
