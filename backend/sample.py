"""Regenerate the keyless UI fixture after curriculum edits."""

import json

from .catalog import ROLES
from .config import ROOT
from .graph import Profile, career_agent

if __name__ == "__main__":
    p = Profile(
        role="Frontend Developer",
        skills=["HTML", "CSS", "JavaScript", "Git", "React", "REST APIs"],
        hours=8,
    )
    data = {
        "roles": {name: value[0].split("|") for name, value in ROLES.items()},
        "profile": p.model_dump(),
        "plan": career_agent.invoke({"profile": p})["plan"],
    }
    (ROOT / "frontend/src/sample.json").write_text(
        json.dumps(data, indent=2), encoding="utf8"
    )
