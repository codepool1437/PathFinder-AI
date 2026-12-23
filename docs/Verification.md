# Verification record

Tested in a Linux workspace on Python 3.12 and Node 24. The Windows command file is provided for convenience and was not executed on Windows.

- 14 backend tests passed with no live keys, including all 14 guided tracks, normalization, schedule changes, validation, PDF handling, provider failure, fallback, separate requests and opt-in behavior.
- Mocked provider checks cover Groq structured planning, résumé parsing and chat, retrieved context injection and Redis REST commands. They do not prove live provider access.
- The TypeScript check and Vite production build passed.
- Chromium tested the built client against local FastAPI at 1440 and 375 pixels. The smoke flow used a generated PDF, a custom plan, task and note persistence across reload, a calendar with four events, skills view, document upload and search, advisor context and interview prompts, settings, plan switching and deletion.
- No deployed URL, hosted database, live model generation, vector ingestion or live Redis connection was tested. Optional vector packages are separate from the verified base install. Run backend.doctor with your keys before deployment.
