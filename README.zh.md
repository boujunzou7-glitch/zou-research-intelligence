# OfferPilot - Agentic RAG 求职助手

OfferPilot 是一个面向求职准备场景的 Agentic RAG 全栈应用。它可以把简历、岗位 JD、面经、笔试资料、截图和个人笔记沉淀成本地优先的 AI 求职工作台，用于简历诊断、岗位匹配、模拟面试、国央企笔试学习和资料问答。

## 核心能力

- 支持上传 `.txt`、`.md`、`.pdf`、`.docx` 文档。
- 上传时可标记资料类型：简历、JD、面经、笔试资料、通用资料。
- 支持设置主简历，并缓存候选人画像。
- 支持流式问答、引用来源展示和回答导出。
- 支持四种工作模式：简历诊断、面试训练、国央企笔试、求职知识库。
- 支持粘贴或上传图片，通过视觉模型理解截图、表格、题目和简历图片。
- 支持文档生成和文档编辑，结果可导出为 Markdown、TXT、DOCX。
- 支持展示 Agent 执行过程，包括 Planner、Retriever、Analyst、Writer、Image Analyst 和 Editor。

## 产品定位

产品面向正在准备 AI 产品经理、产品经理、数据产品、B 端产品、项目管理、国央企科技岗等岗位的求职者，重点解决三个问题：

1. 求职资料分散在简历、PDF、笔记、截图和面经页面中，难以复用。
2. 通用 AI 回答缺少个人背景和引用来源，可信度不足。
3. 简历修改、面试准备和笔试复习需要结构化、可导出的结果，而不是一次性的聊天回答。

## 系统架构

```text
用户输入
  -> Planner
  -> Retriever
  -> Image Analyst 可选
  -> Analyst
  -> Writer 或 Editor
  -> 流式回答 + 引用来源 + 导出
```

## 技术栈

- 后端：FastAPI、Server-Sent Events
- Agent 流程：Planner / Retriever / Analyst / Writer 多节点流水线
- 大模型：Groq Chat 模型
- 视觉模型：Groq Llama 4 Scout
- 检索：FAISS + 本地 `all-MiniLM-L6-v2` Embedding
- 文档解析：PyPDF、python-docx
- 前端：原生 HTML / CSS / JavaScript 单页应用
- 存储：本地 JSON 文档库、FAISS 索引、画像缓存、面试 session 缓存

## 目录结构

```text
backend/
  api/
    chat.py       # 流式聊天、文档编辑、文档生成、面试 session
    upload.py     # 文档上传、类型标记、主简历、索引重建
    export.py     # Markdown / TXT / DOCX 导出
  agent/
    nodes.py      # 模式 Prompt 与 Agent 节点实现
    graph.py      # 非流式 LangGraph 工作流定义
  rag/
    retriever.py      # FAISS 检索与按模式路由
    docstore.py       # 全文文档与元数据存储
    profile_store.py  # 主简历画像缓存
    session_store.py  # 面试训练 session 缓存
frontend/
  index.html
docs/
  JOB_ASSISTANT_PRD.md
  JOB_ASSISTANT_BLUEPRINT.md
```

## 本地运行

```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

使用大模型能力前，需要在根目录创建 `.env`：

```env
GROQ_API_KEY=your_groq_api_key
MODEL_NAME=llama-3.3-70b-versatile
```

## 注意事项

- 上传文档和向量索引保存在本地 `data/` 目录，默认不会提交到 Git。
- 项目本地优先，但调用大模型时仍会把必要的 prompt 和检索片段发送到模型服务商。
- 推荐使用 Python 3.11 或 3.12。Python 3.14 可能出现 LangChain / Pydantic 兼容警告。
