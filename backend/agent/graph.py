"""
LangGraph 工作流定义
状态流转：planner → retriever → [image_analyst?] → analyst → writer → END
"""
from typing import TypedDict, List, Annotated, Optional
import operator
from langgraph.graph import StateGraph, START, END
from backend.agent import nodes


class AgentState(TypedDict):
    query:          str
    plan:           str
    images:         Optional[List[str]]   # base64 data URL 列表
    image_analysis: Optional[str]
    documents:      List[str]
    analysis:       str
    answer:         str
    messages:       Annotated[List[str], operator.add]   # 记录每步日志


# ── 节点包装（同步wrapper，供非流式调用使用）─────────────────────
def planner_node(state: AgentState) -> dict:
    import asyncio
    plan = asyncio.get_event_loop().run_until_complete(
        nodes.run_planner(state["query"])
    )
    return {"plan": plan, "messages": [f"[planner] {plan[:80]}..."]}


def retriever_node(state: AgentState) -> dict:
    import asyncio
    docs = asyncio.get_event_loop().run_until_complete(
        nodes.run_retriever(state["query"])
    )
    return {"documents": docs, "messages": [f"[retriever] 找到 {len(docs)} 个段落"]}


def image_analyst_node(state: AgentState) -> dict:
    import asyncio
    images = state.get("images") or []
    if not images:
        return {"image_analysis": "", "messages": []}
    analysis = asyncio.get_event_loop().run_until_complete(
        nodes.run_image_analyst(state["query"], images)
    )
    return {
        "image_analysis": analysis,
        "messages": [f"[image_analyst] 分析了 {len(images)} 张图片"],
    }


def analyst_node(state: AgentState) -> dict:
    import asyncio
    analysis = asyncio.get_event_loop().run_until_complete(
        nodes.run_analyst(
            state["query"],
            state["documents"],
            state["plan"],
            state.get("image_analysis") or "",
        )
    )
    return {"analysis": analysis, "messages": [f"[analyst] {analysis[:80]}..."]}


def writer_node(state: AgentState) -> dict:
    """非流式版writer，用于 graph.invoke()"""
    import asyncio

    async def collect():
        result = ""
        async for token in nodes.stream_writer(
            state["query"], state["documents"], state["analysis"], state["plan"]
        ):
            result += token
        return result

    answer = asyncio.get_event_loop().run_until_complete(collect())
    return {"answer": answer, "messages": ["[writer] 完成"]}


def _route_after_retriever(state: AgentState) -> str:
    return "image_analyst" if state.get("images") else "analyst"


# ── 构建图 ──────────────────────────────────────────────────────
workflow = StateGraph(AgentState)
workflow.add_node("planner",        planner_node)
workflow.add_node("retriever",      retriever_node)
workflow.add_node("image_analyst",  image_analyst_node)
workflow.add_node("analyst",        analyst_node)
workflow.add_node("writer",         writer_node)

workflow.add_edge(START,          "planner")
workflow.add_edge("planner",      "retriever")
workflow.add_conditional_edges(
    "retriever",
    _route_after_retriever,
    {"image_analyst": "image_analyst", "analyst": "analyst"},
)
workflow.add_edge("image_analyst", "analyst")
workflow.add_edge("analyst",       "writer")
workflow.add_edge("writer",        END)

graph = workflow.compile()
