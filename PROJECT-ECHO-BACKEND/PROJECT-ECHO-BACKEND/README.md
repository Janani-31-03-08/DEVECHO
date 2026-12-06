# Project ECHO Backend (DEV-ECHO)

FastAPI backend for **DEV-ECHO**, an AI-Powered Engineering Memory and Knowledge Reuse Platform.

## Architecture

- **FastAPI App (`app/main.py`)**: Exposes REST endpoints and pre-warms the `all-MiniLM-L6-v2` embedding model during `lifespan` startup.
- **AI Engine (`../../ai_engine/`)**:
  - `document_ai/`: PDF (`PyMuPDF`), DOCX (`python-docx`), and TXT extraction, classification, and overlapping chunking.
  - `embeddings/`: `EmbeddingService` (`all-MiniLM-L6-v2`, 384 dimensions).
  - `vector_store/`: `ChromaDBManager` (`dev_echo_knowledge` collection).
  - `retrieval/`: `SemanticRetriever`.
  - `generation/`: `AdaptionClient` (`qwen3.5-397b`).
- **Knowledge Intelligence (`../../intelligence/` & `app/intelligence/`)**:
  - Decision Memory (`DecisionExtractor`, `DecisionStore`, `DecisionRetriever`)
  - Compatibility Intelligence (`CompatibilityExtractor`, `CompatibilityStore`, `CompatibilityChecker`, `CompatibilityRetriever`)
  - Conflict Detection, Knowledge Freshness, Forgotten Knowledge, Knowledge Gap Detection, Evidence-Based QA, and Intelligence Alerts.
- **Relational Database (`app/database.py`, `app/models/models.py`)**: SQLite (`echo_memory.db`) via SQLAlchemy ORM.

## Configuration (`app/config.py`)

Key settings loaded from environment variables / `.env`:
- `DATABASE_URL` (default: `sqlite:///./echo_memory.db`)
- `CHROMA_PERSIST_DIR` (default: `./chroma_db`)
- `UPLOAD_DIR` (default: `./uploads`)
- `ENABLE_DECISION_EXTRACTION` (default: `false`)
- `ENABLE_COMPATIBILITY_EXTRACTION` (default: `false`)
- `ADAPTION_API_KEY` (loaded from `.env` by `AdaptionClient`; `.env.example` contains placeholders only—provide your own key).

## Windows PowerShell Setup

```powershell
# 1. Activate your Python virtual environment
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy .env.example to .env and add your ADAPTION_API_KEY
Copy-Item .env.example .env
```

## Running the Server

```powershell
uvicorn app.main:app --reload --port 8000
```

Interactive Swagger docs: `http://127.0.0.1:8000/docs`

## Running Tests

```powershell
python -m pytest tests -v
```
