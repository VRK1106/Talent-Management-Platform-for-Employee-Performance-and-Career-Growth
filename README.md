# StudySphere: AI Study Coach for Students & Teachers 🚀

> **An offline-capable AI tutor that notices what you got wrong and schedules exactly when to relearn it, by voice.**

---

## 📌 Project Overview

**StudySphere** turns a student's own notes and a teacher's reference PDFs into a closed learning loop:

1. **Upload notes**: PDFs are indexed for grounded, cited answers (RAG over ChromaDB + BGE embeddings).
2. **Plan**: the AI builds a 6-day exam-prep sprint with daily tasks and a Day 5 gateway exam.
3. **Test**: exams are generated from the same material and graded instantly.
4. **Diagnose**: wrong answers are mapped to weak concepts.
5. **Remember**: weak concepts go into an FSRS spaced-repetition review queue, which feeds the next sprint.

Students and teachers can drive the whole loop by voice (`Sphere Voice AI`), and it can run fully offline with a local Ollama model, so student data never leaves the school's machine.

> **Origin and Ryze Hacks 2026 disclosure:** StudySphere began as an internship project built for corporate trainees (July–September 2026). For Ryze Hacks 2026 (Dec 10–17) we re-targeted it at students and teachers and added new features during the event; the commit history shows what was built when.

---

## ✨ Key Features

- 🔐 **Multi-Role Authentication & Access Control**:
  - Distinct portals for **Students** and **Teachers** (admin role).
  - User registration, login, profile management, and accommodation requests.
  - Facial recognition descriptor support for biometric user verification.

- 📊 **Interactive Executive Dashboard & Analytics**:
  - Real-time KPIs for active students, completed exams, assignees, and sprint progress.
  - Student grade breakdowns, score distributions, and performance history.

- 📥 **Document Ingestion & Semantic RAG Engine**:
  - Ingest PDF documents with automatic layout preservation and OCR fallback.
  - BGE-Large (`BAAI/bge-large-en-v1.5`) embeddings via Sentence-Transformers.
  - Persistent vector storage powered by **ChromaDB**.
  - RAG query generation using local Ollama (`qwen2.5-coder`) or Groq API cloud models.

- 🎙️ **Sphere Voice AI Assistant**:
  - Real-time voice query input (Speech-to-Text) with live audio visualizer.
  - Text-to-Speech (TTS) automated answer readout.
  - Dynamic tool calling to fetch student metrics, list exams, create class announcements, or trigger exam generation directly via voice.

- 📝 **AI Exam & Sprint Study Plan Generator**:
  - Automatically construct multi-question exams from single or combined PDF reference documents.
  - Generate 6-day Sprint study plans with daily tasks, reference materials, and Day 5 Gateway Exams.
  - Instant grading, score submission, and student performance reporting.

- 📢 **Email Notifications Service**:
  - Automated credential delivery for new user registrations.
  - Instant SMTP broadcasts for class announcements and assigned exams.

- 🖥️ **System Info & Hardware Diagnostics**:
  - Real-time system monitoring (CPU/GPU utilization, memory, vectorstore status).

---

## 📂 Project Architecture

```
StudySphere/
├── app.py                     # Entry point for the Flask MVC web application
├── requirements.txt           # Python package dependencies
├── .env.example               # Environment template configuration file
├── README.md                  # Main setup and documentation guide
├── .gitignore                 # Version control exclusion rules
├── assets/                    # Styling, CSS stylesheets, and images
│   └── styles.css             # Glassmorphism dark/light design system
├── templates/                 # HTML5 Jinja2 view templates
│   ├── base.html              # Core navigation layout and header
│   ├── login.html             # User authentication portal
│   ├── dashboard.html         # Executive performance & KPI dashboard
│   ├── ingest.html            # Document uploading & vector indexing
│   ├── search.html            # Semantic search lab & Qwen/Groq RAG
│   ├── exams.html             # Exam creation, assignment, & grading
│   ├── voice_assistant.html   # Sphere Voice AI interactive interface
│   └── system_info.html       # Hardware diagnostics & system health
├── src/                       # Backend business logic modules
│   ├── config.py              # Application settings, paths, & RAG parameters
│   ├── users.py               # SQLite user database, auth, & face descriptors
│   ├── exams.py               # Exam schema, scoring, & assignment handling
│   ├── sprints.py             # 6-day Sprint study plan generator & manager
│   ├── student_performance.py # Student analytics & score aggregations
│   ├── ingest.py              # PDF extraction, OCR fallback, & text chunking
│   ├── embeddings.py          # Sentence-Transformers embedding wrapper
│   ├── vectorstore.py         # ChromaDB index operations, search, & stats
│   ├── llm.py                 # Ollama & Groq API LLM connectors
│   ├── voice_agent.py         # Sphere Voice AI prompt engine & tool execution
│   └── mail.py                # Asynchronous SMTP email dispatching
└── documents/                 # Directory for raw uploaded reference PDFs
```

---

## 🛠️ Prerequisites

1. **Python**: Version **3.10** or higher.
2. **LLM Provider** (Choose one or both):
   - **Local Ollama** (Recommended for 100% offline privacy): Install [Ollama](https://ollama.ai/) and pull `qwen2.5-coder`.
   - **Groq API** (For cloud LLM processing): Obtain an API key from [Groq Console](https://console.groq.com/).
3. **Optional**: Chrome/Edge browser for Web Speech API microphone features.

---

## 🚀 Quick Setup & Installation Guide

### Step 1: Clone the Repository

```bash
git clone https://github.com/VRK1106/Talent-Management-Platform-for-Employee-Performance-and-Career-Growth.git
cd Talent-Management-Platform-for-Employee-Performance-and-Career-Growth
```

### Step 2: Create & Activate Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the root directory by copying `.env.example`:

```bash
cp .env.example .env
```

Edit `.env` to configure your settings:
```env
EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
CHROMA_DB_PATH=./chroma_db
CHROMA_COLLECTION=talent_sphere_docs
CHUNK_SIZE=800
CHUNK_OVERLAP=150
TOP_K=5
DOCUMENTS_DIR=./documents
GROQ_API_KEY=your_groq_api_key_here
```

### Step 5: Launch the Application

Run `app.py` to start the Flask server:

```bash
python app.py
```

The application will initialize SQLite databases (`users.db`, `exams.db`) and open at:
👉 **`http://localhost:5000`** (or `http://127.0.0.1:5000`)

### Step 6 (optional): Load the demo data

```bash
python seed_demo.py
```

This creates a ready-to-explore demo: a Week 1 "AI Foundations" sprint built from the four sample PDFs in `demo/documents`, a graded practice quiz with two wrong answers (so weak concepts and review cards appear), five days of Exam Stress Mode check-ins, and two logins:

| Role | User ID | Password |
|---|---|---|
| Student | `student` | `learn-demo` |
| Teacher | `teacher` | `teach-demo` |

It is safe to run more than once. It also replaces the built-in `admin` / `admin123` password with a random one.

---

## ☁️ Public Demo Deployment (Docker)

The `Dockerfile` runs everything in one container: the Flask app, an on-disk Chroma index (`CHROMA_MODE=embedded`), the small CPU embedding model `BAAI/bge-small-en-v1.5`, and `DEMO_MODE=1`. Demo mode shows the demo logins on the sign-in page and blocks actions that would wipe shared data. The demo is re-seeded on every start.

**Hugging Face Spaces (free, recommended):** create a Space with the **Docker** SDK, push this repository to it, and add two secrets under *Settings → Variables and secrets*: `GROQ_API_KEY` and `SECRET_KEY` (any long random string). The app listens on port `7860`.

**Render:** create a *Web Service* from this repository with runtime **Docker**, and set the same two environment variables. A free 512 MB instance is tight for PyTorch, so pick at least 1 GB of RAM.

**Locally:**

```bash
docker build -t studysphere-demo .
docker run -p 7860:7860 -e GROQ_API_KEY=your_key -e SECRET_KEY=change-me studysphere-demo
```

---

## 📄 License & Maintainer

Developed for workforce training, performance acceleration, and career elevation.
For questions or support, contact **VRK1106**.
