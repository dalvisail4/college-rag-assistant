import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/college_rag_db"
    )
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "llama3.2")
    EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    PROMPT_VERSION: str = os.getenv("PROMPT_VERSION", "v1.0-grounded")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "data/uploads")
    FAISS_DIR: str = os.getenv("FAISS_DIR", "data/faiss_index")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "college-rag-super-secret-session-key-2026")


settings = Settings()