# AI fallback update

Extract the archive separately and merge backend, frontend/src, tests, README.md, UPDATE.md and .env.example into the existing repository. Keep the original .env, .git and frontend/.env.local files. Restart FastAPI after editing .env. No package changes or reindexing are needed.

## Verify locally

From the repository root in the activated virtual environment, run these commands.

~~~powershell
python -m backend.doctor
python -m unittest discover -s tests
npm --prefix frontend run build
python -m backend.doctor --live --ai-only --stream
~~~

The last command sends two small synthetic requests per configured provider and uses quota. Each JSON and streaming check is isolated. Look for six OK results when all three keys are configured. If a provider reports 429, retry after its quota resets. For 401 or 403, verify project access and credentials. For 404, check the model ID. Never paste keys into issues or screenshots.

## Routing and costs

- Groq is first. Keep your existing GROQ_API_KEY and GROQ_MODEL.
- Gemini uses GEMINI_API_KEY and defaults to gemini-3.1-flash-lite. Keep your project on the eligible Free Tier for unpaid use. Check the project billing tier in Google AI Studio. Groq billing also depends on your account.
- OpenRouter uses OPENROUTER_API_KEY and accepts only openrouter/free. The client also requests zero prompt and completion prices. Paid model IDs disable this provider. Free availability varies. No paid web tools are requested.
- AI_PROVIDER_ORDER defaults to groq,gemini,openrouter. Omit a provider to disable it. For example, set it to groq,openrouter to exclude Gemini. No secrets belong in frontend variables.
- AI input may be sent to multiple providers during failover, including third parties selected by OpenRouter. Use synthetic documents for testing. Avoid sensitive data. Disable AI for both planning and chat to use only built-in tools.
- Timeouts, rate limits and upstream errors trigger fallback. A failed model's invalid JSON or incompatible schema triggers another attempt for that request. Temporary cooldowns are in process memory and honor Retry-After. Settings shows the current instance's last known configuration and cooldown status on refresh. This is not a live key test.
- Once chat text appears, a disconnect stops that answer. Retry to get a new answer. When no provider can begin a reply, the app uses Demo prompts.
- To test only backups locally, temporarily set AI_PROVIDER_ORDER=gemini,openrouter and restart the backend. Restore the desired order afterward.

## Existing Render and Vercel deployments

Add GEMINI_API_KEY and OPENROUTER_API_KEY as secrets in the Render web service Environment. Existing settings can remain. Model and order variables are optional. Local .env changes do not sync to Render. Deploy the updated backend and frontend, then refresh Settings. No Vercel secret changes are needed.

# Installing the PathFinder update

Extract this archive into a new folder. For a local project with an existing Git history, merge the contents into the project root on a new branch. Replace matching application files. Keep your .git, .env, frontend/.env.local, original documents, data folder and existing virtual environment. No secrets, personal résumé or source reference PDFs are included.

Run Start-Windows.cmd from the project root or use the README commands. For the same lightweight vector search as Render, install requirements-render.txt in your Python environment and set VECTOR_MODE=precomputed in .env. Keep your working model ID, provider keys and namespace. No reindex or database migration is required. Keep frontend/.env.local pointed at the local API while testing. Existing hosted settings stay unchanged until you deploy.

## Acceptance checks

- Open the sample roadmap. Select Personalize, upload a text PDF and review the name, grades, experience, skills, projects and certifications. Edit fields before creating a plan. PDFs need a text layer, at most 35 pages and at most 5 MB. Scans need OCR first. Skill detection can miss unfamiliar terms or include false matches.
- Try the advisor from the sample and a personal plan. With an AI provider configured, try a question outside the selected career such as “How do I solve a quadratic equation?” Then try “Tell me a joke”. Check the reply label. If all providers are offline, Demo provides built-in prompts and local document excerpts only.
- AI planning, AI answers and including résumé details in advisor chat have separate controls. The advisor receives recent messages and roadmap content, which can include personalized details. Clear the chat before changing sensitive context. Use Settings to turn on optional 24-hour caching.
- Mark tasks, add notes, reload, export a calendar, search a document and switch plans. Existing personal plans retain their original tasks and references. Select Edit as new plan to generate a fresh version.
- Run the verification commands in README.md before deploying. To check your own configured providers, run python -m backend.doctor --live. This can consume provider quota.

## Motion and streaming edition

Merge both backend and frontend. For separate releases, deploy the backend first. The original JSON routes remain available. The new client also supports older servers that return 404 or 405 for streaming requests, but those responses arrive in one batch. No new keys, packages or indexing steps are required.

Roadmap creation follows four LangGraph nodes. A short visual delay keeps fast Demo runs legible. The ready screen appears only after the client receives a completed plan. Cancel stops the client from opening or saving the plan. A provider request already in progress may still run.

The advisor reads newline-delimited JSON from FastAPI. Provider text is delivered incrementally and the UI paces bursts of text. Demo answers are composed locally by the backend and revealed progressively. An intermediary that buffers responses can delay the first words. Scroll up to pause following and use Latest to resume. Stop keeps visible partial text locally. If optional caching is on, the server may already have saved a complete reply before playback stops.

The interface respects the device's reduced motion preference. With the frontend running locally and Playwright Chromium installed, run python tests/browser_motion.py for simulated long replies, scrolling, cancellation and reduced motion. Run python tests/browser_smoke.py with the local API running and without provider credentials to exercise the actual Demo workflows.
