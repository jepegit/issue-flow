"""Per-step overrides: guidance level, and Claude Code's model and effort.

``[issueflow.step_profiles]`` in ``.issueflows/config.toml`` maps a skill to a
guidance level, or to a table when the step should also pick a model or effort::

    [issueflow.step_profiles]
    iflow_close = "lean"
    iflow_build = { guidance = "guided", model = "opus", effort = "high" }

``model`` and ``effort`` become Claude Code skill frontmatter. Other editors have
no such setting, so nothing is rendered for them.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from issue_flow.modes import ALLOWED_GUIDANCE, normalize_guidance
from issue_flow.templating import (
    COMMAND_NAMES,
    OPTIONAL_SKILL_DIRS,
    SKILL_DIRS,
    rename_stem,
)

ALLOWED_EFFORT = frozenset({"low", "medium", "high", "xhigh", "max"})
# Values before guidance levels existed. They only chose a sentence of advice, so
# they are ignored, and ``issue-flow update`` removes them.
RETIRED_PROFILES = frozenset({"economy", "reasoning"})

# The behaviour skills and the vendored optional skills take no profile.
LIFECYCLE_SKILL_STEMS: frozenset[str] = frozenset(
    stem
    for stem in SKILL_DIRS
    if stem not in {"caveman", "grill_me"} and stem not in OPTIONAL_SKILL_DIRS
)

_COMMAND_TO_SKILL: dict[str, str] = {
    "iflow": "iflow_iflow",
    **{name: name.replace("-", "_") for name in COMMAND_NAMES if name != "iflow"},
}
_SKILL_FILE_RE = re.compile(r"skills/([^/]+)/[^/]+\.md\.j2")
_COMMAND_FILE_RE = re.compile(r"commands/(.+)\.md\.j2")


@dataclass(frozen=True)
class StepProfile:
    """What one step overrides; ``None`` keeps the project's or editor's setting."""

    guidance: str | None = None
    model: str | None = None
    effort: str | None = None


def _parse_profile(stem: str, value: Any, path: Path) -> StepProfile:
    where = f"[issueflow.step_profiles].{stem} in {path}"
    fields = value if isinstance(value, dict) else {"guidance": value}
    unknown = set(fields) - {"guidance", "model", "effort"}
    if unknown:
        raise ValueError(f"Unknown keys {sorted(unknown)} for {where}")
    guidance = fields.get("guidance")
    if guidance is not None and normalize_guidance(str(guidance)) is None:
        raise ValueError(
            f"Invalid guidance {guidance!r} for {where}; "
            f"use one of {sorted(ALLOWED_GUIDANCE)}"
        )
    effort = fields.get("effort")
    if effort is not None and effort not in ALLOWED_EFFORT:
        raise ValueError(
            f"Invalid effort {effort!r} for {where}; use one of {sorted(ALLOWED_EFFORT)}"
        )
    model = fields.get("model")
    if model is not None and not re.fullmatch(r"[\w.\[\]:/@-]+", str(model)):
        raise ValueError(f"Invalid model {model!r} for {where}")
    return StepProfile(
        guidance=normalize_guidance(str(guidance)) if guidance is not None else None,
        model=model,
        effort=effort,
    )


def resolve_all(cfg_path: Path) -> dict[str, StepProfile]:
    """The configured step profiles, by skill stem (empty when none are set)."""
    path = Path(cfg_path)
    if not path.is_file():
        return {}
    section = tomllib.loads(path.read_text(encoding="utf-8")).get("issueflow")
    raw = section.get("step_profiles") if isinstance(section, dict) else None
    if not isinstance(raw, dict):
        return {}
    profiles: dict[str, StepProfile] = {}
    for raw_stem, value in raw.items():
        if isinstance(value, str) and value.strip().lower() in RETIRED_PROFILES:
            continue
        stem = rename_stem(str(raw_stem))
        if stem not in LIFECYCLE_SKILL_STEMS:
            raise ValueError(
                f"Unknown skill stem {stem!r} in [issueflow.step_profiles] ({path})"
            )
        profiles[stem] = _parse_profile(stem, value, path)
    return profiles


def skill_stem_for_template(template_name: str) -> str | None:
    """Lifecycle skill a template belongs to (mode files included), if any."""
    skill = _SKILL_FILE_RE.fullmatch(template_name)
    command = _COMMAND_FILE_RE.fullmatch(template_name)
    if skill:
        stem = skill.group(1)
    elif command:
        stem = _COMMAND_TO_SKILL.get(command.group(1))
    else:
        return None
    return stem if stem in LIFECYCLE_SKILL_STEMS else None


def enrich_render_context(
    context: dict[str, object], template_name: str
) -> dict[str, object]:
    """Copy ``context`` with the step's own guidance and Claude Code frontmatter."""
    render_context = dict(context)
    profiles = context.get("step_profiles")
    stem = skill_stem_for_template(template_name)
    profile = profiles.get(stem) if isinstance(profiles, dict) else None
    if profile is None:
        return render_context
    if profile.guidance is not None:
        render_context["guidance"] = profile.guidance
    if context.get("editor") == "claude":
        render_context["skill_frontmatter"] = {
            key: value
            for key, value in (("model", profile.model), ("effort", profile.effort))
            if value is not None
        }
    return render_context
