"""Preserve evidence from sectioned, text-based CVs even without a model."""

import re

from . import providers
from .catalog import detect, unique
from .state import ParsedCVInfo

HEADINGS = {
    "education": "education|academics|academic qualifications|academic background|educational qualifications",
    "experience": "work experience|experience|employment history|professional experience|internships?|work history",
    "projects": "projects|relevant projects|personal projects|academic projects|selected projects|project experience",
    "certifications": "certifications?|certificates?|licenses and certifications|awards and certifications",
    "skills": "technical skills|skills|core competencies|technologies|key skills|skills and tools",
    "goals": "objective|career objective|career goals",
    "summary": "summary|professional summary|profile|about me",
    "other": "awards|achievements|activities|interests|languages spoken|positions of responsibility|extracurricular activities|publications|hobbies|leadership",
}


def sections(text):
    active = "header"
    rows = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        label = re.sub(r"\s+", " ", line.rstrip(":").strip().casefold())
        found = next((k for k, v in HEADINGS.items() if re.fullmatch(v, label)), None)
        if found:
            active = found
        else:
            rows.setdefault(active, []).append(line)
    return {k: "\n".join(v) for k, v in rows.items()}


def compact(t):
    return re.sub(r"(?<!\n)\n(?![•●▪]|[^\n]{1,110}\s\|)", " ", t.strip())


def parse_cv(text, ai):
    text = re.sub(r"\bA WS\b", "AWS", text)
    blocks = sections(text)
    header = blocks.get("header", "").splitlines()
    first = header[0] if header else ""
    name = (
        first
        if 1 < len(first.split()) <= 6
        and len(first) < 51
        and not re.search(r"[0-9@/:|]|resume|curriculum|[.!?]$", first, re.IGNORECASE)
        else ""
    )
    summary = blocks.get("summary", "")
    role = (
        re.split(r"[|(\n]", summary)[0].strip()[:75]
        if re.search(r"\bstudent\b", summary[:70], re.IGNORECASE)
        else ""
    )
    model = ParsedCVInfo()
    mode = "Demo"
    if ai and providers.available():
        try:
            stripped = re.sub(r"\S+@\S+|https?://\S+|\+?\d[\d ()-]{8,}\d", " ", text)
            raw = providers.generate(
                "Extract only stated facts. Return JSON string fields name, current_role, education (include grades and dates), skills (comma-separated), experience, projects (titles and results), certifications, goals, industries. Leave missing fields empty. No inferred goals or contact details.",
                {"cv": stripped[:15000]},
                True,
                validate=ParsedCVInfo.model_validate,
            )
            model = ParsedCVInfo.model_validate(raw)
            if model.skills:
                mode = "AI"
        except Exception:  # noqa: BLE001 - provider errors fall back to local processing
            model = ParsedCVInfo()
    values = model.model_dump()
    values["name"] = model.name or name
    values["current_role"] = model.current_role or role
    for k in ["education", "experience", "projects", "certifications", "goals"]:
        if blocks.get(k):
            values[k] = compact(blocks[k])
    source = (
        " ".join(
            blocks.get(k, "")
            for k in ["skills", "projects", "experience", "certifications", "education"]
        ).strip()
        or text
    )
    source = re.sub(r"\s+", " ", source)
    tools = detect(source)
    # Plain text may contain "go to", "sales records" or unrelated prose.
    if "Go" in tools and not re.search(r"\b(?:Golang|Go\s*[,|/])", source):
        tools.remove("Go")
    skills = unique(
        [x for x in re.split("[,;\n]", model.skills) if 0 < len(x.strip()) <= 75]
        + tools
    )
    values["skills"] = ", ".join(skills[:100])
    return {
        "mode": mode,
        "extracted_data": values,
        "sections": list(blocks),
        "limited": len(skills) > 100,
    }
