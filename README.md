# PathFinder AI

A career planning workspace built with FastAPI, LangGraph, React and TypeScript. Developed from the [PathFinder-AI team project](https://github.com/isha0601/PathFinder-AI). This edition adds an interactive sample plan, progress tracking, gap comparisons, document search and optional AI guidance.

## AI providers

See [UPDATE.md](UPDATE.md) for automatic failover, privacy, billing checks and local diagnostics. Keep secrets on the backend.

## Local development

Use Python 3.12 and Node 22.12+ or 24. Create a Python virtual environment and activate it. Copy .env.example to .env, keep credentials private and start with no keys for the Demo planner.

~~~sh
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000
~~~

In a second terminal run npm ci and npm run dev from frontend. Open http://127.0.0.1:5173. AI answers are available on sample and personal plans when an AI provider is configured. Enable AI separately for résumé extraction and roadmap generation. Optional Upstash history can be enabled in Settings. Plans and PDF excerpts are saved in this browser profile. Avoid sharing sensitive documents. The Demo planner uses role checklists, not predictions of hiring outcomes.

## Render and Vercel

1. For optional Pinecone search, use a local machine with requirements-vector.txt installed and the same BGE model as the indexed guides. Run python -m backend.export_roles from this folder. Commit only backend/role_vectors.json for the generated vectors. This file contains embeddings of 14 public job titles and no user input. The hosted service queries the existing pathfinder-v2 namespace using these vectors. Custom roles without a matching title skip vector retrieval. Without the file, planning still works with a warning if retrieval is enabled. Original reference materials are excluded. Only ingest authorized documents locally.
2. Create a Render Blueprint using render.yaml. Use a unique service name if necessary. Initially set ALLOWED_ORIGINS to http://localhost:5173. Set provider secrets in Render only. Use your working Groq model ID. Check /api/health on the assigned API URL. Configured indicators do not verify live keys.
3. Import the repository into Vercel. Set Root Directory to frontend, framework Vite and VITE_API_URL to the HTTPS Render origin. Deploy and copy the stable production origin.
4. Update ALLOWED_ORIGINS on Render to the exact Vercel origin with no trailing slash. Save, restart and check Settings from Vercel. Keep API keys out of Vercel and Git. Use provider budget controls and an upstream rate limit before wider distribution. The included per-process request limits do not replace abuse protection. Use synthetic PDFs for testing.
5. Run python -m backend.doctor --live on the configured machine for optional paid-service checks. Local development defaults to full embeddings with requirements-vector.txt. Render uses requirements-render.txt and VECTOR_MODE=precomputed.

## Verification

Run python -m unittest discover -s tests -v and npm --prefix frontend run build. For an optional end-to-end smoke test install requirements-browser.txt and Playwright Chromium, run both services locally and execute python tests/browser_smoke.py. The smoke test uses synthetic data.
