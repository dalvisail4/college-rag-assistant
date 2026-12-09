<div align="center">

# 🎓 College Knowledge Assistant (RAG Portal)

**Citation-Grounded Academic & Administrative Intelligence for KES Shroff College**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![FAISS](https://img.shields.io/badge/Vector%20Store-FAISS-0467DF?style=for-the-badge)](https://github.com/facebookresearch/faiss)
[![Bootstrap 5](https://img.shields.io/badge/UI-Bootstrap%205.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://render.com/)

*Eliminating circular guesswork with page-verified PDF citations, role-aware filtering, one-click `.ics` calendar reminders, and admin knowledge-gap analytics.*

[Live Demo](https://college-rag-assistant.onrender.com) · [Features](#-key-features) · [Screenshots](#-interface-preview) · [Architecture](#-system-architecture) · [Local Setup](#-local-setup)

</div>

---

## 📸 Interface Preview

### 1. Landing Portal & Role-Aware Entry
> *Clean institutional entry point with instant access to the Student Workspace, Document Uploader, and Governance Dashboard.*

![Landing Page](docs/screenshots/landing-page.png)

---

### 2. 3-Column Student RAG Workspace & Verified PDF Inspector
> *Ask questions filtered by Course, Academic Year, and Topic—inspect exact circular excerpts, preview the source PDF page in-app, listen via Text-to-Speech, or export dates to `.ics`.*

![Student Chat Workspace](docs/screenshots/student-workspace.png)

---

### 3. Admin Governance, Audit & Knowledge Gaps Dashboard
> *Real-time KPI tracking, thumbs-up/down satisfaction logs, and an automated queue of unanswered student queries pointing directly to missing circulars.*

![Admin Governance Dashboard](docs/screenshots/admin-dashboard.png)

---

## ✨ Key Features

| Module | Capability | Description |
| :--- | :--- | :--- |
| **Student Q&A** | **Grounded RAG Answers** | Retrieves answers strictly from approved college circulars with numbered `[1]`, `[2]` page citations and anti-hallucination refusal guardrails. |
| **Verification** | **In-App PDF Inspector** | Clicking any citation pill opens the exact circular excerpt alongside an embedded PDF viewer jumped directly to the cited page. |
| **Productivity** | **One-Click `.ics` Calendar** | Automatically detects exam, holiday, and fee dates in replies and generates downloadable `.ics` calendar events (`/api/chat/calendar.ics`). |
| **Accessibility** | **Voice & Audio Playback** | Supports hands-free speech-to-text input (`en-IN`) and browser Text-to-Speech (**Listen**) on every assistant response. |
| **Personalization** | **Academic Context Filters** | Scopes retrieval by Course (`BSc IT`, `BSc AI`, `BCA`, `BCom`, `BAF`, `BMS`, `MSc IT`, `MCA`), Year (`FY`–`PG-II`), and Category. |
| **Governance** | **Knowledge Gap Tracker** | Logs safe-refusal queries on `/admin/dashboard` so faculty and admins know which missing circulars students are searching for. |
| **Lifecycle** | **Circular Version Control** | Upload new PDFs or publish updated versions (`/admin/versions`) while keeping historical audit trails intact. |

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