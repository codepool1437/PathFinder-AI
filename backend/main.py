import io
import json
import logging
import re
import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader

from . import config, providers
from .advisor import SYSTEM, offline, unrelated
from .catalog import ROLES
from .graph import Profile, Short, career_agent
from .resume import parse_cv

app = FastAPI(title="PathFinder AI", version="2.0")
hits = defaultdict(deque)


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or int(size) > 5_300_000:
            return JSONResponse({"detail": "Use a file under 5 MB."}, 413)
        now = time.monotonic()
        if len(hits) > 5000:
            for key in list(hits):
                if not hits[key] or hits[key][-1] < now - 60:
                    del hits[key]
        q = hits[request.client.host if request.client else "guest"]
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= 30:
            return JSONResponse(
                {"detail": "Please wait one minute and try again."}, 429
            )
        q.append(now)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Workspace"],
)


@app.get("/")
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ai": providers.available(),
        "providers": providers.status(),
        "vectors": bool(config.PINE),
        "history": bool(config.REDIS and config.TOKEN),
        "roles": {name: value[0].split("|") for name, value in ROLES.items()},
    }


@app.post("/api/analyze-profile")
def analyze_profile(profile: Profile):
    return career_agent.invoke({"profile": profile})["plan"]


@app.post("/api/profile/extract")
def extract(file: UploadFile, ai: bool = False):
    data = file.file.read(5242881)
    if len(data) > 5242880:
        raise HTTPException(413, "File exceeds 5 MB.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Choose a valid PDF.")
    try:
        pdf = PdfReader(io.BytesIO(data))
        if pdf.is_encrypted or len(pdf.pages) > 35:
            raise HTTPException(400, "Use an unlocked PDF with up to 35 pages.")
        pages = [(page.extract_text() or "")[:7000] for page in pdf.pages]
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
        raise HTTPException(400, "Could not read this PDF. Try exporting it again.")
    text = "\n".join(pages).strip()[:75000]
    if not text:
        raise HTTPException(
            400, "No text layer found. Try a text PDF or enter skills manually."
        )
    result = parse_cv(text, ai)
    if not ai:
        result["text"] = text
    return result


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    profile_context: str = Field(default="", max_length=11000)
    role: Short
    gaps: list[Short] = Field(max_length=25)
    next_task: str = Field(max_length=600)
    context: str = Field(default="", max_length=3500)
    history: list[Message] = Field(default_factory=list, max_length=20)
    ai: bool = False


def workspace(value):
    return value if value and re.fullmatch("[a-f0-9-]{36}", value) else None


@app.post("/api/chat")
def chat(q: Question, x_workspace: str | None = Header(None)):
    mode = "Demo"
    result = offline(q)
    if q.ai and providers.available() and not unrelated(q.message):
        try:
            result = providers.generate(
                SYSTEM,
                chat_payload(q),
            )[:6000]
            mode = "AI"
        except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
            logging.getLogger(__name__).warning("Chat fell back to demo mode")
    return finish_chat(q, x_workspace, result, mode)


def chat_payload(q):
    history = [m.model_dump() for m in q.history]
    return {
        **q.model_dump(),
        "history": [{**m, "content": m["content"][:1400]} for m in history[-10:]],
        "message": q.message.strip(),
    }


def finish_chat(q, x_workspace, result, mode):
    history = [m.model_dump() for m in q.history]
    saved = False
    if workspace(x_workspace):
        try:
            saved = (
                providers.cache(
                    x_workspace,
                    history
                    + [
                        {"role": "user", "content": q.message},
                        {"role": "assistant", "content": result},
                    ],
                )
                == "OK"
            )
        except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
            logging.getLogger(__name__).warning("Remote cache unavailable")
    return {
        "response": result,
        "redirected": unrelated(q.message),
        "mode": mode,
        "saved": saved,
        "fallback": q.ai and mode != "AI" and not unrelated(q.message),
    }


@app.get("/api/chat/history")
def read_history(x_workspace: str = Header()):
    if not workspace(x_workspace):
        raise HTTPException(400, "Invalid workspace.")
    try:
        return {"messages": providers.cache(x_workspace) or []}
    except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
        raise HTTPException(503, "History unavailable.")


@app.delete("/api/chat/history")
def delete_history(x_workspace: str = Header()):
    if not workspace(x_workspace):
        raise HTTPException(400, "Invalid workspace.")
    try:
        providers.cache(x_workspace, delete=True)
    except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
        raise HTTPException(503, "Could not clear remote history.")
    return {"status": "ok"}


def record(**fields):
    return json.dumps(fields, ensure_ascii=False) + "\n"


def stream(events):
    return StreamingResponse(
        events,
        media_type="application/x-ndjson",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store, no-transform"},
    )


@app.post("/api/analyze-profile/stream")
def roadmap_stream(profile: Profile):
    def events():
        try:
            for part in career_agent.stream(
                {"profile": profile}, stream_mode="updates"
            ):
                for node, update in part.items():
                    yield record(stage=node)
                    if node == "curriculum":
                        yield record(done=update["plan"])
        except Exception:  # noqa: BLE001 - mask provider errors
            yield record(error="Could not finish this roadmap. Please try again.")

    return stream(events())


@app.post("/api/chat/stream")
def chat_stream(q: Question, x_workspace: str | None = Header(None)):
    def events():
        answer = ""
        if q.ai and providers.available() and not unrelated(q.message):
            try:
                for text in providers.stream_answer(SYSTEM, chat_payload(q)):
                    part = text[: 6000 - len(answer)]
                    answer += part
                    yield record(delta=part)
                    if len(answer) >= 6000:
                        break
            except Exception:  # noqa: BLE001 - allow fallback only before a response begins
                if answer.strip():
                    yield record(
                        error="The connection stopped mid-answer. Send the question again to retry."
                    )
                    return
                logging.getLogger(__name__).warning("Streaming unavailable, using Demo")
        mode = "AI" if answer.strip() else "Demo"
        if mode == "Demo":
            answer = offline(q)
            yield record(delta=answer)
        yield record(done=finish_chat(q, x_workspace, answer, mode))

    return stream(events())
