# PathFinder AI

A career planning workspace built with React, TypeScript, Vite, FastAPI and LangGraph. Open the sample dashboard, try a task and build a plan for your own target role. The guided planner works with no private keys. Groq, Pinecone and Upstash are independent optional integrations.

![Sample workspace](docs/desktop.jpg)

## Start on Windows

Extract the entire ZIP into a **new folder**. Use Python 3.12, Node.js 22.12+ or 24 and npm. An internet connection is needed to install dependencies. Open the project folder containing this README in PowerShell.

Run `Start-Windows.cmd` by double-clicking it or typing `.\Start-Windows.cmd`. It creates a Python environment, copies missing example configuration files, installs packages, checks the frontend build and launches two local processes. Leave both windows open. Visit http://127.0.0.1:5173. Stop each process with Ctrl+C. The launcher reinstalls frontend packages each time. For faster restarts use the commands below.

### Manual setup

In the project root, use this on first setup. If you already created either environment file, keep your existing values.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path frontend\.env.local)) { Copy-Item frontend\.env.example frontend\.env.local }
npm.cmd --prefix frontend ci
~~~

Run the following in two terminals, both starting in the project root.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

~~~powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1
~~~

On macOS or Linux use `python3.12 -m venv .venv`, substitute `.venv/bin/python` for the Windows interpreter, use `cp` to copy the example files and `npm` instead of npm.cmd.

API status is available at http://127.0.0.1:8000/api/health and interactive API docs at http://127.0.0.1:8000/docs. If you change ports, update VITE_API_URL and ALLOWED_ORIGINS. Restart the affected server after editing its environment file.

## Two-minute walkthrough

1. Open **Continue learning**, check off a task, add a note and reload. Use Calendar to download four milestone dates measured from today, or Print / PDF to export the expanded plan.
2. Choose **New roadmap**. Try Data Analyst with Python and SQL, paste a job description mentioning Tableau and set six hours per week. Review the imported skills before creating the plan. Scanned and password-protected PDFs need to be converted first.
3. In **Skill analysis**, compare a second role and create a separate plan. Switch between plans in **My plans**.
4. In **Resources**, add a text-based PDF and search inside it. In **AI advisor**, enable matching passages and ask which PDF discusses a keyword. Guided mode can quote matching text and respond to specific question types. Free-form conversation needs Groq.
5. Use **Settings** to see configured services and clear local data. The starter profile and sample progress are fictional.

## Add keys in stages

Keep secrets only in the root `.env`. The frontend's `frontend/.env.local` holds only the public API origin. Never expose service keys as VITE_ variables or commit them. The original unused Supabase integration has been removed.

| Integration | Setup | Verification |
| --- | --- | --- |
| Groq | Set GROQ_API_KEY. GROQ_MODEL defaults to the original llama-3.3-70b-versatile. Use a currently enabled chat model with JSON output in your account. | Restart the API. On New roadmap enable **Use Groq AI** before importing a résumé for AI parsing or submitting a plan. Existing plans keep their original mode. Check the mode indicator, fallback notices and advisor labels. |
| Upstash Redis REST | Set both UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN. Use a private database. Enable caching in Settings for personal plans. | Send a message and use Restore cache in the same browser. The latest turn and up to 12 preceding messages are cached for 24 hours, capped by CHAT_HISTORY_MAX_MESSAGES. |
| Pinecone | Follow the optional setup below. Retrieval runs only for AI planning. | Check reference filenames under Roadmap. If no passages are returned, a notice appears on Overview. |

After entering credentials, run the optional check below. It sends a tiny Groq request, queries the configured vector index and writes, reads and deletes a temporary Redis record. This can consume quota. Missing integrations are skipped. A configured indicator alone does not verify credentials.

~~~powershell
.\.venv\Scripts\python.exe -m backend.doctor --live
~~~

### Optional vector search

The app avoids loading a large model during normal startup. To enable retrieval, create a dense cosine index in Pinecone with dimension 768 for BAAI/bge-base-en-v1.5. Set PINECONE_API_KEY and PINECONE_INDEX_NAME. Use a fresh **pathfinder-v2** namespace so older data, including any accidentally indexed CV, is excluded. Never index private résumés in a shared namespace.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-vector.txt
.\.venv\Scripts\python.exe -m backend.ingest
.\.venv\Scripts\python.exe -m backend.doctor --live
~~~

Ingestion uploads text chunks and vectors to the selected index. Only the four explicitly named reference PDFs in backend/ingest.py are eligible. Check usage rights before ingesting or publishing those materials. Use a new namespace when replacing a collection to avoid stale chunks. The default model downloads on first use and requires extra disk space, memory and CPU. Start with Groq alone on a small host. A long first inference may exceed the UI timeout. Warm the model before serving traffic.

## Architecture and data handling

- The profile is structured input. LangGraph normalizes skill names, retrieves optional references, validates optional Groq JSON and builds a four-phase curriculum. Each request gets a fresh state. No account is required.
- Guided mode uses 14 editable role checklists and role-specific exercises. Custom roles receive a general fallback with detected job keywords. The skill percentage counts listed matches divided by checklist size. It does not measure proficiency or predict employment. Each milestone is rounded up to whole weeks using the time budget.
- The frontend stores plans, extracted guide text, job descriptions, notes and conversations in browser local storage. These are visible to anyone using that browser profile. There is no cross-device account sync. Do not use a shared computer for private data.
- PDF text extraction runs on FastAPI. The app does not retain the PDF. The text library keeps six files up to 75,000 characters each. It searches overlapping text passages locally. Personal library material is separate from the shared Pinecone index. Chat excerpts and messages are sent to FastAPI. Opting into AI can share inputs and relevant excerpts with Groq. Existing conversation history can include prior excerpts.
- On a personal plan, optional Redis caching uses a random per-plan bearer ID. Protect browser storage and use HTTPS. Clearing local storage removes the ID and leaves any cache to expire. With caching enabled clear a conversation first to remove its remote copy immediately.
- This is a coordinated replacement of the original client and backend. The old raw_text/session API and memory checkpoints are replaced by structured profile payloads and local plans. Use the bundled parts together. The new sample fixture can be regenerated using `python -m backend.sample`.

## Testing

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm.cmd --prefix frontend run build
~~~

Optional browser check with both servers running locally in guided mode on the default ports, using isolated profiles and a synthetic PDF.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests/browser_smoke.py
~~~

## Before deployment

Keep the project private until your team agrees on publication and credit. This edition builds on the supplied PathFinder-AI team project. Retain the original authorship and reference-document attribution. The personal CV from the supplied archive is excluded.

- Use frontend as the Vite root, npm ci, npm run build and dist as output. Set VITE_API_URL to the HTTPS backend origin before building. Navigation uses hash links.
- Run the backend from the repository root with `python -m pip install -r requirements.txt` and `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`. Use /api/health for readiness. Set ALLOWED_ORIGINS to the exact frontend origin without a trailing slash.
- This is a local evaluation build. Before a public deployment, enforce an upstream request size cap, PDF processing memory and execution limits, shared rate limits and provider spending caps. Avoid logging request bodies. The included 30 POSTs per minute per client limit is process-local. CORS does not protect a public API from third-party usage. For restricted use add authentication. Test live service quotas and the full consent flow first.
