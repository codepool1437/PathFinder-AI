"""One graph per process. No shared profile or checkpoint state."""

import math
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, StringConstraints

from . import config, providers
from .catalog import KNOWN, LABS, ROLES, detect, match, unique

Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=75)
]


class Profile(BaseModel):
    role: Short
    skills: list[Short] = Field(default_factory=list, max_length=80)
    background: str = Field(default="", max_length=1500)
    jd: str = Field(default="", max_length=6000)
    hours: int = Field(default=6, ge=1, le=40)
    ai: bool = False
    context: str = Field(default="", max_length=3500)


class Phase(BaseModel):
    title: Short
    tasks: list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=5, max_length=280)
        ]
    ] = Field(min_length=3, max_length=3)


class Draft(BaseModel):
    required: list[Short] = Field(min_length=4, max_length=14)
    phases: list[Phase] = Field(min_length=4, max_length=4)
    summary: str = Field(min_length=10, max_length=450)


class State(TypedDict, total=False):
    profile: Profile
    role: str
    skills: list[str]
    jd: list[str]
    refs: list
    draft: Draft
    warnings: list
    plan: dict


def parse(s):
    p = s["profile"]
    return {
        "role": match(p.role),
        "skills": unique([KNOWN.get(x.casefold(), x) for x in p.skills]),
        "jd": detect(p.jd)[:14],
        "warnings": [],
    }


def retrieval(s):
    if not (s["profile"].ai and config.GROQ and config.PINE):
        return {"refs": []}
    try:
        refs = providers.retrieve(s["profile"].role + " skills learning roadmap")
        return {
            "refs": refs,
            "warnings": [] if refs else ["No matching guides in the vector index."],
        }
    except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
        return {
            "refs": [],
            "warnings": ["Vector search unavailable. Using the supplied profile."],
        }


def advise(s):
    p = s["profile"]
    if not p.ai:
        return {}
    try:
        if not config.GROQ:
            raise ValueError()
        prompt = """Design a realistic curriculum for the requested role based on skills and available hours. Return only JSON with required (array of 4 to 14 concise core skill names), summary (under 400 characters), phases (exactly 4 objects with title under 60 characters and tasks, exactly 3 practical, verifiable task strings each, under 240 characters each). Prioritize gaps from the job description. Include one coherent portfolio project and interview preparation. Use plain text. Do not include links."""
        data = providers.generate(
            prompt, {"candidate": p.model_dump(), "reference": s["refs"]}, True
        )
        return {"draft": Draft.model_validate(data)}
    except Exception:  # noqa: BLE001 - isolate provider and PDF errors at the service boundary
        return {
            "warnings": s["warnings"]
            + [
                "AI planning unavailable. This is a rules-based plan. Check the model, key and quota."
            ]
        }


def build(s):
    p = s["profile"]
    draft = s.get("draft")
    baseline, project, title, url = ROLES.get(
        s["role"],
        (
            "Research|Communication|Project management|Presentation|Writing",
            "a small case study solving a realistic problem in " + p.role,
            "OpenLearn",
            "www.open.edu/openlearn/",
        ),
    )
    if not s["role"] and not draft:
        s["warnings"].append(
            "Custom role. This starter plan uses recognized job keywords and general skills. Enable AI for more specific guidance."
        )
    requirements = draft.required if draft else baseline.split("|")
    required = unique(s["jd"] + [KNOWN.get(k.casefold(), k) for k in requirements])[:22]
    known = {k.lower() for k in s["skills"]}
    gaps = [v for v in required if v.lower() not in known]
    priority = gaps or required
    focus = " and ".join(priority[:2])
    second = ", ".join(priority[2:5]) or focus
    phases = [
        (
            "Build your foundation",
            [
                f"Find a {p.role} posting. Highlight the work that calls for {focus}.",
                f"Complete one guided exercise in {focus}. Save your first attempt.",
                "Recreate the exercise without notes and write down three mistakes.",
            ],
        ),
        (
            "Practice core skills",
            [
                f"Make three small examples using {second}. Compare the results.",
                LABS.get(
                    s["role"],
                    f"Combine {focus} in one exercise with a real input and a measurable outcome.",
                ),
                "Ask a peer to try it. Fix one issue and record the change.",
            ],
        ),
        (
            "Ship a portfolio project",
            [
                f"Scope {project}. Write three acceptance criteria.",
                f"Build the smallest version using {priority[0]}. Check it against all three criteria.",
                "Publish a demo or walkthrough. Document one trade-off and a limitation.",
            ],
        ),
        (
            "Prepare for interviews",
            [
                f"Write two résumé bullets linking your project to {p.role} responsibilities. Use only verified results.",
                f"Record a two-minute explanation of how you used {focus}.",
                "Run a mock interview, revise the weakest answer and tailor one application.",
            ],
        ),
    ]
    if draft:
        phases = [(x.title, x.tasks) for x in draft.phases]
    steps = []
    cursor = 1
    for i, (label, tasks) in enumerate(phases):
        hours = [4 + 2 * len(gaps), 6 + 2 * len(gaps), 18, 8][i]
        count = math.ceil(hours / p.hours)
        steps.append(
            {
                "title": label,
                "tasks": tasks,
                "start": cursor,
                "end": cursor + count - 1,
                "hours": hours,
            }
        )
        cursor += count
    return {
        "plan": {
            "role": p.role,
            "required": required,
            "skills": s["skills"],
            "missing": gaps,
            "keywords": s["jd"],
            "steps": steps,
            "summary": draft.summary
            if draft
            else f"{'Start with' if gaps else 'Demonstrate'} {focus}. Build {project}.",
            "resources": [
                {"title": title, "url": "https://" + url},
                {
                    "title": "Career planning tools",
                    "url": "https://www.careeronestop.org/ExploreCareers/explore-careers.aspx",
                },
            ],
            "mode": "AI" if draft else "Guided",
            "sources": unique([r["source"] for r in s["refs"]]) if draft else [],
            "warnings": s["warnings"],
        }
    }


flow = StateGraph(State)
for name, node in [
    ("profile_parser", parse),
    ("reference_search", retrieval),
    ("career_coach", advise),
    ("curriculum", build),
]:
    flow.add_node(name, node)
flow.add_edge(START, "profile_parser")
flow.add_edge("profile_parser", "reference_search")
flow.add_edge("reference_search", "career_coach")
flow.add_edge("career_coach", "curriculum")
flow.add_edge("curriculum", END)
career_agent = flow.compile()
