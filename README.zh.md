# OfferPilot · Agentic RAG 简历优化辅助系统

**Language / 语言:** [English](README.md) | 中文

> 一个面向简历优化与求职准备场景的 Agentic RAG 全栈应用 —— 上传简历、JD、面经、笔试资料和截图后，通过多模态 Agent 流水线获得带引用来源、可编辑、可导出的 AI 流式回答。

![Tech Stack](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1.1-FF6B35?style=flat-square)
![FAISS](https://img.shields.io/badge/FAISS-CPU-blue?style=flat-square)
![Multimodal](https://img.shields.io/badge/Multimodal-Llama%204%20Scout-purple?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## 页面预览

| 首页 | 对话 + 思考过程面板 |
|------|---------------------|
| ![首页](docs/preview-home.png) | ![对话](docs/preview-chat.png) |

---

## 项目概述

OfferPilot 是一个面向 AI 产品经理、产品经理、数据产品、B 端产品、项目管理和国央企科技岗求职者的 AI 求职工作台。

项目聚焦求职准备中的真实痛点：简历、JD、面经、笔试 PDF 和截图资料分散在不同格式中，通用 AI 回答缺少个人背景和引用来源，简历修改与面试准备难以沉淀为可复用成果。系统通过 Agentic RAG 将这些资料转化为本地优先的个人求职知识库，支持简历诊断、JD 匹配、模拟面试、笔试学习、文档编辑和结构化内容生成。

## 功能亮点

- **6 节点 Agent 流水线** — Planner → Retriever → Image Analyst → Analyst → Writer / Editor
- **意图识别与条件路由** — 自动区分问答、图片理解、文档修改、文档生成等任务
- **RAG 检索增强** — 文档自动切分，使用本地 `all-MiniLM-L6-v2` 生成向量并存入 FAISS
- **文档类型标记** — 上传时可选择简历、JD、面经、笔试资料或通用资料
- **主简历与画像缓存** — 支持设置主简历，沉淀候选人画像，用于后续个性化回答
- **多模态输入** — 支持粘贴或上传截图，通过视觉模型解析简历图片、表格和题目截图
- **流式输出** — 通过 Server-Sent Events 实现逐 Token 流式响应
- **思考过程展示** — 可折叠面板展示规划、检索、分析和生成过程
- **引用来源** — 每条回答底部显示引用文档，提升可信度
- **文档读写双向能力** — 支持内容生成、简历改写，并导出为 MD / TXT / DOCX
- **语音输入** — 浏览器原生 Web Speech API，免安装

## 系统架构

```
用户问题 / 文档 / 图片
    │
    ▼
┌─────────┐    ┌───────────┐    ┌───────────────┐    ┌──────────┐    ┌────────────────┐
│ Planner │ →  │ Retriever │ →  │ Image Analyst │ →  │ Analyst  │ →  │ Writer / Editor│ → SSE
│ 意图规划 │    │  FAISS检索 │    │  视觉理解      │    │ 信息提炼  │    │ 生成 / 编辑     │
└─────────┘    └───────────┘    └───────────────┘    └──────────┘    └────────────────┘
  规划任务       召回资料          解析图片内容         提炼事实        输出结果
```

**后端：** FastAPI + LangGraph 风格 Agent 流程 + LangChain + FAISS  
**大模型：** Groq API（`llama-3.3-70b-versatile`）  
**视觉模型：** Groq Llama 4 Scout  
**向量模型：** HuggingFace `all-MiniLM-L6-v2`，本地运行  
**前端：** 原生 HTML/CSS/JS，SSE 流式渲染  
**存储：** 本地 JSON 文档库 + FAISS 索引 + 主简历画像缓存

## 项目结构

```
rag-agent/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 环境变量与模型配置
│   ├── agent/
│   │   ├── nodes.py         # Agent 节点与模式 Prompt
│   │   └── graph.py         # LangGraph StateGraph 定义
│   ├── rag/
│   │   ├── retriever.py     # FAISS 检索与按模式路由
│   │   ├── docstore.py      # 全文文档与元数据存储
│   │   ├── profile_store.py # 主简历画像缓存
│   │   └── session_store.py # 面试训练 session 缓存
│   └── api/
│       ├── chat.py          # SSE 对话、生成、编辑
│       ├── upload.py        # 上传、类型标记、主简历
│       └── export.py        # MD / TXT / DOCX 导出
├── frontend/
│   └── index.html           # 单页前端
├── docs/
│   ├── preview-home.png
│   ├── preview-chat.png
│   ├── JOB_ASSISTANT_PRD.md
│   └── JOB_ASSISTANT_BLUEPRINT.md
├── requirements.txt
└── .env                     # API Key，不提交
```

## 快速开始

### 1. 克隆并安装依赖

```bash
git clone https://github.com/boujunzou7-glitch/zou-research-intelligence.git
cd zou-research-intelligence

pip install -r requirements.txt
```

### 2. 配置 API Key

在项目根目录创建 `.env` 文件：

```env
GROQ_API_KEY=你的_groq_api_key
MODEL_NAME=llama-3.3-70b-versatile
```

Groq API Key 申请地址：[console.groq.com](https://console.groq.com)

### 3. 启动服务

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

用 Chrome 或 Edge 打开 **http://127.0.0.1:8000**

> **注意：** 推荐使用 Python 3.11 或 3.12。Python 3.14 可能出现 LangChain / Pydantic 兼容警告。

## 使用方法

1. **上传资料** — 选择文档类型，上传 `.txt` `.pdf` `.md` `.docx`
2. **设置主简历** — 将个人简历设为主简历，沉淀候选人画像
3. **切换模式** — 简历诊断、面试训练、国央企笔试、求职知识库
4. **提问或粘贴图片** — 支持文字输入、语音输入和截图粘贴
5. **查看过程** — 展开“思考过程”面板，查看 Agent 规划与分析
6. **导出结果** — 将回答、改写内容或生成文档导出为 MD / TXT / DOCX

## API 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/chat` | 流式对话、文档编辑或文档生成 |
| `POST` | `/api/upload` | 上传文档并写入元数据 |
| `GET` | `/api/docs/status` | 查询文档状态与主简历画像 |
| `POST` | `/api/docs/{filename}/primary` | 设置主简历 |
| `DELETE` | `/api/docs/{filename}` | 删除文档并重建索引 |
| `POST` | `/api/export` | 导出 MD / TXT / DOCX |
| `GET` | `/health` | 健康检查 |

### 对话请求体

```json
{
  "query": "帮我诊断这份简历适合投哪些 AI 产品岗位",
  "mode": "resume",
  "history": [
    {"role": "user", "content": "上一个问题"},
    {"role": "assistant", "content": "上一条回答"}
  ],
  "images": []
}
```

### SSE 事件格式

```
data: {"type": "step",      "node": "planner",       "label": "..."}
data: {"type": "step_done", "node": "planner",       "content": "..."}
data: {"type": "step_done", "node": "retriever",     "count": 3}
data: {"type": "step_done", "node": "image_analyst", "content": "..."}
data: {"type": "step_done", "node": "analyst",       "content": "..."}
data: {"type": "token",     "content": "..."}
data: {"type": "edited_doc","content": "..."}
data: {"type": "done",      "sources": ["resume.pdf"]}
data: {"type": "error",     "message": "..."}
```

## 环境要求

- Python 3.10+
- Chrome 或 Edge（语音输入）
- Groq API Key

## License

MIT
