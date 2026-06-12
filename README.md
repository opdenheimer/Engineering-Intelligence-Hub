# Engineering Intelligence Hub

A production-grade, 100% local Retrieval-Augmented Generation (RAG) system built for engineering teams. It securely ingests technical documentation, codebase snippets, and incident reports into a vector database, allowing engineers to query internal knowledge using local LLMs with zero data leakage.

## 🏗️ Architecture & Data Flow

This project implements an **Advanced RAG (Retrieve & Re-rank)** pipeline, moving beyond basic semantic search to provide highly accurate, hallucination-free answers.

### The 3-Container Docker Stack
The entire application runs offline via `docker-compose`, ensuring ultimate privacy and a true one-click deployment:
1. **`eng-hub-db` (Database):** A lightweight `pgvector/pgvector:pg15` PostgreSQL container.
2. **`eng-hub-ollama` (AI Engine):** A local Ollama container running `qwen2:0.5b` for generation.
3. **`eng-hub-web` (Application):** A FastAPI backend and pure HTML/JS/CSS frontend.

### The RAG Pipeline Flow
1. **Ingestion (`POST /api/ingest`):** 
   - User uploads a `.txt`, `.md`, or `.pdf` file via the frontend.
   - FastAPI parses the file in-memory (using `pypdf` for PDFs).
   - LangChain chunks the text and uses HuggingFace (`all-MiniLM-L6-v2`) to embed it.
   - Chunks are saved to PostgreSQL via standard SQLAlchemy.
2. **Hybrid Search (The Retriever):**
   - When a user asks a question, the system queries Postgres using **Hybrid Search**.
   - It runs a *Dense Vector Search* (for semantic meaning) AND a *Sparse FTS Search* (for exact keywords/error codes).
   - Postgres combines both searches mathematically using **Reciprocal Rank Fusion (RRF)** to return the top 20 candidates.
3. **Cross-Encoder (The Reranker):**
   - A HuggingFace Cross-Encoder (`ms-marco-MiniLM-L-6-v2`) deeply analyzes the 20 documents against the user's query.
   - It re-scores and filters them down to the top 4 absolute best documents.
4. **Generation:**
   - The top 4 documents are injected into a highly constrained system prompt.
   - The local Ollama LLM generates the final answer and cites its sources.

### Observability (LangSmith)
The entire RAG pipeline (Retrieval -> Rerank -> Generation) has been refactored into a highly modular structure (`app/rag/` and `app/observability/`) and is deeply instrumented using **LangSmith**.
- Each step is wrapped with a `@traceable` decorator to capture latency, input context, and LLM outputs.
- This provides full trace visibility for granular debugging of retrieval failures, reranking drops, or hallucinated generations.

---

## 🚀 How to Use (100% Local Deployment)

Because this project is fully containerized, you do not need to install Python, configure virtual environments, or connect to external cloud databases.

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.
- A free [LangSmith API Key](https://smith.langchain.com/) for pipeline observability.

### 1. Configuration & Boot
1. Rename `.env.example` to `.env` and insert your `LANGCHAIN_API_KEY`.
2. Open your terminal in this project directory and run:
```bash
docker-compose up --build
```
*Note: The first time you run this, it will take a few minutes to pull the database, backend, and AI models. Thanks to persistent Docker Volumes, subsequent startups will take seconds.*

### 2. Access the Hub
Open your web browser and navigate to:
**[http://localhost:8181](http://localhost:8181)**

### 3. Ingest Data
1. Click the **"Data Sources"** button in the left sidebar.
2. Upload a sample `.md`, `.txt`, or `.pdf` file.
3. Wait for the success confirmation (the system is chunking and embedding the data into Postgres).

### 4. Query the Knowledge Base
Type a question about the document you just uploaded into the chat interface. The system will run the Hybrid Retrieve & Re-rank pipeline and provide an answer with source citations.

---

## 🎙️ Notes for Production Scaling

While this MVP is built for local execution, the architecture is designed for seamless enterprise scaling:
- **Database:** By simply modifying the `.env` connection string, the local Postgres container can be replaced with a managed **Supabase Cloud** or **AWS RDS** instance.
- **CI/CD:** The Dockerized nature allows for instant integration with **Jenkins** for automated testing, container registry pushes, and scheduled cron-job data ingestion.
- **Security:** In production, this architecture supports dropping in **LlamaGuard** or **NeMo Guardrails** as an intermediate layer to prevent prompt injections.
