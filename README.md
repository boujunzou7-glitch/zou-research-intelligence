# Zou · Research Intelligence

**Language / 语言:** English | [中文](README.zh.md)

> An Agentic RAG full-stack application — upload documents and get AI-powered, cited, streaming answers via a 4-node LangGraph pipeline.

![Tech Stack](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1.1-FF6B35?style=flat-square)
![FAISS](https://img.shields.io/badge/FAISS-CPU-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## Preview

| Home | Chat + Thinking Panel |
|------|-----------------------|
| ![Home](docs/preview-home.png) | ![Chat](docs/preview-chat.png) |

---

## Features

- **4-Node Agent Pipeline** — Planner → Retriever → Analyst → Writer, orchestrated with LangGraph
- **RAG Pipeline** — Documents chunked, embedded with `all-MiniLM-L6-v2` (local, free), stored in FAISS vector store
- **Streaming SSE** — Token-by-token streaming response via Server-Sent Events
- **Thinking Process Panel** — Collapsible panel showing the Planner's strategy and Analyst's extracted insights
- **Source Citations** — Each answer shows which uploaded documents were referenced
- **Multi-turn Memory** — Maintains conversation history for follow-up questions
- **Voice Input** — Browser-native Web Speech API for hands-free queries
- **File Upload** — Supports `.txt`, `.pdf`, `.md`, `.docx`
- **Light / Dark Mode** — Toggle with persistent localStorage preference

## Architecture

```
User Query
    │
    ▼
┌─────────┐    ┌───────────┐    ┌──────────┐    ┌────────┐
│ Planner │ →  │ Retriever │ →  │ Analyst  │ →  │ Writer │ → Streaming SSE
│         │    │  (FAISS)  │    │          │    │  (LLM) │
└─────────┘    └───────────┘    └──────────┘    └────────┘
  Extract        Similarity       Summarize       Generate
  keywords       search top-K     key points      answer
```

**Backend:** FastAPI + LangGraph + LangChain + FAISS
**LLM:** Groq API (`llama-3.3-70b-versatile`) — free tier
**Embeddings:** HuggingFace `all-MiniLM-L6-v2` — runs locally, no API key needed
**Frontend:** Vanilla HTML/CSS/JS with SSE streaming

## Project Structure

```
rag-agent/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Env vars, model config
│   ├── agent/
│   │   ├── nodes.py         # 4 agent nodes (planner/retriever/analyst/writer)
│   │   └── graph.py         # LangGraph StateGraph definition
│   ├── rag/
│   │   └── retriever.py     # FAISS vector store + HuggingFace embeddings
│   └── api/
│       ├── chat.py          # SSE streaming endpoint
│       └── upload.py        # Document upload + parsing
├── frontend/
│   └── index.html           # Single-page UI
├── requirements.txt
└── .env                     # API keys (not committed)
```

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/<your-username>/zou-research-intelligence.git
cd zou-research-intelligence

pip install -r requirements.txt
pip install langchain-groq langchain-text-splitters python-docx
```

### 2. Configure API Key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
MODEL_NAME=llama-3.3-70b-versatile
```

Get a free Groq API key at [console.groq.com](https://console.groq.com)

### 3. Run

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in Chrome or Edge.

> **Note:** First run will download the embedding model (~80MB) automatically.

## Usage

1. **Upload documents** — drag & drop or click the upload zone (`.txt` `.pdf` `.md` `.docx`)
2. **Ask questions** — type or use the microphone button for voice input
3. **Watch the pipeline** — see each agent node activate in real time
4. **Read the thinking** — expand the collapsible "思考过程" panel to see the Planner's strategy and Analyst's insights
5. **Check citations** — source file tags appear below each answer

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Stream agent response (SSE) |
| `POST` | `/api/upload` | Upload document to vector store |
| `GET` | `/api/docs/status` | Check if documents are loaded |
| `GET` | `/health` | Health check |

### Chat Request Body

```json
{
  "query": "What is the main idea of the document?",
  "history": [
    {"role": "user", "content": "previous question"},
    {"role": "assistant", "content": "previous answer"}
  ]
}
```

### SSE Event Types

```
data: {"type": "step",      "node": "planner",  "label": "..."}
data: {"type": "step_done", "node": "planner",  "content": "..."}
data: {"type": "step_done", "node": "retriever","count": 3}
data: {"type": "step_done", "node": "analyst",  "content": "..."}
data: {"type": "token",     "content": "..."}
data: {"type": "done",      "sources": ["doc.pdf"]}
data: {"type": "error",     "message": "..."}
```

## Requirements

- Python 3.10+
- Chrome or Edge (for voice input)
- Groq API key (free)

## License

MIT
