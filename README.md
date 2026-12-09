# College Knowledge Assistant (RAG Portal)

An academic Retrieval-Augmented Generation (RAG) web platform built with **FastAPI**, **SQLAlchemy**, **FAISS**, and **Sentence-Transformers** for **KES Shroff College**. The portal grounds every student and faculty answer in approved institutional circulars with verifiable page-level PDF citations and strict anti-hallucination guardrails.

---

## Key Features

### Student & Faculty Experience
- **Citation-Grounded Q&A (`/chat`)**: Retrieves answers strictly from active college circulars (`Academic Calendar`, `Fees Structure`, `Library Policy`, `Attendance Rules`, `Scholarship Schemes`, `Anti-Ragging Cell`, `KSKOOL`, and `Campus Cafeteria`) with numbered PDF page pills and an in-app PDF preview drawer.
- **Role & Program Personalization**: Filters and contextualizes responses by program level, course stream (`BSc IT`, `BSc AI`, `BSc Data Science`, `BCA`, `BCom`, `BAF`, `BMS`, `MSc IT`, `MCA`), academic year (`FY`, `SY`, `TY`, `PG-I`, `PG-II`), and topic category.
- **Actionable Study & Accessibility Tools**:
  - **One-Click `.ics` Calendar Reminders**: Automatically detects exam, holiday, and deadline dates in assistant replies and generates downloadable `.ics` events (`/api/chat/calendar.ics`).
  - **Voice Input & Text-to-Speech ("Listen")**: Hands-free speech-to-text query input and browser speech synthesis playback on every reply.
  - **Context-Aware Follow-Ups & Bookmarks**: Dynamic follow-up prompt suggestions, persistent conversation history, message bookmarking, and thumbs-up/down feedback.

### Admin & Document Governance
- **Document Upload & Version Control (`/admin/upload`, `/admin/versions`)**: Upload new circulars or publish updated document versions while preserving historical audit trails and active index pointers.
- **Audit, Feedback & Knowledge Gaps (`/admin/dashboard`)**: Tracks query volume, student satisfaction ratings, flagged replies, and an automated **Knowledge Gaps** feed (`/api/chat/knowledge-gaps`) surfacing unanswered student questions caused by missing circulars.

---

## Tech Stack

- **Backend**: Python 3.9+, FastAPI, Uvicorn, Pydantic
- **Database & ORM**: SQLAlchemy, SQLite (with PBKDF2-SHA256 password hashing and session-based role authentication)
- **RAG & Vector Retrieval**: FAISS (`faiss-cpu`), Sentence-Transformers (`all-MiniLM-L6-v2`), PyMuPDF / PDF text chunking
- **Frontend**: Jinja2 Templates, Bootstrap 5.3, Bootstrap Icons, Marked.js, Vanilla JavaScript (Light/Dark mode)

---

## Project Structure

```text
college-rag-assistant/
├── app/
│   ├── main.py                  # FastAPI application entrypoint & router registration
│   ├── config.py                # Environment & path configuration
│   ├── database.py              # SQLAlchemy engine & session management
│   ├── models.py                # User, Document, DocumentVersion, Chunk, Conversation, Message & Feedback models
│   ├── routers/
│   │   ├── auth.py              # Registration, login, logout & role helpers
│   │   ├── chat.py              # RAG Q&A, history, bookmarks, feedback, .ics export & knowledge gaps API
│   │   ├── admin.py             # Circular upload, version activation & PDF serving API
│   │   └── web.py               # HTML page routes (/, /chat, /profile/setup, /admin/*)
│   ├── services/
│   │   ├── ingestion.py         # PDF/text parsing & page-aware chunking
│   │   ├── vector_store.py      # FAISS index creation, persistence & similarity search
│   │   └── rag_pipeline.py      # Prompt grounding, citation assembly & refusal guardrails
│   └── templates/               # Jinja2 HTML views (home, chat, admin_dashboard, etc.)
├── data/
│   ├── faiss_indexes/           # Persisted FAISS vector indexes & chunk maps
│   └── raw_docs/                # Uploaded official circulars and reference documents
├── tests/
│   └── run_acceptance_benchmark.py
├── Procfile                     # Production start command for Render / PaaS
├── requirements.txt             # Python dependencies
└── README.md