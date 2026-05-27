# OfferPilot - Agentic RAG Job Assistant

OfferPilot is a full-stack Agentic RAG application for job preparation. It turns resumes, job descriptions, interview notes, exam materials, screenshots, and personal documents into a local-first AI workspace for resume diagnosis, interview practice, exam study, and knowledge-base Q&A.

## What It Does

- Upload `.txt`, `.md`, `.pdf`, and `.docx` documents.
- Mark documents as resume, JD, interview material, exam material, or general knowledge.
- Set a primary resume and cache a structured candidate profile.
- Ask questions with streaming answers and source attribution.
- Use four job-prep modes: resume diagnosis, interview training, state-owned enterprise exam prep, and general job knowledge base.
- Attach or paste images for multimodal analysis with a vision model.
- Generate or edit documents and export results as Markdown, TXT, or DOCX.
- Inspect the Agent execution process through planner, retriever, analyst, writer, image analyst, and editor steps.

## Product Positioning

The product is designed for candidates preparing for AI product manager, product manager, data product, B2B product, project management, and state-owned enterprise technology roles. It focuses on three user problems:

1. Job-prep materials are scattered across resumes, PDFs, notes, screenshots, and interview posts.
2. Generic AI answers are difficult to trust without sources or personal context.
3. Resume editing and interview preparation need reusable, structured outputs rather than one-off chat replies.

## Architecture

```text
User input
  -> Planner
  -> Retriever
  -> Image Analyst optional
  -> Analyst
  -> Writer or Editor
  -> Streaming response + sources + export
```

## Tech Stack

- Backend: FastAPI, Server-Sent Events
- Agent orchestration: LangGraph-style Planner / Retriever / Analyst / Writer pipeline
- LLM: Groq Chat models
- Vision: Llama 4 Scout through Groq
- Retrieval: FAISS + local `all-MiniLM-L6-v2` embeddings
- Parsing: PyPDF, python-docx
- Frontend: single-page native HTML / CSS / JavaScript
- Storage: local JSON docstore, FAISS index, profile cache, interview session cache

## Project Structure

```text
backend/
  api/
    chat.py       # streaming chat, editing, generation, interview session
    upload.py     # document upload, doc metadata, primary resume, index rebuild
    export.py     # Markdown / TXT / DOCX export
  agent/
    nodes.py      # mode prompts and agent node implementations
    graph.py      # non-streaming LangGraph workflow definition
  rag/
    retriever.py      # FAISS index and retrieval routing
    docstore.py       # full-text document metadata store
    profile_store.py  # primary resume profile cache
    session_store.py  # interview practice session cache
frontend/
  index.html
docs/
  JOB_ASSISTANT_PRD.md
  JOB_ASSISTANT_BLUEPRINT.md
```

## Run Locally

```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

Create a `.env` file before using LLM features:

```env
GROQ_API_KEY=your_groq_api_key
MODEL_NAME=llama-3.3-70b-versatile
```

## Notes

- Uploaded documents and vector indexes are stored locally under `data/` and are ignored by Git.
- The app is local-first, but LLM calls still send selected prompts and retrieved context to the configured model provider.
- Python 3.11 or 3.12 is recommended. Python 3.14 may show LangChain / Pydantic compatibility warnings.
