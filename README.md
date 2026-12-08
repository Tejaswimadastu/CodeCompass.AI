# CodeCompassAI

## Run locally

Start the backend in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Then start the backend:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

In a second PowerShell terminal, start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. The backend API documentation is at http://localhost:8000/docs.

## Semantic Code Search

Install the backend dependencies from `backend`, including `sentence-transformers` and `faiss-cpu`. On the first semantic index/search request, the backend downloads `sentence-transformers/all-MiniLM-L6-v2` from Hugging Face if it is not already cached. This runs locally; no embedding API key is used. Repository indexes and chunk metadata are stored under `backend/semantic_indexes/`, outside the uploaded source trees.

The authenticated endpoints are:

- `POST /api/repository/{id}/semantic-index` builds the index or reuses it when source files have not changed.
- `POST /api/repository/{id}/semantic-search` indexes if needed and searches. JSON body: `{"query":"Where is JWT authentication implemented?","top_k":5}`. `top_k` must be between 1 and 20. Results include the relative path, snippet, line range, symbol, and cosine-similarity score.

Run the auth and semantic-search integration tests from `backend` with:

```powershell
python -m unittest test_auth test_semantic_search
```

The semantic integration tests use the real `test_sample` ZIP contents and the actual embedding model; on the first run, allow network access for the model download. Build the frontend with:

```powershell
cd frontend
npm run build
```

## Repository Chat

The Repository Chat tab answers questions about an uploaded repository using retrieved source-code and documentation snippets, and shows the files and line ranges used as sources. Out of the box, it works locally without requiring an external API key or loading the semantic embedding model. Optionally, configure `OPENAI_API_KEY` in the workspace-root `.env` or `backend/.env` to use an OpenAI-compatible chat-completions provider (`OPENAI_BASE_URL` defaults to the OpenAI API and `OPENAI_MODEL` defaults to `gpt-4o-mini`). If an external provider returns HTTP 429, check the provider account's API quota, billing, and request/token rate limits.

## Documentation Generator

The authenticated Documentation Generator works without an LLM provider key. It uses the existing scanned repository metadata and bounded source inspection to create an editable report draft and report missing details. Upload a `.docx` template to retain its Word layout and download an editable Word document, or upload a `.pdf` template to retain its pages and download a PDF with the generated report appended. Install backend requirements (including `python-docx` and `PyMuPDF`) before using template upload or export. Enter team members one per line; roll numbers can be entered one per line in the same order.

- `POST /api/documentation/analyze/{repository_id}` inspects an owned, scanned repository.
- `POST /api/documentation/upload-template` accepts `repository_id` and a `.docx` or `.pdf` file as multipart form data.
- `POST /api/documentation/generate-draft/{repository_id}` creates a built-in or custom-template draft.
- `GET /api/documentation/draft/{draft_id}` retrieves an owned draft; `PUT` on the same path saves edited sections.
- `POST /api/documentation/draft/{draft_id}/regenerate/{section_id}` regenerates one section from repository evidence.
- `POST /api/documentation/finalize/{draft_id}` creates the editable DOCX; `GET /api/documentation/download/{document_id}` downloads it.

Run documentation service tests from `backend` with `python -m unittest test_documentation`. DOCX integration tests run when `python-docx` has been installed from `requirements.txt`.