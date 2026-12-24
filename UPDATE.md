# Installing the PathFinder update

Extract this archive into a new folder. For a local project with an existing Git history, merge the contents into the project root on a new branch. Replace matching application files. Keep your .git, .env, frontend/.env.local, original documents, data folder and existing virtual environment. No secrets, personal résumé or source reference PDFs are included.

Run Start-Windows.cmd from the project root or use the README commands. For the same lightweight vector search as Render, install requirements-render.txt in your Python environment and set VECTOR_MODE=precomputed in .env. Keep your working model ID, provider keys and namespace. No reindex or database migration is required. Keep frontend/.env.local pointed at the local API while testing. Existing hosted settings stay unchanged until you deploy.

## Acceptance checks

- Open the sample roadmap. Select Personalize, upload a text PDF and review the name, grades, experience, skills, projects and certifications. Edit fields before creating a plan. PDFs need a text layer, at most 35 pages and at most 5 MB. Scans need OCR first. Skill detection can miss unfamiliar terms or include false matches.
- Try the advisor from the sample and a personal plan. With Groq configured, try a question outside the selected career such as “How do I solve a quadratic equation?” Then try “Tell me a joke”. Check the reply label. If Groq is offline, Demo provides built-in prompts and local document excerpts only.
- AI planning, AI answers and including résumé details in advisor chat have separate controls. The advisor receives recent messages and roadmap content, which can include personalized details. Clear the chat before changing sensitive context. Use Settings to turn on optional 24-hour caching.
- Mark tasks, add notes, reload, export a calendar, search a document and switch plans. Existing personal plans retain their original tasks and references. Select Edit as new plan to generate a fresh version.
- Run the verification commands in README.md before deploying. To check your own configured providers, run python -m backend.doctor --live. This can consume provider quota.

## Motion and streaming edition

Merge both backend and frontend. For separate releases, deploy the backend first. The original JSON routes remain available. The new client also supports older servers that return 404 or 405 for streaming requests, but those responses arrive in one batch. No new keys, packages or indexing steps are required.

Roadmap creation follows four LangGraph nodes. A short visual delay keeps fast Demo runs legible. The ready screen appears only after the client receives a completed plan. Cancel stops the client from opening or saving the plan. A provider request already in progress may still run.

The advisor reads newline-delimited JSON from FastAPI. Groq text is delivered incrementally and the UI paces bursts of text. Demo answers are composed locally by the backend and revealed progressively. An intermediary that buffers responses can delay the first words. Scroll up to pause following and use Latest to resume. Stop keeps visible partial text locally. If optional caching is on, the server may already have saved a complete reply before playback stops.

The interface respects the device's reduced motion preference. With the frontend running locally and Playwright Chromium installed, run python tests/browser_motion.py for simulated long replies, scrolling, cancellation and reduced motion. Run python tests/browser_smoke.py with the local API running and without provider credentials to exercise the actual Demo workflows.
