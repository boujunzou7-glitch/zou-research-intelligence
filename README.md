# OfferPilot · Agentic RAG Resume Assistant

**Language / 语言:** English | [中文](README.zh.md)

> An Agentic RAG full-stack application for resume optimization and job preparation — upload resumes, JDs, interview notes, exam materials, and screenshots, then get cited, streaming, editable AI outputs through a multimodal Agent pipeline.

![Tech Stack](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1.1-FF6B35?style=flat-square)
![FAISS](https://img.shields.io/badge/FAISS-CPU-blue?style=flat-square)
![Multimodal](https://img.shields.io/badge/Multimodal-Llama%204%20Scout-purple?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## Preview

| Home | Chat + Thinking Panel |
|------|-----------------------|
| ![Home](docs/preview-home.png) | ![Chat](docs/preview-chat.png) |

---

## Project Overview

OfferPilot is a job-prep AI workspace designed for AI product manager, product manager, data product, B2B product, project management, and state-owned enterprise technology candidates.

It solves a common job-prep problem: resumes, JDs, interview notes, exam PDFs, and screenshots are scattered across different formats, while generic AI answers are hard to trust or reuse. OfferPilot turns these materials into a local-first knowledge base and supports resume diagnosis, JD matching, interview practice, exam study, document editing, and structured content generation.

## Features

- **6-Node Agent Pipeline** — Planner → Retriever → Image Analyst → Analyst → Writer / Editor
- **Intent Routing** — Automatically handles Q&A, multimodal understanding, document editing, and document generation
- **RAG Retrieval** — Documents are chunked, embedded with local `all-MiniLM-L6-v2`, and stored in FAISS
- **Document Typing** — Upload documents as resume, JD, interview material, exam material, or general knowledge
- **Primary Resume Profile** — Set a primary resume and cache a candidate profile for personalized answers
- **Multimodal Input** — Attach or paste screenshots; vision model extracts resume, table, and question information
- **Streaming SSE** — Token-by-token streaming response via Server-Sent Events
- **Thinking Process Panel** — Collapsible panel showing planning, retrieval, analysis, and generation steps
- **Source Citations** — Each answer shows which uploaded documents were referenced
- **Editable Outputs** — Generate or rewrite content and export as Markdown, TXT, or DOCX
- **Voice Input** — Browser-native Web Speech API for hands-free queries

## Architecture

```
User Query / File / Image
    │
    ▼
┌─────────┐    ┌───────────┐    ┌───────────────┐    ┌──────────┐    ┌────────────────┐
│ Planner │ →  │ Retriever │ →  │ Image Analyst │ →  │ Analyst  │ →  │ Writer / Editor│ → SSE
│ Intent  │    │  FAISS    │    │  Vision LLM   │    │ Extract  │    │ Generate/Edit  │
└─────────┘    └───────────┘    └───────────────┘    └──────────┘    └────────────────┘
  Plan          Recall docs       Parse images         Key facts       Final output
```

**Backend:** FastAPI + LangGraph-style Agent flow + LangChain + FAISS  
**LLM:** Groq API (`llama-3.3-70b-versatile`)  
**Vision:** Groq Llama 4 Scout  
**Embeddings:** HuggingFace `all-MiniLM-L6-v2`, local execution  
**Frontend:** Vanilla HTML/CSS/JS with SSE streaming  
**Storage:** Local JSON docstore + FAISS index + primary resume profile cache

## Project Structure

```
rag-agent/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Env vars and model config
│   ├── agent/
│   │   ├── nodes.py         # Agent nodes and mode prompts
│   │   └── graph.py         # LangGraph StateGraph definition
│   ├── rag/
│   │   ├── retriever.py     # FAISS retrieval + routing
│   │   ├── docstore.py      # Full-text document metadata store
│   │   ├── profile_store.py # Primary resume profile cache
│   │   └── session_store.py # Interview session cache
│   └── api/
│       ├── chat.py          # SSE chat, generation, editing
│       ├── upload.py        # Upload, doc type, primary resume
│       └── export.py        # MD / TXT / DOCX export
├── frontend/
│   └── index.html           # Single-page UI
├── docs/
│   ├── preview-home.png
│   ├── preview-chat.png
│   ├── JOB_ASSISTANT_PRD.md
│   └── JOB_ASSISTANT_BLUEPRINT.md
├── requirements.txt
└── .env                     # API keys, not committed
```

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/boujunzou7-glitch/zou-research-intelligence.git
cd zou-research-intelligence

pip install -r requirements.txt
```

### 2. Configure API Key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
MODEL_NAME=llama-3.3-70b-versatile
```

Get a Groq API key at [console.groq.com](https://console.groq.com).

### 3. Run

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** in Chrome or Edge.

> **Note:** Python 3.11 or 3.12 is recommended. Python 3.14 may show LangChain / Pydantic compatibility warnings.

## Usage

1. **Upload materials** — choose document type and upload `.txt` `.pdf` `.md` `.docx`
2. **Set primary resume** — keep personal profile available for future answers
3. **Switch mode** — resume diagnosis, interview training, exam prep, or knowledge base
4. **Ask or paste images** — type questions, use voice input, or paste screenshots
5. **Review the process** — expand the thinking panel and check citations
6. **Export results** — download generated or edited content as MD / TXT / DOCX

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Stream Agent response, document editing, or document generation |
| `POST` | `/api/upload` | Upload document with metadata |
| `GET` | `/api/docs/status` | List document status and primary resume profile |
| `POST` | `/api/docs/{filename}/primary` | Set primary resume |
| `DELETE` | `/api/docs/{filename}` | Delete document and rebuild index |
| `POST` | `/api/export` | Export Markdown / TXT / DOCX |
| `GET` | `/health` | Health check |

### Chat Request Body

```json
{
  "query": "Help me diagnose this resume for AI product manager roles.",
  "mode": "resume",
  "history": [
    {"role": "user", "content": "previous question"},
    {"role": "assistant", "content": "previous answer"}
  ],
  "images": []
}
```

### SSE Event Types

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

## Requirements

- Python 3.10+
- Chrome or Edge for voice input
- Groq API key

## License

MIT
