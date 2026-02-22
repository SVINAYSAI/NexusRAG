# 🧠 NexusRAG: Enterprise Knowledge Intelligence

A high-performance, enterprise-grade Retrieval-Augmented Generation (RAG) system for intelligent document management and query answering.

Developed by: **S vinay sai**

---

## 🌟 Key Features

*   **⚡ Real-time Streaming**: Experience character-by-character AI responses with minimal latency using Server-Sent Events (SSE).
*   **📂 Multi-Format Support**: Native ingestion for **PDF, DOCX, Markdown, and Text** files.
*   **🖼️ Premium Glassmorphism UI**: A stunning, modern web interface with a dark-mode aesthetic and smooth micro-animations.
*   **🔍 Advanced RAG Pipeline**:
    *   **Recursive Character Splitting**: Smarter chunking that preserves semantic context.
    *   **Grounded Generation**: Ensures AI answers are strictly backed by your uploaded data.
    *   **Source Citation**: View exact matching percentages and source document names for every answer.
*   **🏗️ Enterprise Architecture**: Built with **FastAPI** for high-concurrency and **ChromaDB** for robust vector persistence.
*   **🐳 Docker Ready**: One-click deployment using Docker and Docker Compose.

---

## 🛠️ Tech Stack

### Backend
- **FastAPI**: Performance-focused asynchronous web framework.
- **Google Gemini API**: state-of-the-art LLM for embeddings and grounded generation.
- **ChromaDB**: Native vector database for semantic indexing.
- **SSE (sse-starlette)**: Real-time data streaming to the frontend.
- **SQLite**: Structured metadata storage.
- **pypdf & python-docx**: Advanced document parsing.

### Frontend
- **Vanilla JS (ES6+)**: High-performance logic without framework overhead.
- **Glassmorphism CSS**: Modern blurred panels and vibrant gradients.
- **Marked.js**: Full Markdown support for AI responses.

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.11+
- Google Gemini API Key ([Get it here](https://aistudio.google.com/app/apikey))

### 2. Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd company-knowledge-rag

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_key_here
GEMINI_EMBEDDING_MODEL=embedding-001
GEMINI_GENERATION_MODEL=gemini-1.5-flash
APP_PORT=5000
CHUNK_SIZE=700
CHUNK_OVERLAP=120
```

### 4. Running the App

**Using Python:**
```bash
python -m app.main
```

**Using Docker (Recommended):**
```bash
docker-compose up --build
```

Access the UI at: `http://localhost:5000`

---

## 📖 API Documentation

The absolute latest API documentation is automatically generated and available at `/docs` (Swagger UI) when the server is running.

### Key Endpoints:
- `POST /v1/documents`: Upload and index a new file.
- `POST /v1/query`: Ask a question (supports `stream: true`).
- `GET /v1/health`: Check system and database health.

---

## 🤝 Contributing
Contributions are welcome! If you find a bug or have a feature request, please open an issue or submit a pull request.

**Lead Developer**: S vinay sai

---

## 📄 License
MIT License. Free for personal and commercial use.
