"""
Agent 节点定义 — 四个步骤：
  planner  → 理解问题，制定检索策略
  retriever→ 调用RAG工具，拉取相关文档
  analyst  → 分析文档，提炼关键信息
  writer   → 生成最终答案（支持流式输出）
"""
from typing import List, Dict, AsyncIterator
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from backend.config import GROQ_API_KEY, MODEL_NAME
from backend import rag

llm = ChatGroq(
    model=MODEL_NAME,
    api_key=GROQ_API_KEY,
    max_tokens=2048,
)

llm_stream = ChatGroq(
    model=MODEL_NAME,
    api_key=GROQ_API_KEY,
    max_tokens=2048,
    streaming=True,
)


async def run_planner(query: str) -> str:
    """分析用户问题，生成检索关键词和思路"""
    resp = await llm.ainvoke([
        SystemMessage(content=(
            "你是一个研究助手的规划器。用户提出问题后，你需要：\n"
            "1. 理解问题的核心意图\n"
            "2. 提取2-3个最佳检索关键词\n"
            "3. 简要说明分析思路\n"
            "回答控制在100字以内，用中文。"
        )),
        HumanMessage(content=f"用户问题：{query}")
    ])
    return resp.content


async def run_retriever(query: str) -> List[str]:
    """从向量库检索相关文档段落"""
    return rag.retriever.search(query)


async def run_analyst(query: str, documents: List[Dict], plan: str) -> str:
    """根据检索结果，分析并提炼关键信息"""
    if not documents:
        return "未找到相关文档，将基于模型自身知识回答。"

    doc_text = "\n\n---\n\n".join(
        f"[段落{i+1}]\n{d['content']}" for i, d in enumerate(documents)
    )
    resp = await llm.ainvoke([
        SystemMessage(content=(
            "你是一个信息分析师。根据提供的文档段落，提炼与用户问题最相关的关键信息。"
            "用要点形式列出，控制在200字以内，用中文。"
        )),
        HumanMessage(content=(
            f"用户问题：{query}\n\n"
            f"分析计划：{plan}\n\n"
            f"检索到的文档：\n{doc_text}"
        ))
    ])
    return resp.content


async def stream_writer(
    query: str,
    documents: List[Dict],
    analysis: str,
    plan: str,
    history: List[Dict] = None,
) -> AsyncIterator[str]:
    """流式生成最终答案"""
    doc_context = ""
    if documents:
        doc_context = "\n\n".join(
            f"[参考段落{i+1}]\n{d['content']}" for i, d in enumerate(documents)
        )

    system = (
        "你是一个专业的AI研究助手。请根据分析结果和参考文档，给出清晰、结构化的回答。\n"
        "- 如有文档支撑，引用具体内容\n"
        "- 没有相关文档时，基于知识直接回答\n"
        "- 使用Markdown格式，包含标题和要点\n"
        "- 用中文回答"
    )

    user_content = f"问题：{query}\n\n分析摘要：{analysis}"
    if doc_context:
        user_content += f"\n\n参考文档：\n{doc_context}"

    messages = [SystemMessage(content=system)]
    # 注入对话历史（最近3轮）
    for h in (history or [])[-6:]:
        if h.get("role") == "user":
            messages.append(HumanMessage(content=h["content"]))
        elif h.get("role") == "assistant":
            messages.append(AIMessage(content=h["content"]))
    messages.append(HumanMessage(content=user_content))

    async for chunk in llm_stream.astream(messages):
        if chunk.content:
            yield chunk.content
