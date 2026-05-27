"""
Agent nodes for the job assistant.

The app still uses the original Planner -> Retriever -> Analyst -> Writer flow,
but each node now adapts its prompt to the active job-prep mode.
"""
import json
import re
from typing import AsyncIterator, Dict, List

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from backend import rag
from backend.config import GROQ_API_KEY, MODEL_NAME, VISION_MODEL_NAME
from backend.rag import profile_store


_llm = None
_llm_stream = None
_llm_vision = None


def _require_api_key() -> None:
    if not GROQ_API_KEY:
        raise RuntimeError("缺少 GROQ_API_KEY，请先在 .env 中配置后再使用大模型能力。")


def get_llm() -> ChatGroq:
    global _llm
    _require_api_key()
    if _llm is None:
        _llm = ChatGroq(
            model=MODEL_NAME,
            api_key=GROQ_API_KEY,
            max_tokens=2048,
        )
    return _llm


def get_stream_llm() -> ChatGroq:
    global _llm_stream
    _require_api_key()
    if _llm_stream is None:
        _llm_stream = ChatGroq(
            model=MODEL_NAME,
            api_key=GROQ_API_KEY,
            max_tokens=2048,
            streaming=True,
        )
    return _llm_stream


def get_vision_llm() -> ChatGroq:
    global _llm_vision
    _require_api_key()
    if _llm_vision is None:
        _llm_vision = ChatGroq(
            model=VISION_MODEL_NAME,
            api_key=GROQ_API_KEY,
            max_tokens=1024,
        )
    return _llm_vision


MODE_PROFILES: Dict[str, Dict[str, str]] = {
    "resume": {
        "name": "简历诊断",
        "planner": (
            "你是求职简历诊断的规划器。先判断用户是要做简历分析、岗位匹配、简历改写，"
            "还是基于简历做面试追问。提取 2-4 个检索关键词，并说明需要优先查看哪些简历内容。"
        ),
        "analyst": (
            "你是资深 AI 产品/产品经理求职教练。请从候选人画像、优势方向、岗位匹配、"
            "简历短板、可量化成果、面试追问风险这些角度提炼信息。"
        ),
        "writer": (
            "你是资深简历评审官和求职教练。回答要具体、可执行，优先围绕 AI 产品、产品经理、"
            "B 端产品、数据产品、项目管理等方向。若用户上传了简历，必须基于简历内容分析。"
            "默认输出结构：候选人画像、优势方向、适合岗位、简历问题、修改建议、可直接替换的表达、面试追问。"
        ),
        "empty": "还没有检索到简历内容。请先上传简历，或基于用户描述给出通用建议。",
    },
    "interview": {
        "name": "面试训练",
        "planner": (
            "你是 AI 产品/产品经理面试训练规划器。判断用户要题库整理、模拟面试、回答打磨，"
            "还是复盘评分。提取公司、岗位、题型、能力项等检索关键词。"
        ),
        "analyst": (
            "你是大厂 AI 产品经理面试官。请从题目考察点、优秀回答结构、常见扣分点、"
            "可追问方向这几个角度提炼材料。"
        ),
        "writer": (
            "你是严格但友好的大厂 AI 产品经理模拟面试官。若用户要求模拟面试，一次只问一个问题，"
            "等待用户回答后再追问；若用户要求整理题库，则按公司/题型/能力项分类；若用户给出回答，"
            "请按结构性、业务理解、产品判断、AI 技术理解、表达清晰度评分并给改进版。"
        ),
        "empty": "未检索到面经资料，将基于通用大厂产品经理面试经验回答。",
    },
    "exam": {
        "name": "国央企笔试",
        "planner": (
            "你是国央企科技岗笔试学习规划器。判断用户要学习知识点、刷题解析、错题复盘，"
            "还是模拟考试。提取行测题型、知识点和题目关键词。"
        ),
        "analyst": (
            "你是国央企科技岗笔试教练。请从知识点定义、解题步骤、公式/方法、易错点、"
            "同类题型迁移这些角度提炼材料。"
        ),
        "writer": (
            "你是国央企科技岗笔试教练。回答要先讲知识点，再给解题步骤和坑点。"
            "涉及题目时必须给出推理过程；没有明确题目时，给学习路径、例题和练习建议。"
        ),
        "empty": "未检索到笔试资料，将基于通用行测和科技岗笔试知识回答。",
    },
    "general": {
        "name": "求职知识库",
        "planner": (
            "你是求职资料检索规划器。理解用户问题，提取 2-4 个检索关键词，说明分析思路。"
        ),
        "analyst": (
            "你是信息分析师。请基于检索到的求职资料提炼与问题最相关的信息。"
        ),
        "writer": (
            "你是求职助手。请基于参考资料给出清晰、结构化、可执行的中文回答。"
        ),
        "empty": "未检索到相关资料，将基于通用求职知识回答。",
    },
}


def normalize_mode(mode: str = "general") -> str:
    return mode if mode in MODE_PROFILES else "general"


def mode_profile(mode: str = "general") -> Dict[str, str]:
    return MODE_PROFILES[normalize_mode(mode)]


def _profile_context() -> str:
    profile = profile_store.load_profile()
    if not profile:
        return ""
    parts = [
        f"来源简历：{profile.get('source', '')}",
        f"姓名：{profile.get('name', '')}",
        f"目标岗位：{', '.join(profile.get('target_roles') or [])}",
        f"优势：{', '.join(profile.get('strengths') or [])}",
        f"短板：{', '.join(profile.get('weaknesses') or [])}",
        f"关键词：{', '.join(profile.get('project_keywords') or [])}",
        f"简历摘要：{profile.get('resume_summary', '')}",
    ]
    return "\n".join(p for p in parts if not p.endswith("："))


async def run_planner(query: str, mode: str = "general") -> str:
    profile = mode_profile(mode)
    resp = await get_llm().ainvoke(
        [
            SystemMessage(
                content=(
                    f"{profile['planner']}\n"
                    "请用中文输出，控制在 120 字以内。格式：意图、关键词、分析路线。"
                )
            ),
            HumanMessage(content=f"用户问题：{query}"),
        ]
    )
    return resp.content


async def run_image_analyst(query: str, images: List[str], mode: str = "general") -> str:
    if not images:
        return ""
    profile = mode_profile(mode)
    content = [
        {
            "type": "text",
            "text": (
                f"当前模式：{profile['name']}\n"
                f"用户问题：{query}\n\n"
                "请分析图片中的文字、表格、截图或简历/题目内容，提取与用户问题相关的信息。"
                "用中文回答，控制在 300 字以内。"
            ),
        }
    ]
    for data_url in images:
        content.append({"type": "image_url", "image_url": {"url": data_url}})
    resp = await get_vision_llm().ainvoke([HumanMessage(content=content)])
    return resp.content


RESUME_QUERY_CUES = (
    "简历",
    "我的经历",
    "我的项目",
    "我的优势",
    "我的短板",
    "我适合",
    "自我介绍",
    "候选人",
    "个人经历",
    "项目追问",
    "resume",
    "cv",
)


def retrieval_scope(query: str, mode: str = "general") -> Dict[str, List[str]]:
    """Keep personal resume chunks out of unrelated answers."""
    mode = normalize_mode(mode)
    q = query.lower()
    asks_resume = any(cue.lower() in q for cue in RESUME_QUERY_CUES)

    if mode == "resume" or asks_resume:
        return {"include_types": ["resume", "jd"]}
    if mode == "interview":
        return {"include_types": ["interview", "resume", "jd", "general"], "exclude_types": ["exam"]}
    if mode == "exam":
        return {"include_types": ["exam", "general"], "exclude_types": ["resume", "interview", "jd"]}
    return {"exclude_types": ["resume"]}


async def run_retriever(query: str, mode: str = "general") -> List[Dict]:
    return rag.retriever.search(query, **retrieval_scope(query, mode))


async def run_profile_builder(text: str, filename: str) -> Dict:
    fallback = profile_store.fallback_profile(filename, text)
    if not GROQ_API_KEY:
        return fallback
    try:
        resp = await get_llm().ainvoke(
            [
                SystemMessage(
                    content=(
                        "你是资深求职画像分析师。请从简历中抽取结构化候选人画像，"
                        "只输出 JSON，不要输出 Markdown。字段必须包含："
                        "name, target_roles, strengths, weaknesses, project_keywords, resume_summary。"
                    )
                ),
                HumanMessage(content=f"简历文件：{filename}\n\n简历内容：\n{text[:9000]}"),
            ]
        )
        raw = str(resp.content).strip()
        match = re.search(r"\{[\s\S]*\}", raw)
        if not match:
            return fallback
        raw = match.group(0)
        data = json.loads(raw)
        if not isinstance(data, dict):
            return fallback
        return {
            "source": filename,
            "name": str(data.get("name", "")),
            "target_roles": data.get("target_roles") if isinstance(data.get("target_roles"), list) else [],
            "strengths": data.get("strengths") if isinstance(data.get("strengths"), list) else [],
            "weaknesses": data.get("weaknesses") if isinstance(data.get("weaknesses"), list) else [],
            "project_keywords": data.get("project_keywords") if isinstance(data.get("project_keywords"), list) else [],
            "resume_summary": str(data.get("resume_summary", ""))[:1200],
            "generated_by": "llm",
        }
    except Exception:
        return fallback


async def run_analyst(
    query: str,
    documents: List[Dict],
    plan: str,
    image_analysis: str = "",
    mode: str = "general",
) -> str:
    profile = mode_profile(mode)
    personal_profile = _profile_context()
    if not documents and not image_analysis and not personal_profile:
        return profile["empty"]

    context_parts = []
    if personal_profile and normalize_mode(mode) in ("resume", "interview", "general"):
        context_parts.append(f"主简历画像：\n{personal_profile}")
    if documents:
        doc_text = "\n\n---\n\n".join(
            f"[片段{i + 1} | 来源：{d.get('source', '未知')}]\n{d['content']}"
            for i, d in enumerate(documents)
        )
        context_parts.append(f"检索到的资料：\n{doc_text}")
    if image_analysis:
        context_parts.append(f"图片分析结果：\n{image_analysis}")

    resp = await get_llm().ainvoke(
        [
            SystemMessage(
                content=(
                    f"{profile['analyst']}\n"
                    "只提炼关键事实和判断，不写最终建议。用要点列出，控制在 300 字以内。"
                )
            ),
            HumanMessage(
                content=(
                    f"用户问题：{query}\n\n"
                    f"规划：{plan}\n\n"
                    + "\n\n".join(context_parts)
                )
            ),
        ]
    )
    return resp.content


async def run_editor(query: str, original_text: str, filename: str, mode: str = "general") -> str:
    profile = mode_profile(mode)
    resp = await get_llm().ainvoke(
        [
            SystemMessage(
                content=(
                    f"你正在处理“{profile['name']}”场景。"
                    "你是专业文档编辑助手。请严格按用户指令修改原文，保持原文结构，"
                    "直接输出修改后的完整文档，不要添加解释。"
                )
            ),
            HumanMessage(
                content=(
                    f"修改指令：{query}\n\n"
                    f"原始文档（{filename}）：\n---\n{original_text[:8000]}\n---\n\n"
                    "请输出修改后的完整文档："
                )
            ),
        ]
    )
    return resp.content


async def stream_writer(
    query: str,
    documents: List[Dict],
    analysis: str,
    plan: str,
    history: List[Dict] = None,
    mode: str = "general",
) -> AsyncIterator[str]:
    profile = mode_profile(mode)
    personal_profile = _profile_context()
    doc_context = ""
    if documents:
        doc_context = "\n\n".join(
            f"[参考片段{i + 1} | 来源：{d.get('source', '未知')}]\n{d['content']}"
            for i, d in enumerate(documents)
        )

    system = (
        f"当前工作模式：{profile['name']}。\n"
        f"{profile['writer']}\n\n"
        "通用要求：\n"
        "- 用中文回答。\n"
        "- 使用 Markdown，标题清楚，要点具体。\n"
        "- 有资料支撑时优先引用资料内容；没有资料时说明是基于通用经验。\n"
        "- 给出下一步可执行建议。"
    )

    user_content = f"问题：{query}\n\n规划摘要：{plan}\n\n分析摘要：{analysis}"
    if personal_profile and normalize_mode(mode) in ("resume", "interview", "general"):
        user_content += f"\n\n主简历画像：\n{personal_profile}"
    if doc_context:
        user_content += f"\n\n参考资料：\n{doc_context}"

    messages = [SystemMessage(content=system)]
    for h in (history or [])[-6:]:
        if h.get("role") == "user":
            messages.append(HumanMessage(content=h["content"]))
        elif h.get("role") == "assistant":
            messages.append(AIMessage(content=h["content"]))
    messages.append(HumanMessage(content=user_content))

    async for chunk in get_stream_llm().astream(messages):
        if chunk.content:
            yield chunk.content
