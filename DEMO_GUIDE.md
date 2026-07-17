# Demo Guide

## Start the application

Local terminals:

```powershell
.\scripts\run_backend.ps1
.\scripts\run_frontend.ps1
```

Or use Docker:

```bash
docker compose up --build -d
```

Open `http://127.0.0.1:4200` locally or `http://localhost:4200` with Docker.

## Sign in

Use `admin@example.com` / `Admin@123` for the complete demo. Use the operator account afterward to demonstrate restricted navigation.

## Recommended demo flow

1. **Dashboard** — Point out API health, 9 documents, 284 chunks, 500 inventory records, replenishment totals, and retrieval accuracy.
2. **Documents** — Show the indexed SOP library, module badges, page-derived chunks, and admin-only ingestion controls.
3. **Document RAG** — Ask: “What should I do if damaged goods are found during receiving?” Highlight the `document rag` route, page citations, and retrieved documents.
4. **Structured inventory** — Ask: “Show low-stock items in WH-01.” Highlight the `low stock` route and structured table.
5. **Hybrid workflow** — Ask: “Which low-stock items need reorder and what is the reorder point rule?” Highlight both replenishment data and cited SOP context.
6. **Evaluation** — Show the 62-query retrieval benchmark and 98.39% top-3 accuracy. Explain that it is retrieval-only.
7. **RBAC** — Sign out, use `operator@example.com` / `Operator@123`, and show that inventory, replenishment, and evaluation are hidden and guarded.

## Additional demo questions

- What should I do if damaged goods are found during receiving?
- Show low-stock items in WH-01.
- Which low-stock items need reorder and what is the reorder point rule?
- Where is SKU-1042 located?
- Who can upload warehouse SOP documents?

## Before presenting

- Confirm MongoDB, backend, and frontend are running.
- Open `/health` and verify `status: ok`.
- Run `.\scripts\verify_all_backend.ps1` if the environment changed.
- Keep `ALLOW_OPENAI=false`.
- Never display the contents of `backend/.env` on screen.
