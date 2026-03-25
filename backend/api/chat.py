"""
流式对话接口 — SSE (Server-Sent Events)

客户端收到的事件格式：
  data: {"type": "step",      "node": "planner",  "label": "..."}
  data: {"type": "step_done", "node": "planner",  "content": "..."}   ← 思考内容
  data: {"type": "step_done", "node": "retriever","count": 3}
  data: {"type": "step_done", "node": "analyst",  "content": "..."}   ← 分析内容
  data: {"type": "token",     "content": "..."}                        ← LLM流式token
  data: {"type": "done",      "sources": [...]}                        ← 引用来源
  data: {"type": "error",     "message": "..."}
"""
import json
from typing import List, Dict
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.agent import nodes
from backend.rag import retriever

router = APIRouter()


class ChatRequest(BaseModel):
    query: str
    history: List[Dict] = []


def sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


async def agent_stream(query: str, history: List[Dict]):
    try:
        # ── Step 1: Planner ────────────────────────────────────
        yield sse({"type": "step", "node": "planner", "label": "规划分析问题..."})
        plan = await nodes.run_planner(query)
        yield sse({"type": "step_done", "node": "planner", "content": plan})

        # ── Step 2: Retriever ───────────────────────────────────
        yield sse({"type": "step", "node": "retriever", "label": "检索相关文档..."})
        docs = await nodes.run_retriever(query)
        yield sse({
            "type":  "step_done",
            "node":  "retriever",
            "count": len(docs),
            "label": f"找到 {len(docs)} 个相关段落" if docs else "暂无上传文档，基于模型知识回答"
        })

        # ── Step 3: Analyst ────────────────────────────────────
        yield sse({"type": "step", "node": "analyst", "label": "分析文档内容..."})
        analysis = await nodes.run_analyst(query, docs, plan)
        yield sse({"type": "step_done", "node": "analyst", "content": analysis})

        # ── Step 4: Writer (streaming tokens) ──────────────────
        yield sse({"type": "step", "node": "writer", "label": "生成最终答案..."})
        async for token in nodes.stream_writer(query, docs, analysis, plan, history):
            yield sse({"type": "token", "content": token})

        # ── Done + sources ──────────────────────────────────────
        sources = list(dict.fromkeys(d["source"] for d in docs)) if docs else []
        yield sse({"type": "done", "sources": sources})

    except Exception as e:
        yield sse({"type": "error", "message": str(e)})


@router.post("/chat")
async def chat(req: ChatRequest):
    if not req.query.strip():
        return {"error": "问题不能为空"}

    return StreamingResponse(
        agent_stream(req.query, req.history),
        media_type="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        }
    )
