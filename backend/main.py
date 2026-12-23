import io
import logging
import re
import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader

from . import config, providers
from .catalog import LABS, ROLES, detect, match
from .graph import Profile, Short, career_agent
from .state import ParsedCVInfo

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
        "ai": bool(config.GROQ),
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
    if ai and config.GROQ:
        try:
            raw = providers.generate(
                "Extract only facts from this CV. Return JSON string fields name, current_role, education, skills (comma-separated), experience, goals, industries. Leave absent fields empty.",
                {"cv": text[:12000]},
                True,
            )
            cv = ParsedCVInfo.model_validate(raw)
            if cv.skills.strip():
                return {"mode": "AI", "extracted_data": cv.model_dump()}
        except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
            logging.getLogger(__name__).warning(
                "CV extraction fell back to guided mode"
            )
    return {
        "mode": "Guided",
        "text": text,
        "extracted_data": {"skills": ", ".join(detect(text))},
    }


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class Question(BaseModel):
    message: str = Field(min_length=1, max_length=1200)
    role: Short
    gaps: list[Short] = Field(max_length=25)
    next_task: str = Field(max_length=600)
    context: str = Field(default="", max_length=3500)
    history: list[Message] = Field(default_factory=list, max_length=12)
    ai: bool = False


def workspace(value):
    return value if value and re.fullmatch("[a-f0-9-]{36}", value) else None


def guidance(q):
    skill = ", ".join(q.gaps[:3]) or q.role
    question = q.message.lower()
    if q.context and re.search(r"document|file|pdf|source|guide|according", question):
        return "Matching passage from your library\n\n" + q.context[:850]
    if "interview" in question:
        return f"Try this {q.role} interview question. How did you apply {skill} to a real problem? Explain the constraint, your decision, one alternative and how you checked the outcome. Keep it under two minutes."
    if "project" in question:
        return (
            LABS.get(match(q.role))
            or f"Build a small case study for {q.role}. Start with a problem you can observe, such as reducing wait times at a campus help desk. Use {skill} to prototype a solution. Test it with three people and document what changed."
        )
    if "skill" in question or "gap" in question:
        return (
            (
                "Your first gaps are "
                + skill
                + ". Choose one and work through a small example before looking at a solution."
            )
            if q.gaps
            else "Your listed skills cover this checklist. Test them in a portfolio walkthrough."
        )
    if re.search(r"week|next|start|today|plan|focus|learn", question):
        return f"Your next task for {q.role}\n\n{q.next_task}\n\nSet aside 30 minutes today. Save evidence of the result and check it off on your roadmap."
    return "Guided mode supports next steps, skill gaps, project ideas, interview practice and matching PDF passages. Try “What should I do next?”"


@app.post("/api/chat")
def chat(q: Question, x_workspace: str | None = Header(None)):
    mode = "Guided"
    result = guidance(q)
    history = [m.model_dump() for m in q.history]
    if q.ai and config.GROQ:
        try:
            result = providers.generate(
                "Answer only career questions. Use the roadmap, previous messages and relevant excerpts when useful. Distinguish source evidence from advice. No URLs. Keep it under 180 words.",
                q.model_dump(),
            )[:6000]
            mode = "AI"
        except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
            logging.getLogger(__name__).warning("Chat fell back to guided mode")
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
    return {"response": result, "mode": mode, "saved": saved}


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
