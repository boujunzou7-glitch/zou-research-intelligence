# Zou · Research Intelligence

**Language / 语言:** [English](README.md) | 中文

> 一个 Agentic RAG 全栈应用 —— 上传文档后，通过 4 节点 LangGraph 流水线获得带引用来源的 AI 流式回答。

![Tech Stack](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1.1-FF6B35?style=flat-square)
![FAISS](https://img.shields.io/badge/FAISS-CPU-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## 页面预览

| 首页 | 对话 + 思考过程面板 |
|------|---------------------|
| ![首页](docs/preview-home.png) | ![对话](docs/preview-chat.png) |

---

## 功能亮点

- **4 节点 Agent 流水线** — Planner → Retriever → Analyst → Writer，由 LangGraph 编排
- **RAG 检索增强** — 文档自动切分，使用本地 `all-MiniLM-L6-v2` 模型生成向量，存入 FAISS
- **流式输出** — 通过 Server-Sent Events 实现逐 Token 流式响应
- **思考过程展示** — 可折叠面板，展示 Planner 的检索策略和 Analyst 的信息提炼结果
- **引用来源** — 每条回答底部显示引用的文档文件名
- **多轮对话记忆** — 保留对话历史，支持追问上下文
- **语音输入** — 浏览器原生 Web Speech API，免安装
- **文件上传** — 支持 `.txt`、`.pdf`、`.md`、`.docx`
- **日夜模式切换** — 偏好自动保存到 localStorage

## 系统架构

```
用户提问
    │
    ▼
┌─────────┐    ┌───────────┐    ┌──────────┐    ┌────────┐
│ Planner │ →  │ Retriever │ →  │ Analyst  │ →  │ Writer │ → 流式 SSE
│  规划器  │    │  检索器   │    │  分析师  │    │  写作  │
└─────────┘    └───────────┘    └──────────┘    └────────┘
  提取关键词      向量相似检索      提炼关键信息     生成最终回答
```

**后端：** FastAPI + LangGraph + LangChain + FAISS
**大模型：** Groq API（`llama-3.3-70b-versatile`，免费）
**向量模型：** HuggingFace `all-MiniLM-L6-v2`，本地运行，无需 API Key
**前端：** 原生 HTML/CSS/JS，SSE 流式渲染

## 项目结构

```
rag-agent/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 环境变量与模型配置
│   ├── agent/
│   │   ├── nodes.py         # 4 个 Agent 节点实现
│   │   └── graph.py         # LangGraph StateGraph 定义
│   ├── rag/
│   │   └── retriever.py     # FAISS 向量库 + 嵌入模型
│   └── api/
│       ├── chat.py          # SSE 流式对话接口
│       └── upload.py        # 文档上传与解析
├── frontend/
│   └── index.html           # 单页前端
├── requirements.txt
└── .env                     # API Key（不提交）
```

## 快速开始

### 1. 克隆并安装依赖

```bash
git clone https://github.com/<your-username>/zou-research-intelligence.git
cd zou-research-intelligence

pip install -r requirements.txt
pip install langchain-groq langchain-text-splitters python-docx
```

### 2. 配置 API Key

在项目根目录创建 `.env` 文件：

```env
GROQ_API_KEY=你的_groq_api_key
MODEL_NAME=llama-3.3-70b-versatile
```

免费 Groq API Key 申请地址：[console.groq.com](https://console.groq.com)

### 3. 启动服务

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

用 Chrome 或 Edge 打开 **http://localhost:8000**

> **注意：** 首次运行会自动下载约 80MB 的本地向量模型。

## 使用方法

1. **上传文档** — 拖拽或点击上传区域，支持 `.txt` `.pdf` `.md` `.docx`
2. **提问** — 输入问题，或点击麦克风按钮语音输入
3. **观察流水线** — 实时查看各 Agent 节点的激活状态
4. **查看思考过程** — 展开"思考过程"面板，查看 Planner 策略和 Analyst 提炼结果
5. **确认引用来源** — 回答底部显示参考文档标签

## API 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/chat` | 流式对话（SSE） |
| `POST` | `/api/upload` | 上传文档到向量库 |
| `GET` | `/api/docs/status` | 查询是否有已上传文档 |
| `GET` | `/health` | 健康检查 |

### 对话请求体

```json
{
  "query": "这份文档的主要内容是什么？",
  "history": [
    {"role": "user", "content": "上一个问题"},
    {"role": "assistant", "content": "上一条回答"}
  ]
}
```

### SSE 事件格式

```
data: {"type": "step",      "node": "planner",  "label": "..."}
data: {"type": "step_done", "node": "planner",  "content": "..."}
data: {"type": "step_done", "node": "retriever","count": 3}
data: {"type": "step_done", "node": "analyst",  "content": "..."}
data: {"type": "token",     "content": "..."}
data: {"type": "done",      "sources": ["doc.pdf"]}
data: {"type": "error",     "message": "..."}
```

## 环境要求

- Python 3.10+
- Chrome 或 Edge（语音输入）
- Groq API Key（免费）

## License

MIT
