import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL_NAME   = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")
EMBED_MODEL        = "all-MiniLM-L6-v2"   # free local model (~80MB, auto-downloaded)
VISION_MODEL_NAME  = "meta-llama/llama-4-scout-17b-16e-instruct"  # Groq 多模态模型
FAISS_INDEX_PATH  = "data/faiss_index"
CHUNK_SIZE        = 500
CHUNK_OVERLAP     = 50
TOP_K             = 4
