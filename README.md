# Enterprise Warehouse AI Copilot

A full-stack AI copilot for warehouse operations. It answers SOP questions with citations, routes structured inventory queries, identifies low-stock and replenishment needs, combines operational data with policy context, streams responses, and measures retrieval quality.

> All included warehouse data is synthetic and intended for portfolio demonstrations only.

## Key features

- JWT authentication and role-based access control
- Angular and Angular Material operations console
- Switch between light and dark mode on the sign-in screen or toolbar. The browser remembers your choice.
- In Copilot Chat, **Download chat** saves the current conversation as a text file with visible table rows, retrieved documents and page citations. Wait for the response to finish before downloading.
- Inventory Lookup charts show record counts by stock status and available units by warehouse for all matching rows, including those on other pages.
- Intelligent Inventory Risk Monitor: Automatically classifies inventory into Critical, At Risk, and Healthy categories, providing real-time stock risk visibility, prioritized replenishment insights, and risk-based inventory filtering.
  Risk is recalculated when inventory is fetched. Missing or invalid thresholds show as **Unknown** and are excluded from the three dashboard counts.
- In Inventory Lookup, **Download CSV** exports all matching rows across every page. **Clear filters** resets the search and all filters, returns to the first page, and keeps your page size.
- FastAPI backend with MongoDB structured storage
- ChromaDB vector database and PDF ingestion
- Gemini embeddings and grounded RAG answers with page citations
- Deterministic smart routing across document RAG, inventory, low stock, replenishment, and hybrid workflows
- Server-Sent Events streaming chat
- Retrieval evaluation over 62 warehouse queries
- Gemini-first cost controls with OpenAI disabled by default

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | Angular, Angular Material, TypeScript, RxJS |
| Backend | FastAPI, Python 3.12, MongoDB, ChromaDB, LangChain |
| AI | Gemini API, RAG, embeddings, vector search, deterministic query routing, SSE streaming |
| Delivery | Docker Compose, Nginx, PowerShell and Bash setup scripts |

## Architecture

```mermaid
flowchart LR
    UI[Angular Frontend] -->|JWT REST and SSE| API[FastAPI Backend]
    API --> AUTH[Authentication and RBAC]
    API --> CHAT[Chat and Smart Router]
    API --> INV[Inventory Services]
    API --> RAG[RAG and Evaluation]
    AUTH --> MDB[(MongoDB)]
    INV --> MDB
    RAG --> MDB
    RAG --> CDB[(ChromaDB)]
    CHAT --> GEMINI[Google Gemini API]
    RAG --> GEMINI
```

## Synthetic dataset

- 9 warehouse PDF guides and SOPs
- More than 100 pages of warehouse documentation
- 500 inventory records across three warehouses
- 62 labeled RAG evaluation queries
- No confidential or production company data

## Demo users

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@example.com` | `Admin@123` |
| Warehouse manager | `manager@example.com` | `Manager@123` |
| Inventory analyst | `analyst@example.com` | `Analyst@123` |
| Warehouse operator | `operator@example.com` | `Operator@123` |

These credentials are for local portfolio demonstrations only.

## Local setup without Docker

Prerequisites: Python 3.12, Node.js 22+, MongoDB, and a Google Gemini API key.

1. Clone the repository and enter its directory.
2. Create the backend environment file:

   ```powershell
   Copy-Item backend/.env.example backend/.env
   ```

3. Set `GOOGLE_API_KEY` and replace `JWT_SECRET` in `backend/.env`. Keep `LLM_PROVIDER=gemini`, `ALLOW_OPENAI=false`, and `OPENAI_API_KEY=`.
4. Start MongoDB on port `27017`.
5. Install backend dependencies:

   ```powershell
   .\scripts\setup_backend.ps1
   ```

6. Seed users and inventory:

   ```powershell
   .\.venv\Scripts\python.exe backend\scripts\seed_users.py
   .\.venv\Scripts\python.exe backend\scripts\seed_inventory.py
   ```

7. Index the documents safely. Existing documents are skipped:

   ```powershell
   .\.venv\Scripts\python.exe backend\scripts\index_documents.py --all --yes
   ```

8. Run the backend:

   ```powershell
   .\scripts\run_backend.ps1
   ```

9. In another terminal, install and run the frontend:

   ```powershell
   .\scripts\setup_frontend.ps1
   .\scripts\run_frontend.ps1
   ```

10. Open `http://127.0.0.1:4200`. API documentation is available at `http://127.0.0.1:8001/docs`.

Bash equivalents are available under `scripts/` for macOS and Linux.

## Docker setup

1. Copy the safe backend template and add your Gemini key:

   ```powershell
   Copy-Item backend/.env.example backend/.env
   ```

2. Build and start the stack:

   ```bash
   docker compose up --build -d
   ```

3. Seed the persistent MongoDB volume:

   ```bash
   docker compose exec backend python scripts/seed_users.py
   docker compose exec backend python scripts/seed_inventory.py
   ```

4. Index PDFs intentionally; already indexed files are skipped:

   ```bash
   docker compose exec backend python scripts/index_documents.py --all --yes
   ```

5. Open `http://localhost:4200`. The browser calls the mapped backend at `http://localhost:8001`.

MongoDB data and backend vector/upload storage use named volumes. `Data/` is mounted read-only into the backend container. PDF indexing never runs automatically at startup.

## Verification

Start the backend before running the integration scripts:

```powershell
.\scripts\verify_all_backend.ps1
```

Or run checks individually:

```powershell
.\.venv\Scripts\python.exe backend\scripts\verify_rag.py
.\.venv\Scripts\python.exe backend\scripts\verify_smart_routing.py
.\.venv\Scripts\python.exe backend\scripts\verify_streaming.py
.\.venv\Scripts\python.exe backend\scripts\verify_evaluation.py
```

Frontend verification:

```powershell
Set-Location frontend
npm test -- --watch=false
npm run build
```

## Verified evaluation results

| Metric | Result |
|---|---:|
| Total queries | 62 |
| Top-1 retrieval accuracy | 93.55% |
| Top-3 retrieval accuracy | 98.39% |
| Module top-3 accuracy | 98.39% |
| Failed queries | 0 |

Compact latest JSON and CSV reports are retained under `backend/reports/` for portfolio review.

## Cost safety

- Gemini is the default and only enabled provider.
- `ALLOW_OPENAI=false` blocks OpenAI calls even if a key is accidentally present.
- No OpenAI API key is required.
- API keys belong only in ignored `.env` files and are never baked into Docker images.
- Documents are indexed only by an explicit endpoint or command.
- Duplicate indexing and embedding calls are skipped unless `--force` is intentionally supplied.

## Screenshots

Add portfolio screenshots under `docs/screenshots/` using these names:

- `login.png` — Login page
- `dashboard.png` — Operations dashboard
- `chat-citations.png` — Copilot response with citations
- `inventory.png` — Filtered inventory page
- `evaluation.png` — Retrieval evaluation page

## Portfolio resume bullets

- Built a full-stack warehouse AI copilot using Angular, FastAPI, MongoDB, ChromaDB, and Gemini-based RAG.
- Indexed 100+ pages of synthetic warehouse SOP documentation into a vector database with cited responses.
- Implemented smart routing across document RAG, inventory lookup, low-stock detection, replenishment suggestions, and hybrid workflows.
- Evaluated retrieval quality using 62 warehouse queries, achieving 98.39% top-3 retrieval accuracy.
- Built a streaming chat UI with role-based access control and JWT-secured backend APIs.

See [DEMO_GUIDE.md](DEMO_GUIDE.md) for a presentation flow and [SECURITY_NOTES.md](SECURITY_NOTES.md) for security boundaries.
