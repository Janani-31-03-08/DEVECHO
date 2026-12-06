# DEV-ECHO – AI-Powered Engineering Memory & Knowledge Reuse Platform

DEV-ECHO is an AI-powered engineering knowledge management platform designed to capture, organize, retrieve, and reuse technical knowledge from engineering documents.

It helps engineering teams preserve technical decisions, understand technology compatibility, identify knowledge gaps, and retrieve relevant information through an AI-powered conversational interface.

## 🚀 Project Overview

Engineering teams work with multiple technical documents, architecture decisions, technology specifications, and project discussions. Important knowledge can become difficult to find or get lost over time.

DEV-ECHO addresses this problem by combining document processing, semantic search, Retrieval-Augmented Generation (RAG), and engineering intelligence features into a single platform.

Users can upload engineering documents, search stored knowledge, ask questions, and explore extracted technical decisions and compatibility information.

## ✨ Key Features

### 1. Knowledge Vault
- Upload PDF, DOCX, and TXT documents.
- Extract and preprocess document content.
- Split documents into manageable chunks.
- Generate embeddings and store knowledge for semantic retrieval.
- View uploaded document information and processing status.

### 2. Chat with ECHO
- Ask natural-language questions about uploaded engineering knowledge.
- Retrieve relevant document content using semantic search.
- Generate AI-powered responses using retrieved evidence.
- Display supporting citations.
- Structure responses using clear sections such as direct answers, key points, evidence, and limitations.

### 3. Decision Memory
- Extract and store technical decisions.
- Preserve engineering rationale.
- Retrieve previously stored decisions.
- Support knowledge reuse during future engineering work.

### 4. Compatibility Intelligence
- Extract technology and version compatibility information.
- Store technical constraints and dependencies.
- Retrieve compatibility records for reference.

### 5. Intelligence Center
Includes engineering knowledge intelligence capabilities such as:
- Knowledge Freshness
- Forgotten Knowledge Detection
- Knowledge Gap Detection
- Conflict Detection
- Intelligence Alerts

### 6. Knowledge Graph
- Visualize relationships between stored documents and knowledge units.
- Explore connections within the engineering knowledge base.

### 7. Decision Timeline
- Explore stored knowledge and its associated document information through a timeline-style interface.

## 🧠 AI and RAG Workflow

DEV-ECHO uses a Retrieval-Augmented Generation (RAG) approach to generate evidence-grounded answers.

The workflow:

1. User uploads an engineering document.
2. The backend extracts and preprocesses the content.
3. The extracted content is divided into chunks.
4. Sentence Transformers generates vector embeddings.
5. ChromaDB stores the vector representations.
6. When a user asks a question, the system generates a query embedding.
7. Semantic retrieval finds relevant knowledge chunks.
8. Retrieved evidence is passed to the AI model.
9. The system generates a response with supporting citations.

This approach helps connect generated answers to the knowledge available in uploaded documents.

## 🔌 Event-Provided API Integration

As part of the event, we were provided access to the **Adaption AI API**. DEV-ECHO integrates this event-provided API to support AI-powered response generation.

**Integration Details:**
- **API Provider:** Adaption AI
- **Model Used:** `qwen3.5-397b`
- **Purpose:** AI-powered response generation and synthesis of retrieved engineering knowledge.
- **Integration Location:** Backend AI integration layer.
- **Configuration:** API credentials are maintained through environment variables.

The Adaption AI API works with the RAG workflow to generate responses using retrieved engineering evidence.

*Note: API credentials and secret keys are not included in this repository.*

## 🏗️ System Architecture

```text
                  USER
                   |
                   v
            REACT FRONTEND
                   |
                   v
             FASTAPI BACKEND
                   |
          +--------+--------+
          |                 |
          v                 v
   DOCUMENT PROCESSING   AI ENGINE
          |                 |
          v                 v
   TEXT EXTRACTION     ADAPTION AI API
          |
          v
    TEXT CHUNKING
          |
          v
   SENTENCE TRANSFORMERS
          |
          v
       CHROMADB
          |
          v
    SEMANTIC RETRIEVAL
          |
          v
     RAG PIPELINE
          |
          v
   EVIDENCE-BASED ANSWER
          |
          v
       FRONTEND
```

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19 |
| Build Tool | Vite 6 |
| Backend | Python, FastAPI |
| AI API | Adaption AI |
| AI Model | qwen3.5-397b |
| Embeddings | Sentence Transformers |
| Embedding Model | all-MiniLM-L6-v2 |
| Vector Database | ChromaDB |
| Relational Database | SQLite |
| ORM | SQLAlchemy |
| API Testing | Pytest |

## 📁 Project Structure

```text
DEV-ECHO/
│
├── ai_engine/
│   └── AI and RAG-related modules
│
├── intelligence/
│   └── Engineering intelligence modules
│
├── scripts/
│   └── Utility and maintenance scripts
│
├── tests/
│   └── Test files
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   └── pages/
│   ├── package.json
│   └── vite.config.js
│
├── PROJECT-ECHO-BACKEND/
│   └── PROJECT-ECHO-BACKEND/
│       ├── app/
│       │   ├── intelligence/
│       │   └── ...
│       ├── tests/
│       ├── scripts/
│       ├── requirements.txt
│       └── .env.example
│
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

Install the following:

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Janani-31-03-08/DEVECHO.git
cd DEVECHO
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd PROJECT-ECHO-BACKEND/PROJECT-ECHO-BACKEND
```

Create a virtual environment from the project root if one does not already exist:

```bash
cd ../..
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
cd PROJECT-ECHO-BACKEND/PROJECT-ECHO-BACKEND
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the backend directory.

Configure the required API credentials using the provided `.env.example` as a reference.

Example:

```env
ADAPTION_API_KEY=your_adaption_api_key
```

Keep actual API keys private. Never commit `.env` files or expose credentials in source code.

### 4. Start the Backend

From the backend directory:

```powershell
$env:PYTHONPATH = "C:\path\to\DEVECHO"
python -m uvicorn app.main:app --port 8000
```

Replace the example path with the actual project root path.

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

Health check:

`http://127.0.0.1:8000/health`

### 5. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend URL displayed by Vite in the terminal.

## 🧪 Testing

The project includes automated tests for backend functionality and AI-related workflows.

Run the backend test suite from the backend directory:

```powershell
python -m pytest tests -v
```

Run a specific test:

```powershell
python -m pytest tests/test_evidence_qa_fallback.py -v
```

The tests cover implemented functionality such as document processing, evidence-based question answering, and intelligence-related features.

## 🔐 Security and Data Handling

- API credentials are maintained through environment variables.
- Secret files are excluded using `.gitignore`.
- Local database and vector-store runtime data are not committed.
- Uploaded test and runtime documents are kept separate from source code.

## 🎯 Project Objective

The primary objective of DEV-ECHO is to transform scattered engineering knowledge into a searchable, reusable, and intelligent knowledge system.

By combining semantic retrieval, AI-powered question answering, and engineering intelligence, DEV-ECHO helps teams make better use of previously documented technical knowledge.

## 👩‍💻 Repository

**GitHub:** https://github.com/Janani-31-03-08/DEVECHO

**Branch:** `main`

---

**DEV-ECHO – Preserve Engineering Knowledge. Reuse Intelligence. Build Better.**
