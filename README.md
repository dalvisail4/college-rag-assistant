<div align="center">

# 🎓 College Knowledge Assistant (RAG Portal)

**Citation-Grounded Academic & Administrative Intelligence for KES Shroff College**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![FAISS](https://img.shields.io/badge/Vector%20Store-FAISS-0467DF?style=for-the-badge)](https://github.com/facebookresearch/faiss)
[![Bootstrap 5](https://img.shields.io/badge/UI-Bootstrap%205.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://render.com/)

*Grounded academic answers with page-verified PDF citations, role-aware filtering, one-click `.ics` calendar reminders, and admin knowledge-gap analytics.*

[Live Demo](https://college-rag-assistant.onrender.com) · [Features](#-key-features) · [Screenshots](#-interface-preview) · [Architecture](#-system-architecture) · [Local Setup](#-local-setup)

</div>

---

## 📸 Interface Preview

### 1. Landing Portal & Role-Aware Entry
> *Institutional entry point with direct access to the Student Workspace, Document Uploader, and Governance Dashboard.*

![Landing Page](docs/screenshots/landing-page.png)

---

### 2. 3-Column Student RAG Workspace & Verified PDF Inspector
> *Ask questions filtered by Course, Academic Year, and Topic—inspect exact circular excerpts, preview the source PDF page in-app, listen via Text-to-Speech, or export dates to `.ics`.*

![Student Chat Workspace](docs/screenshots/student-workspace.png)

---

### 3. Admin Governance, Audit & Knowledge Gaps Dashboard
> *KPI tracking, thumbs-up/down satisfaction logs, and a queue of unanswered student queries pointing directly to missing circulars.*

![Admin Governance Dashboard](docs/screenshots/admin-dashboard.png)

---

## ✨ Key Features

| Module | Capability | Description |
| :--- | :--- | :--- |
| **Student Q&A** | **Grounded RAG Answers** | Retrieves answers strictly from approved college circulars with numbered `[1]`, `[2]` page citations and refusal guardrails. |
| **Verification** | **In-App PDF Inspector** | Clicking any citation pill opens the exact circular excerpt alongside an embedded PDF viewer jumped directly to the cited page. |
| **Productivity** | **One-Click `.ics` Calendar** | Detects exam, holiday, and fee dates in replies and generates downloadable `.ics` calendar events (`/api/chat/calendar.ics`). |
| **Accessibility** | **Voice & Audio Playback** | Supports hands-free speech-to-text input (`en-IN`) and browser Text-to-Speech (**Listen**) on assistant responses. |
| **Personalization** | **Academic Context Filters** | Scopes retrieval by Course (`BSc IT`, `BSc AI`, `BCA`, `BCom`, `BAF`, `BMS`, `MSc IT`, `MCA`), Year (`FY`–`PG-II`), and Category. |
| **Governance** | **Knowledge Gap Tracker** | Logs safe-refusal queries on `/admin/dashboard` so faculty and admins know which missing circulars students are searching for. |
| **Lifecycle** | **Circular Version Control** | Upload new PDFs or publish updated versions (`/admin/versions`) while preserving historical audit trails. |

---

## 🧠 System Architecture

```mermaid
flowchart LR
    A[Admin Uploads PDF Circular] --> B[Page-Aware Text Chunker]
    B --> C[Sentence-Transformers<br/>all-MiniLM-L6-v2]
    C --> D[(FAISS Vector Index<br/>+ SQLite Metadata)]

    E[Student Query + Filters] --> F[Semantic Similarity Search]
    D --> F
    F --> G[Grounded Prompt +<br/>Refusal Guardrail]
    G --> H[Verified Answer +<br/>Page Citations + .ics]
      

🛠 Tech Stack
Backend & API: Python 3.9+, FastAPI, Uvicorn, Pydantic

Database & Auth: SQLAlchemy ORM, SQLite, PBKDF2-SHA256 Password Hashing, HTTP Session Cookies

Embeddings & Retrieval: faiss-cpu, sentence-transformers (all-MiniLM-L6-v2), PyMuPDF (fitz)

Frontend: Jinja2 Templates, Bootstrap 5.3, Bootstrap Icons, Marked.js, Web Speech API (Light & Dark Theme)

📂 Project Structure
Plaintext
college-rag-assistant/
├── app/
│   ├── main.py                  # FastAPI entrypoint & router mounting
│   ├── config.py                # Environment & storage path configuration
│   ├── database.py              # SQLAlchemy engine & DB session dependency
│   ├── models.py                # User, Document, DocumentVersion, Chunk, Conversation, Message & Feedback
│   ├── routers/
│   │   ├── auth.py              # Registration, login, logout & role guards
│   │   ├── chat.py              # /ask, /conversations, /bookmark, /feedback, /calendar.ics & /knowledge-gaps
│   │   ├── admin.py             # Circular ingestion, version management & PDF file streaming
│   │   └── web.py               # Jinja2 HTML views (/, /chat, /profile/setup, /admin/*)
│   ├── services/
│   │   ├── ingestion.py         # PDF parsing & page-numbered chunk extraction
│   │   ├── vector_store.py      # FAISS index persistence & filtered similarity search
│   │   └── rag_pipeline.py      # Grounded context assembly, citation mapping & refusal guardrails
│   └── templates/               # Responsive Light/Dark Jinja2 UI templates
│       ├── home.html            # Public landing portal
│       ├── login.html           # Role-aware login view
│       ├── register.html        # Student & faculty registration
│       ├── profile_setup.html   # Course, stream & academic year onboarding
│       ├── chat.html            # 3-column RAG workspace with PDF inspector & TTS
│       ├── admin_dashboard.html # KPI analytics, feedback audit & knowledge gaps tracker
│       ├── admin_upload.html    # Circular upload interface
│       └── admin_versions.html  # Document version lifecycle manager
├── data/
│   ├── faiss_indexes/           # Persisted FAISS vector indexes & JSON chunk maps
│   └── raw_docs/                # Official college circulars & reference documents
├── docs/
│   └── screenshots/             # UI preview screenshots rendered in README
├── sample_pdfs/                 # Sample circulars for local testing
├── tests/
│   ├── acceptance_report.json
│   └── run_acceptance_benchmark.py
├── .gitignore                   # Excludes venv, .env & local cache files
├── Procfile                     # Production Uvicorn command for Render
├── requirements.txt             # Python dependencies
└── README.md

💻 Local Setup
Clone the repository

Bash
git clone [https://github.com/dalvisail4/college-rag-assistant.git](https://github.com/dalvisail4/college-rag-assistant.git)
cd college-rag-assistant

Create and activate a virtual environment

PowerShell
python -m venv venv
.\venv\Scripts\activate
(On macOS/Linux, run source venv/bin/activate.)

Install dependencies

PowerShell
pip install -r requirements.txt
Configure environment variables
Create a .env file in the project root (excluded from Git via .gitignore):

Code snippet
GROQ_API_KEY=your_api_key_here
SECRET_KEY=your_random_secret_key
Launch the development server

PowerShell
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
Open http://127.0.0.1:8001 in your browser.

☁️ Cloud Deployment (Render)
Connect dalvisail4/college-rag-assistant to a new Web Service on Render.

Set Build Command to pip install -r requirements.txt and Start Command to uvicorn app.main:app --host 0.0.0.0 --port $PORT.

Add your .env keys under Environment Variables and click Deploy Web Service.
'@
git add README.md docs/
git commit -m "Finalize clean README with screenshots, structure, and setup"
git push