"""Workflow *modes* for issue-flow scaffolding.

A *mode* selects which workflow surfaces (skills / slash commands) `issue-flow
init` scaffolds into a project. Modes are **data-driven**: the built-in set ships
as the packaged ``modes.toml`` and a project may add or override modes in its own
``.issueflows/config.toml`` using the same ``[modes.<id>]`` grammar. The active
mode for a project is persisted in ``.issueflows/config.toml`` under
``[issueflow].mode`` so ``issue-flow update`` honours it; switching mode is an
``issue-flow init --mode <id>`` action.

This mirrors the :mod:`issue_flow.editors` registry pattern: a small frozen
dataclass plus a resolver. The resolver expands the ``all`` sentinel and the
``extends`` / ``add`` / ``remove`` composition keys into concrete, validated sets
of surface stems.

Surface stems come from :mod:`issue_flow.templating` (``SKILL_DIRS`` underscore
stems, ``COMMAND_NAMES`` hyphen stems). A mode may only reference stems that ship
as packaged templates; unknown stems raise :class:`ValueError`.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import tomlkit

from issue_flow.templating import (
    COMMAND_NAMES,
    DEFAULT_SKILL_DIRS,
    PSTACK_NAME_TO_STEM,
    PSTACK_SKILL_NAMES,
    SKILL_DIRS,
    rename_removed_stems,
    rename_stem,
)

DEFAULT_MODE = "standard"

# The guided first-project mode (issue #246). Selecting it explicitly also seeds
# a novice-tuned ``config.toml`` — see :data:`NOVICE_CONFIG` below.
NOVICE_MODE = "novice"

# Skill levels gate complexity-based scaffolding (e.g. quality-tooling docs).
# Ordered low → high. ``advanced`` adds opinionated quality-tooling guidance.
SKILL_LEVELS: tuple[str, ...] = ("basic", "standard", "advanced")
DEFAULT_SKILL_LEVEL = "standard"

# Label-driven flow selection: allowed by default, "yolo" label triggers yolo,
# "ops" label triggers the no-PR / ops close path.
DEFAULT_LABEL_FLOWS = True
DEFAULT_YOLO_LABEL = "yolo"
DEFAULT_OPS_LABEL = "ops"
DEFAULT_PUBLISH_LABEL = "publish"

# Hard wall-clock budget for `gh pr checks --watch` during /iflow-close yolo.
DEFAULT_CHECKS_WATCH_MINUTES = 15

# Step model/execution directives baked into lifecycle skills at render time.
DEFAULT_STEP_DIRECTIVES = True
DEFAULT_MODEL_LABEL_FLOWS = False
DEFAULT_DEEP_MODEL_LABEL = "deep"
DEFAULT_FAST_MODEL_LABEL = "fast"

# Optional managed `.gitattributes` for GitHub Linguist (opt-in; default off).
DEFAULT_LINGUIST_ATTRIBUTES = False

# Vendored pstack skills to scaffold (upstream names, or the "all" sentinel).
# Empty by default: pstack is opt-in and never part of a mode's "all".
DEFAULT_PSTACK_SKILLS: tuple[str, ...] = ()
PSTACK_ALL = "all"

# Skill-behaviour knobs (baked into templates on ``issue-flow update``).
DEFAULT_REMIND_CLEANUP = True
DEFAULT_NOOB = False
DEFAULT_CLEANUP_INCLUDE_GITHUB = False
DEFAULT_CLEANUP_YES_A1 = False
DEFAULT_CLEANUP_YES_A2 = False
DEFAULT_ON_BLEEDING_EDGE = False
DEFAULT_SUGGEST_GRAPHIFY = True
DEFAULT_AUTO_GRAPHIFY_ON_PLAN = False
DEFAULT_GRAPHIFY_GITIGNORED = False
DEFAULT_AUTO_SWITCHBACK = True
DEFAULT_AUTO_REMOVE_WORKTREE = True
DEFAULT_WORKTREE_FIRST = True
# Where issue worktrees go (#328): "" = next to the repo (default).
DEFAULT_WORKTREES_DIR = ""
DEFAULT_WORKTREES_IN_WORKSPACE = True
# Merge gate for hands-off runs. ``test_command`` empty = detect from the project
# files. The ``yolo_max_*`` limits bound what counts as a small change; 0 = no limit.
DEFAULT_TEST_COMMAND = ""
DEFAULT_YOLO_MAX_FILES = 10
DEFAULT_YOLO_MAX_LINES = 400
DEFAULT_PR_MERGE_METHOD = "squash"
ALLOWED_PR_MERGE_METHODS = frozenset({"squash", "merge", "rebase"})
DEFAULT_CYCLE_MAX_ISSUES = 10
DEFAULT_CYCLE_ONFAIL = "stop"
ALLOWED_CYCLE_ONFAIL = frozenset({"stop", "skip"})
#: Merge policy for the non-yolo lane in ``/iflow-run cycle`` / ``/iflow-run auto`` /
#: ``/iflow-run drive`` (issue #386): ``merge`` lands the PR like yolo, ``pr-only``
#: opens the PR and continues (next issue stacks on the branch), ``stop`` halts
#: at the first ``yolo: no`` issue (the pre-#386 behaviour).
DEFAULT_CYCLE_NONYOLO = "merge"
ALLOWED_CYCLE_NONYOLO = frozenset({"merge", "pr-only", "stop"})
DEFAULT_AUTO_ADVERSARIAL_LOOPS = 2
DEFAULT_CONFIRM_VERSION_BUMP = False
DEFAULT_RUFF_AUTOFIX = True
DEFAULT_AUTO_CLOSE = False
DEFAULT_AUTO_CLEANUP = False
DEFAULT_AUTO_PLAN = True
DEFAULT_AUTO_BUILD = True
# Unattended chain skips up-front confirms. Distinct from scaffolding `mode`.
DEFAULT_HANDS_OFF = False
# Prompt posture for Claude Fable 5.2 and similar capable models. Off by
# default; `issue-flow prep fable` sets it and re-renders skills.
DEFAULT_CAPABLE_MODEL = False
DEFAULT_EARLY_PR = False
DEFAULT_FIX_AUTO_NAME = False
DEFAULT_LOCKED = False
DEFAULT_CONFIRM_CHANGELOG_UPDATE = False
DEFAULT_DEFER_CHANGELOG = False

# Essential-tests paradigm (pytest); opt-in, baked into close/build/doctor.
DEFAULT_ESSENTIAL_TESTS = False
DEFAULT_TEST_RUNNER = "pytest"
DEFAULT_ESSENTIAL_MARKER = "essential"
DEFAULT_ESSENTIAL_REVIEW = "close"
ALLOWED_ESSENTIAL_REVIEWS = frozenset({"close", "build", "both", "never"})
ALLOWED_TEST_RUNNERS = frozenset({"pytest"})

# GitHub sync defaults (``.issueflows/`` folder → labels / milestones).
DEFAULT_SYNC_ENABLED = True
DEFAULT_SYNC_LABEL_PREFIX = "status:"
DEFAULT_SYNC_LABELS = True
DEFAULT_SYNC_MILESTONES = False
DEFAULT_SYNC_CLOSE_ON_SOLVED = False
DEFAULT_SYNC_BOOTSTRAP_LABELS = True
DEFAULT_SYNC_MILESTONE_MAP: dict[str, str] = {
    "current": "",
    "parked": "",
    "solved": "",
}

# Knob values seeded alongside the ``novice`` mode (issue #246). Where the
# standard defaults above favour momentum — chaining one lifecycle step into the
# next, deciding bookkeeping without asking — these favour visibility: every step
# is a separate, announced action the user approves. Keys must all be accepted by
# :func:`write_default_config`.
NOVICE_CONFIG: dict[str, object] = {
    "skill_level": "basic",
    # No step chains into the next: pick stops after init, plan stops after
    # Accept, build stops before close.
    "auto_plan": False,
    "auto_build": False,
    "auto_close": False,
    # A stray label should not silently switch a beginner into the hands-off path.
    "label_flows": False,
    "early_pr": False,
    "fix_auto_name": False,
    # Ask before the two bookkeeping writes that are otherwise silent.
    "confirm_version_bump": True,
    "confirm_changelog_update": True,
    "defer_changelog": False,
    "remind_cleanup": True,
    "noob": True,
    # Response-style and planning-interview skills are not even installed in the
    # novice surface; keep the flags off so the rendered rule stays quiet.
    "caveman_default": False,
    "grill_me_default": False,
    "suggest_graphify": False,
}

# Packaged data file holding the built-in modes (sibling of this module).
_MODES_RESOURCE = "modes.toml"
# Per-project config file (relative to the issueflows dir).
_CONFIG_FILE = "config.toml"

# Every packaged skill stem is a valid reference (explicit lists, ``add``); the
# ``"all"`` sentinel expands only to the default surface, so optional stems such
# as the vendored pstack skills need an explicit opt-in.
_SKILL_SET: frozenset[str] = frozenset(SKILL_DIRS)
_DEFAULT_SKILL_SET: frozenset[str] = frozenset(DEFAULT_SKILL_DIRS)
_COMMAND_SET: frozenset[str] = frozenset(COMMAND_NAMES)


@dataclass(frozen=True)
class Mode:
    """A resolved scaffolding mode.

    Attributes:
        id: Stable identifier used by ``--mode`` / ``ISSUEFLOW_MODE`` /
            ``[issueflow].mode``.
        name: Human-readable display name (surfaced to templates as ``mode_name``).
        description: One-line summary.
        skills: Concrete set of skill stems (subset of ``SKILL_DIRS``).
        commands: Concrete set of command stems (subset of ``COMMAND_NAMES``).
    """

    id: str
    name: str
    description: str
    skills: frozenset[str]
    commands: frozenset[str]


def config_path(project_root: Path, issueflows_dir: str) -> Path:
    """Return the path to the project's ``.issueflows/config.toml``."""
    return project_root / issueflows_dir / _CONFIG_FILE


# ---------------------------------------------------------------------------
# Raw table loading (built-in + project overrides)
# ---------------------------------------------------------------------------


def _load_builtin_raw() -> dict[str, dict]:
    """Load the ``[modes.*]`` tables from the packaged ``modes.toml``."""
    ref = resources.files("issue_flow").joinpath(_MODES_RESOURCE)
    data = tomllib.loads(ref.read_text(encoding="utf-8"))
    return dict(data.get("modes", {}))


def _load_project_raw(cfg_path: Path) -> dict[str, dict]:
    """Load any project-defined ``[modes.*]`` tables from ``config.toml``.

    Returns an empty mapping when the file is missing or has no ``[modes]``
    table. Malformed TOML raises (surfaced to the caller as a hard error).
    """
    if not cfg_path.is_file():
        return {}
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    return dict(data.get("modes", {}))


def _merged_raw(cfg_path: Path | None) -> dict[str, dict]:
    """Built-in mode tables overlaid with project-defined ones (project wins)."""
    raw = _load_builtin_raw()
    if cfg_path is not None:
        raw.update(_load_project_raw(cfg_path))
    return raw


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------


def _expand(
    value: object, universe: frozenset[str], all_set: frozenset[str] | None = None
) -> set[str]:
    """Expand a ``skills``/``commands`` value into a concrete set.

    ``"all"`` (or ``None``) expands to ``all_set`` (defaults to the whole
    ``universe``); a list is taken verbatim (validated later against
    ``universe``).
    """
    if value is None or value == "all":
        return set(all_set if all_set is not None else universe)
    if isinstance(value, list):
        return {rename_stem(str(item)) for item in value}
    raise ValueError(f'mode field must be "all" or a list of stems, got {value!r}')


def _route(stems: object, *, removing: bool = False) -> tuple[set[str], set[str]]:
    """Split an ``add``/``remove`` stem list into (skill stems, command stems)."""
    if not stems:
        return set(), set()
    if not isinstance(stems, list):
        raise ValueError(f"'add'/'remove' must be a list of stems, got {stems!r}")
    if removing:
        stems = rename_removed_stems([str(s) for s in stems])
    else:
        stems = [rename_stem(str(s)) for s in stems]
    skills = {str(s) for s in stems if s in _SKILL_SET}
    commands = {str(s) for s in stems if s in _COMMAND_SET}
    unknown = {str(s) for s in stems} - skills - commands
    if unknown:
        raise ValueError(
            f"unknown surface stem(s) {sorted(unknown)}; "
            f"valid skills: {sorted(_SKILL_SET)}; valid commands: {sorted(_COMMAND_SET)}"
        )
    return skills, commands


def _resolve_sets(
    mode_id: str,
    raw: dict[str, dict],
    _seen: tuple[str, ...] = (),
) -> tuple[set[str], set[str]]:
    """Resolve a mode's concrete (skills, commands) sets, following ``extends``."""
    if mode_id in _seen:
        chain = " -> ".join((*_seen, mode_id))
        raise ValueError(f"circular mode 'extends' chain: {chain}")
    if mode_id not in raw:
        known = ", ".join(sorted(raw))
        raise ValueError(f"Unknown mode {mode_id!r}. Choose one of: {known}.")

    table = raw[mode_id]

    base_id = table.get("extends")
    if base_id is not None:
        skills, commands = _resolve_sets(str(base_id), raw, (*_seen, mode_id))
    elif "skills" in table or "commands" in table:
        skills = _expand(table.get("skills"), _SKILL_SET, _DEFAULT_SKILL_SET)
        commands = _expand(table.get("commands"), _COMMAND_SET)
    else:
        # A mode that only lists add/remove starts from the default surface.
        skills, commands = set(_DEFAULT_SKILL_SET), set(_COMMAND_SET)

    # An explicit skills/commands list alongside extends replaces the base.
    if base_id is not None:
        if "skills" in table:
            skills = _expand(table.get("skills"), _SKILL_SET, _DEFAULT_SKILL_SET)
        if "commands" in table:
            commands = _expand(table.get("commands"), _COMMAND_SET)

    add_skills, add_commands = _route(table.get("add"))
    rem_skills, rem_commands = _route(table.get("remove"), removing=True)
    skills = (skills | add_skills) - rem_skills
    commands = (commands | add_commands) - rem_commands

    _validate(mode_id, skills, commands)
    return skills, commands


def _validate(mode_id: str, skills: set[str], commands: set[str]) -> None:
    bad_skills = skills - _SKILL_SET
    if bad_skills:
        raise ValueError(
            f"mode {mode_id!r} references unknown skill stem(s) {sorted(bad_skills)}; "
            f"valid skills: {sorted(_SKILL_SET)}"
        )
    bad_commands = commands - _COMMAND_SET
    if bad_commands:
        raise ValueError(
            f"mode {mode_id!r} references unknown command stem(s) {sorted(bad_commands)}; "
            f"valid commands: {sorted(_COMMAND_SET)}"
        )


def available_modes(cfg_path: Path | None = None) -> list[str]:
    """Return the ids of all modes available (built-in + project overrides)."""
    return sorted(_merged_raw(cfg_path))


def command_mode_membership(cfg_path: Path | None = None) -> dict[str, list[str]]:
    """Map each command stem to the ids of the modes that install it.

    Built-in modes plus any project ``[modes.*]`` overrides at ``cfg_path``.
    ``standard`` is listed first, the rest alphabetically. Used by the workflow
    doc's command table (issue #358); a mode that fails to resolve is skipped.
    """
    raw = _merged_raw(cfg_path)
    order = sorted(raw, key=lambda mode_id: (mode_id != "standard", mode_id))
    membership: dict[str, list[str]] = {command: [] for command in sorted(_COMMAND_SET)}
    for mode_id in order:
        try:
            _skills, commands = _resolve_sets(mode_id, raw)
        except ValueError:
            continue
        for command in sorted(commands):
            membership.setdefault(command, []).append(mode_id)
    return membership


def resolve_mode(
    mode_id: str,
    cfg_path: Path | None = None,
    *,
    pstack_skills: object = None,
) -> Mode:
    """Resolve ``mode_id`` into a concrete :class:`Mode`.

    Merges built-in modes with any project ``[modes.*]`` tables found at
    ``cfg_path`` (project wins on id clash). Raises :class:`ValueError` for an
    unknown mode id or a mode referencing unknown surface stems.

    ``pstack_skills`` opts vendored pstack skills into the resolved surface: a
    list of upstream names or ``"all"``. ``None`` reads the persisted
    ``[issueflow].pstack_skills`` from ``cfg_path`` (callers that also honour
    the ``ISSUEFLOW_PSTACK_SKILLS`` env fallback pass the resolved value in).
    The union happens here so manifests, pruning, ``included_skills``, and the
    canonical snapshot all see the same skill set.
    """
    raw = _merged_raw(cfg_path)
    if mode_id not in raw:
        known = ", ".join(sorted(raw))
        raise ValueError(f"Unknown mode {mode_id!r}. Choose one of: {known}.")
    skills, commands = _resolve_sets(mode_id, raw)
    if pstack_skills is None and cfg_path is not None:
        pstack_skills = read_pstack_skills(cfg_path)
    skills = skills | pstack_stems(pstack_skills)
    table = raw[mode_id]
    return Mode(
        id=mode_id,
        name=str(table.get("name", mode_id)),
        description=str(table.get("description", "")),
        skills=frozenset(skills),
        commands=frozenset(commands),
    )


# ---------------------------------------------------------------------------
# Active-mode persistence (round-trips user content via tomlkit)
# ---------------------------------------------------------------------------


def read_active_mode(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].mode`` value, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("mode")
        if value:
            return str(value)
    return None


def normalize_pstack_skills(value: object) -> list[str]:
    """Normalize a ``pstack_skills`` value into a validated list of upstream names.

    Accepts ``None`` / empty (→ ``[]``), the ``"all"`` sentinel (→ every
    vendored skill), a comma-separated string (env form), or a list of names.
    Names are matched case-insensitively against :data:`PSTACK_SKILL_NAMES`;
    unknown names raise :class:`ValueError` listing the valid ones.
    """
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.lower() == PSTACK_ALL:
            return list(PSTACK_SKILL_NAMES)
        items: list[object] = [part for part in text.split(",")]
    elif isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    else:
        raise ValueError(
            f'pstack_skills must be "all" or a list of skill names, got {value!r}'
        )

    names: list[str] = []
    bad: list[str] = []
    for item in items:
        name = str(item).strip().lower()
        if not name:
            continue
        if name == PSTACK_ALL:
            return list(PSTACK_SKILL_NAMES)
        if name in PSTACK_NAME_TO_STEM:
            if name not in names:
                names.append(name)
        else:
            bad.append(str(item).strip())
    if bad:
        raise ValueError(
            f"unknown pstack skill(s) {sorted(bad)}; valid names: "
            f'{list(PSTACK_SKILL_NAMES)} (or "all")'
        )
    return names


def pstack_stems(value: object) -> set[str]:
    """Map a ``pstack_skills`` value to the skill stems it selects."""
    return {PSTACK_NAME_TO_STEM[name] for name in normalize_pstack_skills(value)}


def pstack_names_for(skills: frozenset[str] | set[str]) -> list[str]:
    """Return the upstream pstack names present in a resolved skill set (upstream order)."""
    return [name for name in PSTACK_SKILL_NAMES if PSTACK_NAME_TO_STEM[name] in skills]


def read_pstack_skills(cfg_path: Path) -> list[str] | None:
    """Return the persisted ``[issueflow].pstack_skills`` selection.

    Returns ``None`` when the file is missing or the key is unset, so callers can
    fall through to the env / default. Raises :class:`ValueError` on unknown
    skill names.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "pstack_skills" in section:
        return normalize_pstack_skills(section.get("pstack_skills"))
    return None


def read_caveman_default(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].caveman_default`` flag.

    Returns ``None`` when the file is missing or the key is unset, so callers can
    distinguish "not configured" (fall through to env / default) from an explicit
    ``false``.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "caveman_default" in section:
        return bool(section.get("caveman_default"))
    return None


def read_grill_me_default(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].grill_me_default`` flag.

    Returns ``None`` when the file is missing or the key is unset, so callers can
    distinguish "not configured" (fall through to env / default) from an explicit
    ``false``.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "grill_me_default" in section:
        return bool(section.get("grill_me_default"))
    return None


def read_label_flows(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].label_flows`` flag.

    Returns ``None`` when the file is missing or the key is unset, so callers can
    distinguish "not configured" (fall through to env / default) from an explicit
    ``false``.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "label_flows" in section:
        return bool(section.get("label_flows"))
    return None


def read_linguist_attributes(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].linguist_attributes`` flag.

    Returns ``None`` when the file is missing or the key is unset, so callers can
    distinguish "not configured" (fall through to env / default) from an explicit
    ``false``.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "linguist_attributes" in section:
        return bool(section.get("linguist_attributes"))
    return None


def read_yolo_label(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].yolo_label`` value, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("yolo_label")
        if value:
            return str(value)
    return None


def read_ops_label(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].ops_label`` value, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("ops_label")
        if value:
            return str(value)
    return None


def read_publish_label(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].publish_label`` value, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("publish_label")
        if value:
            return str(value)
    return None


def read_checks_watch_minutes(cfg_path: Path) -> int | None:
    """Return persisted ``[issueflow].checks_watch_minutes``, or ``None`` if unset.

    Returns the raw integer when present (including non-positive values) so
    callers can clamp. Non-integer values are treated as unset.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if not isinstance(section, dict) or "checks_watch_minutes" not in section:
        return None
    value = section.get("checks_watch_minutes")
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def read_step_directives(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].step_directives`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "step_directives" in section:
        return bool(section.get("step_directives"))
    return None


def read_model_label_flows(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].model_label_flows`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "model_label_flows" in section:
        return bool(section.get("model_label_flows"))
    return None


def read_deep_model_label(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].deep_model_label`` value."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("deep_model_label")
        if value:
            return str(value)
    return None


def read_fast_model_label(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].fast_model_label`` value."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("fast_model_label")
        if value:
            return str(value)
    return None


def normalize_pr_merge_method(value: str | None) -> str | None:
    """Return a canonical merge method, or ``None`` when unset/invalid."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if cleaned in ALLOWED_PR_MERGE_METHODS:
        return cleaned
    return None


def normalize_cycle_onfail(value: str | None) -> str | None:
    """Return a canonical cycle onfail policy, or ``None`` when unset/invalid."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if cleaned in ALLOWED_CYCLE_ONFAIL:
        return cleaned
    return None


def normalize_cycle_nonyolo(value: str | None) -> str | None:
    """Return a canonical non-yolo lane merge policy, or ``None`` if invalid."""
    if value is None:
        return None
    cleaned = str(value).strip().lower().replace("_", "-")
    if cleaned == "pronly":
        cleaned = "pr-only"
    if cleaned in ALLOWED_CYCLE_NONYOLO:
        return cleaned
    return None


def normalize_essential_review(value: str | None) -> str | None:
    """Return a canonical essential-review timing, or ``None`` when unset/invalid."""
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if cleaned in ALLOWED_ESSENTIAL_REVIEWS:
        return cleaned
    return None


def normalize_test_runner(value: str | None) -> str | None:
    """Return a canonical test-runner id, or ``None`` when unset/empty.

    Unknown runners are returned lowercased (skills treat non-``pytest`` as
    unsupported) so a persisted value round-trips instead of falling back.
    """
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    return cleaned or None


def read_noob(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].noob`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "noob" in section:
        return bool(section.get("noob"))
    return None


def read_remind_cleanup(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].remind_cleanup`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "remind_cleanup" in section:
        return bool(section.get("remind_cleanup"))
    return None


def read_cleanup_include_github(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].cleanup_include_github`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "cleanup_include_github" in section:
        return bool(section.get("cleanup_include_github"))
    return None


def read_cleanup_yes_a1(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].cleanup_yes_a1`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "cleanup_yes_a1" in section:
        return bool(section.get("cleanup_yes_a1"))
    return None


def read_cleanup_yes_a2(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].cleanup_yes_a2`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "cleanup_yes_a2" in section:
        return bool(section.get("cleanup_yes_a2"))
    return None


def read_on_bleeding_edge(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].on_bleeding_edge`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "on_bleeding_edge" in section:
        return bool(section.get("on_bleeding_edge"))
    return None


def read_suggest_graphify(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].suggest_graphify`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "suggest_graphify" in section:
        return bool(section.get("suggest_graphify"))
    return None


def read_auto_graphify_on_plan(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_graphify_on_plan`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_graphify_on_plan" in section:
        return bool(section.get("auto_graphify_on_plan"))
    return None


def read_graphify_gitignored(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].graphify_gitignored`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "graphify_gitignored" in section:
        return bool(section.get("graphify_gitignored"))
    return None


def read_auto_switchback(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_switchback`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_switchback" in section:
        return bool(section.get("auto_switchback"))
    return None


def read_auto_remove_worktree(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_remove_worktree`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_remove_worktree" in section:
        return bool(section.get("auto_remove_worktree"))
    return None


def read_worktree_first(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].worktree_first`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "worktree_first" in section:
        return bool(section.get("worktree_first"))
    return None


def read_worktrees_dir(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].worktrees_dir`` (``None`` if unset).

    An explicit empty string is returned as ``""`` so a project can switch off
    a user-global common worktrees folder.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "worktrees_dir" in section:
        value = section.get("worktrees_dir")
        return "" if value is None else str(value).strip()
    return None


def read_worktrees_in_workspace(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].worktrees_in_workspace`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "worktrees_in_workspace" in section:
        return bool(section.get("worktrees_in_workspace"))
    return None


def read_test_command(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].test_command`` (``None`` if unset)."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and section.get("test_command") is not None:
        return str(section["test_command"]).strip()
    return None


def read_yolo_limit(cfg_path: Path, key: str) -> int | None:
    """Return ``yolo_max_files`` / ``yolo_max_lines``, or ``None`` if unset/invalid."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    value = section.get(key) if isinstance(section, dict) else None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def read_pr_merge_method(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].pr_merge_method``, or ``None`` if unset/invalid."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        return normalize_pr_merge_method(
            str(section["pr_merge_method"])
            if "pr_merge_method" in section
            and section.get("pr_merge_method") is not None
            else None
        )
    return None


def read_cycle_max_issues(cfg_path: Path) -> int | None:
    """Return persisted ``[issueflow].cycle_max_issues``, or ``None`` if unset.

    Returns the raw integer when present (including non-positive values) so
    callers can clamp. Non-integer values are treated as unset.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if not isinstance(section, dict) or "cycle_max_issues" not in section:
        return None
    value = section.get("cycle_max_issues")
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def read_cycle_onfail(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].cycle_onfail``, or ``None`` if unset/invalid."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        return normalize_cycle_onfail(
            str(section["cycle_onfail"])
            if "cycle_onfail" in section and section.get("cycle_onfail") is not None
            else None
        )
    return None


def read_cycle_nonyolo(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].cycle_nonyolo``, or ``None`` if unset/invalid."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        return normalize_cycle_nonyolo(
            str(section["cycle_nonyolo"])
            if "cycle_nonyolo" in section and section.get("cycle_nonyolo") is not None
            else None
        )
    return None


def read_auto_adversarial_loops(cfg_path: Path) -> int | None:
    """Return persisted ``[issueflow].auto_adversarial_loops``, or ``None``.

    Returns the raw integer when present (including non-positive values) so
    callers can clamp. Non-integer values are treated as unset.
    """
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if not isinstance(section, dict) or "auto_adversarial_loops" not in section:
        return None
    value = section.get("auto_adversarial_loops")
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def read_confirm_version_bump(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].confirm_version_bump`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "confirm_version_bump" in section:
        return bool(section.get("confirm_version_bump"))
    return None


def read_ruff_autofix(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].ruff_autofix`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "ruff_autofix" in section:
        return bool(section.get("ruff_autofix"))
    return None


def read_auto_close(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_close`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_close" in section:
        return bool(section.get("auto_close"))
    return None


def read_auto_cleanup(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_cleanup`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_cleanup" in section:
        return bool(section.get("auto_cleanup"))
    return None


def read_auto_plan(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_plan`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_plan" in section:
        return bool(section.get("auto_plan"))
    return None


def read_auto_build(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].auto_build`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "auto_build" in section:
        return bool(section.get("auto_build"))
    return None


def read_hands_off(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].hands_off`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "hands_off" in section:
        return bool(section.get("hands_off"))
    return None


def read_capable_model(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].capable_model`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "capable_model" in section:
        return bool(section.get("capable_model"))
    return None


def read_early_pr(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].early_pr`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "early_pr" in section:
        return bool(section.get("early_pr"))
    return None


def read_fix_auto_name(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].fix_auto_name`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "fix_auto_name" in section:
        return bool(section.get("fix_auto_name"))
    return None


def read_locked(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].locked`` flag (project-only)."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "locked" in section:
        return bool(section.get("locked"))
    return None


def read_confirm_changelog_update(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].confirm_changelog_update`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "confirm_changelog_update" in section:
        return bool(section.get("confirm_changelog_update"))
    return None


def read_defer_changelog(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].defer_changelog`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "defer_changelog" in section:
        return bool(section.get("defer_changelog"))
    return None


def read_essential_tests(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].essential_tests`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "essential_tests" in section:
        return bool(section.get("essential_tests"))
    return None


def read_test_runner(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].test_runner``, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "test_runner" in section:
        return normalize_test_runner(
            str(section["test_runner"])
            if section.get("test_runner") is not None
            else None
        )
    return None


def read_essential_marker(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].essential_marker``, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "essential_marker" in section:
        value = section.get("essential_marker")
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None
    return None


def read_essential_review(cfg_path: Path) -> str | None:
    """Return persisted ``[issueflow].essential_review``, or ``None`` if unset/invalid."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "essential_review" in section:
        return normalize_essential_review(
            str(section["essential_review"])
            if section.get("essential_review") is not None
            else None
        )
    return None


def read_sync_settings(cfg_path: Path) -> dict[str, object] | None:
    """Return ``[issueflow.sync]`` from ``config.toml``, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if not isinstance(section, dict):
        return None
    raw = section.get("sync")
    if not isinstance(raw, dict):
        return None
    return dict(raw)


def read_skill_level(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].skill_level`` value, or ``None`` if unset."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("skill_level")
        if value:
            return str(value)
    return None


def read_canonical_format(cfg_path: Path) -> bool | None:
    """Return the persisted ``[issueflow].canonical_format`` flag."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict) and "canonical_format" in section:
        return bool(section.get("canonical_format"))
    return None


def read_persisted_editor(cfg_path: Path) -> str | None:
    """Return the persisted ``[issueflow].editor`` value."""
    if not cfg_path.is_file():
        return None
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    section = data.get("issueflow")
    if isinstance(section, dict):
        value = section.get("editor")
        if value:
            return str(value)
    return None


def write_active_mode(cfg_path: Path, mode_id: str) -> None:
    """Persist ``[issueflow].mode = mode_id`` while preserving other content.

    Creates ``config.toml`` (and parent dirs) when missing; otherwise updates
    only the ``[issueflow].mode`` key, leaving user comments, ``[modes.*]``
    tables, and formatting intact.
    """
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.is_file():
        doc = tomlkit.parse(cfg_path.read_text(encoding="utf-8"))
    else:
        doc = tomlkit.document()
        doc.add(
            tomlkit.comment(
                "issue-flow project config. 'mode' is managed by 'issue-flow init'."
            )
        )

    section = doc.get("issueflow")
    if not isinstance(section, dict):
        section = tomlkit.table()
        doc["issueflow"] = section
    section["mode"] = mode_id

    cfg_path.write_text(tomlkit.dumps(doc), encoding="utf-8")


def write_skill_level(cfg_path: Path, skill_level: str) -> None:
    """Persist ``[issueflow].skill_level`` while preserving other content.

    Creates ``config.toml`` (and parent dirs) when missing; otherwise updates
    only the ``[issueflow].skill_level`` key, leaving user comments and
    formatting intact.
    """
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.is_file():
        doc = tomlkit.parse(cfg_path.read_text(encoding="utf-8"))
    else:
        doc = tomlkit.document()
        doc.add(
            tomlkit.comment(
                "issue-flow project config. 'mode' is managed by 'issue-flow init'."
            )
        )

    section = doc.get("issueflow")
    if not isinstance(section, dict):
        section = tomlkit.table()
        doc["issueflow"] = section
    section["skill_level"] = skill_level

    cfg_path.write_text(tomlkit.dumps(doc), encoding="utf-8")


def write_canonical_format(cfg_path: Path, enabled: bool) -> None:
    """Persist ``[issueflow].canonical_format`` while preserving other content."""
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.is_file():
        doc = tomlkit.parse(cfg_path.read_text(encoding="utf-8"))
    else:
        doc = tomlkit.document()

    section = doc.get("issueflow")
    if not isinstance(section, dict):
        section = tomlkit.table()
        doc["issueflow"] = section
    section["canonical_format"] = enabled
    cfg_path.write_text(tomlkit.dumps(doc), encoding="utf-8")


def write_persisted_editor(cfg_path: Path, editor_id: str) -> None:
    """Persist ``[issueflow].editor`` while preserving other content."""
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.is_file():
        doc = tomlkit.parse(cfg_path.read_text(encoding="utf-8"))
    else:
        doc = tomlkit.document()

    section = doc.get("issueflow")
    if not isinstance(section, dict):
        section = tomlkit.table()
        doc["issueflow"] = section
    section["editor"] = editor_id
    cfg_path.write_text(tomlkit.dumps(doc), encoding="utf-8")


def write_default_config(
    cfg_path: Path,
    *,
    mode: str,
    skill_level: str,
    caveman_default: bool,
    grill_me_default: bool,
    label_flows: bool = DEFAULT_LABEL_FLOWS,
    yolo_label: str = DEFAULT_YOLO_LABEL,
    ops_label: str = DEFAULT_OPS_LABEL,
    publish_label: str = DEFAULT_PUBLISH_LABEL,
    checks_watch_minutes: int = DEFAULT_CHECKS_WATCH_MINUTES,
    step_directives: bool = DEFAULT_STEP_DIRECTIVES,
    model_label_flows: bool = DEFAULT_MODEL_LABEL_FLOWS,
    deep_model_label: str = DEFAULT_DEEP_MODEL_LABEL,
    fast_model_label: str = DEFAULT_FAST_MODEL_LABEL,
    linguist_attributes: bool = DEFAULT_LINGUIST_ATTRIBUTES,
    remind_cleanup: bool = DEFAULT_REMIND_CLEANUP,
    noob: bool = DEFAULT_NOOB,
    cleanup_include_github: bool = DEFAULT_CLEANUP_INCLUDE_GITHUB,
    cleanup_yes_a1: bool = DEFAULT_CLEANUP_YES_A1,
    cleanup_yes_a2: bool = DEFAULT_CLEANUP_YES_A2,
    on_bleeding_edge: bool = DEFAULT_ON_BLEEDING_EDGE,
    suggest_graphify: bool = DEFAULT_SUGGEST_GRAPHIFY,
    auto_graphify_on_plan: bool = DEFAULT_AUTO_GRAPHIFY_ON_PLAN,
    graphify_gitignored: bool = DEFAULT_GRAPHIFY_GITIGNORED,
    auto_switchback: bool = DEFAULT_AUTO_SWITCHBACK,
    auto_remove_worktree: bool = DEFAULT_AUTO_REMOVE_WORKTREE,
    worktree_first: bool = DEFAULT_WORKTREE_FIRST,
    pr_merge_method: str = DEFAULT_PR_MERGE_METHOD,
    cycle_max_issues: int = DEFAULT_CYCLE_MAX_ISSUES,
    cycle_onfail: str = DEFAULT_CYCLE_ONFAIL,
    cycle_nonyolo: str = DEFAULT_CYCLE_NONYOLO,
    auto_adversarial_loops: int = DEFAULT_AUTO_ADVERSARIAL_LOOPS,
    confirm_version_bump: bool = DEFAULT_CONFIRM_VERSION_BUMP,
    ruff_autofix: bool = DEFAULT_RUFF_AUTOFIX,
    auto_close: bool = DEFAULT_AUTO_CLOSE,
    auto_cleanup: bool = DEFAULT_AUTO_CLEANUP,
    auto_plan: bool = DEFAULT_AUTO_PLAN,
    auto_build: bool = DEFAULT_AUTO_BUILD,
    hands_off: bool = DEFAULT_HANDS_OFF,
    capable_model: bool = DEFAULT_CAPABLE_MODEL,
    early_pr: bool = DEFAULT_EARLY_PR,
    fix_auto_name: bool = DEFAULT_FIX_AUTO_NAME,
    locked: bool = DEFAULT_LOCKED,
    confirm_changelog_update: bool = DEFAULT_CONFIRM_CHANGELOG_UPDATE,
    defer_changelog: bool = DEFAULT_DEFER_CHANGELOG,
    essential_tests: bool = DEFAULT_ESSENTIAL_TESTS,
    test_runner: str = DEFAULT_TEST_RUNNER,
    essential_marker: str = DEFAULT_ESSENTIAL_MARKER,
    essential_review: str = DEFAULT_ESSENTIAL_REVIEW,
    pstack_skills: object = DEFAULT_PSTACK_SKILLS,
    overwrite: bool = False,
    worktrees_dir: str = DEFAULT_WORKTREES_DIR,
    worktrees_in_workspace: bool = DEFAULT_WORKTREES_IN_WORKSPACE,
    test_command: str = DEFAULT_TEST_COMMAND,
    yolo_max_files: int = DEFAULT_YOLO_MAX_FILES,
    yolo_max_lines: int = DEFAULT_YOLO_MAX_LINES,
) -> bool:
    """Create (or, with ``overwrite``, refresh) the project's ``config.toml``.

    Writes the ``[issueflow]`` keys issue-flow reads from ``config.toml`` using
    the supplied values. Other ``ISSUEFLOW_*`` settings are env-only and are
    deliberately not written here.

    Behaviour:

    - File missing → create it with a commented ``[issueflow]`` table.
    - File present and ``overwrite`` is ``False`` → write nothing, return ``False``.
    - File present and ``overwrite`` is ``True`` → upsert the keys via tomlkit,
      leaving user comments, ``[modes.*]`` / ``[issueflow.step_profiles]``
      tables, and formatting intact.

    Returns ``True`` when the file was written, ``False`` when it already existed
    and ``overwrite`` was not set.
    """
    existed = cfg_path.is_file()
    if existed and not overwrite:
        return False

    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if existed:
        doc = tomlkit.parse(cfg_path.read_text(encoding="utf-8"))
        section = doc.get("issueflow")
        if not isinstance(section, dict):
            section = tomlkit.table()
            doc["issueflow"] = section
        section["mode"] = mode
        section["skill_level"] = skill_level
        section["caveman_default"] = caveman_default
        section["grill_me_default"] = grill_me_default
        section["label_flows"] = label_flows
        section["yolo_label"] = yolo_label
        section["ops_label"] = ops_label
        section["publish_label"] = publish_label
        section["checks_watch_minutes"] = checks_watch_minutes
        section["step_directives"] = step_directives
        section["model_label_flows"] = model_label_flows
        section["deep_model_label"] = deep_model_label
        section["fast_model_label"] = fast_model_label
        section["linguist_attributes"] = linguist_attributes
        section["remind_cleanup"] = remind_cleanup
        section["noob"] = noob
        section["cleanup_include_github"] = cleanup_include_github
        section["cleanup_yes_a1"] = cleanup_yes_a1
        section["cleanup_yes_a2"] = cleanup_yes_a2
        section["on_bleeding_edge"] = on_bleeding_edge
        section["suggest_graphify"] = suggest_graphify
        section["auto_graphify_on_plan"] = auto_graphify_on_plan
        section["graphify_gitignored"] = graphify_gitignored
        section["auto_switchback"] = auto_switchback
        section["auto_remove_worktree"] = auto_remove_worktree
        section["worktree_first"] = worktree_first
        section["pr_merge_method"] = pr_merge_method
        section["cycle_max_issues"] = cycle_max_issues
        section["cycle_onfail"] = cycle_onfail
        section["cycle_nonyolo"] = cycle_nonyolo
        section["auto_adversarial_loops"] = auto_adversarial_loops
        section["confirm_version_bump"] = confirm_version_bump
        section["ruff_autofix"] = ruff_autofix
        section["auto_close"] = auto_close
        section["auto_cleanup"] = auto_cleanup
        section["auto_plan"] = auto_plan
        section["auto_build"] = auto_build
        section["hands_off"] = hands_off
        section["capable_model"] = capable_model
        section["early_pr"] = early_pr
        section["fix_auto_name"] = fix_auto_name
        section["locked"] = locked
        section["confirm_changelog_update"] = confirm_changelog_update
        section["defer_changelog"] = defer_changelog
        section["essential_tests"] = essential_tests
        section["test_runner"] = test_runner
        section["essential_marker"] = essential_marker
        section["essential_review"] = essential_review
        section["pstack_skills"] = normalize_pstack_skills(pstack_skills)
        section["worktrees_dir"] = worktrees_dir
        section["worktrees_in_workspace"] = worktrees_in_workspace
        section["test_command"] = test_command
        section["yolo_max_files"] = yolo_max_files
        section["yolo_max_lines"] = yolo_max_lines
    else:
        doc = tomlkit.document()
        doc.add(
            tomlkit.comment(
                "issue-flow project config. Created by 'issue-flow config add'."
            )
        )
        doc.add(
            tomlkit.comment(
                "Only these keys are read from config.toml; other ISSUEFLOW_* "
                "settings are environment-only (see 'issue-flow config add --help')."
            )
        )
        doc["issueflow"] = _commented_issueflow_table(
            mode,
            skill_level,
            caveman_default,
            grill_me_default,
            label_flows,
            yolo_label,
            ops_label,
            publish_label,
            checks_watch_minutes,
            step_directives,
            model_label_flows,
            deep_model_label,
            fast_model_label,
            linguist_attributes,
            remind_cleanup,
            noob,
            cleanup_include_github,
            cleanup_yes_a1,
            cleanup_yes_a2,
            on_bleeding_edge,
            suggest_graphify,
            auto_graphify_on_plan,
            graphify_gitignored,
            auto_switchback,
            auto_remove_worktree,
            worktree_first,
            pr_merge_method,
            cycle_max_issues,
            cycle_onfail,
            cycle_nonyolo,
            auto_adversarial_loops,
            confirm_version_bump,
            ruff_autofix,
            auto_close,
            auto_cleanup,
            auto_plan,
            auto_build,
            hands_off,
            capable_model,
            early_pr,
            fix_auto_name,
            locked,
            confirm_changelog_update,
            defer_changelog,
            essential_tests,
            test_runner,
            essential_marker,
            essential_review,
            normalize_pstack_skills(pstack_skills),
            worktrees_dir=worktrees_dir,
            worktrees_in_workspace=worktrees_in_workspace,
            test_command=test_command,
            yolo_max_files=yolo_max_files,
            yolo_max_lines=yolo_max_lines,
        )

    cfg_path.write_text(tomlkit.dumps(doc), encoding="utf-8")
    return True


def seed_novice_config(cfg_path: Path, mode: str = NOVICE_MODE) -> bool:
    """Create a ``config.toml`` pre-tuned for a first-time user.

    Applies :data:`NOVICE_CONFIG` on top of the standard defaults. Returns
    ``False`` without touching anything when the file already exists, so
    re-running ``issue-flow init --mode novice`` on a configured project never
    rewrites knobs the user has since changed.
    """
    if cfg_path.is_file():
        return False
    values = dict(NOVICE_CONFIG)
    skill_level = str(values.pop("skill_level", DEFAULT_SKILL_LEVEL))
    return write_default_config(cfg_path, mode=mode, skill_level=skill_level, **values)  # type: ignore[arg-type]


def _commented_issueflow_table(
    mode: str,
    skill_level: str,
    caveman_default: bool,
    grill_me_default: bool,
    label_flows: bool,
    yolo_label: str,
    ops_label: str,
    publish_label: str,
    checks_watch_minutes: int,
    step_directives: bool,
    model_label_flows: bool,
    deep_model_label: str,
    fast_model_label: str,
    linguist_attributes: bool,
    remind_cleanup: bool,
    noob: bool,
    cleanup_include_github: bool,
    cleanup_yes_a1: bool,
    cleanup_yes_a2: bool,
    on_bleeding_edge: bool,
    suggest_graphify: bool,
    auto_graphify_on_plan: bool,
    graphify_gitignored: bool,
    auto_switchback: bool,
    auto_remove_worktree: bool,
    worktree_first: bool,
    pr_merge_method: str,
    cycle_max_issues: int,
    cycle_onfail: str,
    cycle_nonyolo: str,
    auto_adversarial_loops: int,
    confirm_version_bump: bool,
    ruff_autofix: bool,
    auto_close: bool,
    auto_cleanup: bool,
    auto_plan: bool,
    auto_build: bool,
    hands_off: bool,
    capable_model: bool,
    early_pr: bool,
    fix_auto_name: bool,
    locked: bool,
    confirm_changelog_update: bool,
    defer_changelog: bool,
    essential_tests: bool,
    test_runner: str,
    essential_marker: str,
    essential_review: str,
    pstack_skills: list[str] | None = None,
    worktrees_dir: str = DEFAULT_WORKTREES_DIR,
    worktrees_in_workspace: bool = DEFAULT_WORKTREES_IN_WORKSPACE,
    test_command: str = DEFAULT_TEST_COMMAND,
    yolo_max_files: int = DEFAULT_YOLO_MAX_FILES,
    yolo_max_lines: int = DEFAULT_YOLO_MAX_LINES,
) -> tomlkit.items.Table:
    """Build a fresh ``[issueflow]`` table with explanatory comments per key."""
    table = tomlkit.table()
    table.add(
        tomlkit.comment(
            "Scaffolding mode: 'standard' (full workflow), 'novice' (guided "
            "setup + linear lifecycle), or 'simple' (markdown-only). Switch by "
            "re-running 'issue-flow init --mode <id>'."
        )
    )
    table["mode"] = mode
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Skill level: 'basic' (minimal), 'standard', 'advanced' (opinionated "
            "quality tooling). Switch by re-running 'issue-flow init --skill-level <id>'."
        )
    )
    table["skill_level"] = skill_level
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Reply in the terse caveman style by default (true/false). "
            "Re-run 'issue-flow update' after changing so the rule re-renders."
        )
    )
    table["caveman_default"] = caveman_default
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Run the grill-me planning interview by default (true/false). "
            "Re-run 'issue-flow update' after changing so the rule re-renders."
        )
    )
    table["grill_me_default"] = grill_me_default
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Let issue labels select the flow (true/false): an issue carrying "
            "the yolo label is run through /iflow-run yolo when picked; the ops "
            "label routes to /iflow-close ops (no-PR close). Re-run "
            "'issue-flow update' after changing so the commands re-render."
        )
    )
    table["label_flows"] = label_flows
    table.add(tomlkit.comment("The GitHub label that triggers the yolo flow."))
    table["yolo_label"] = yolo_label
    table.add(
        tomlkit.comment(
            "The GitHub label that triggers the ops / no-PR flow (/iflow-close ops)."
        )
    )
    table["ops_label"] = ops_label
    table.add(
        tomlkit.comment(
            "The GitHub label that triggers publish-on-success (bump + release "
            "after merge). Bare label = patch; publish:minor / publish:0.6.0 "
            "override. Re-run 'issue-flow update' after changing."
        )
    )
    table["publish_label"] = publish_label
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Hard wall-clock budget (minutes) for `gh pr checks --watch` during "
            "/iflow-close yolo when checks are pending. Re-run 'issue-flow update' "
            "after changing so close/yolo skills re-render with the new budget."
        )
    )
    table["checks_watch_minutes"] = checks_watch_minutes
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Bake MODEL & EXECUTION DIRECTIVE sections into lifecycle skills "
            "(true/false). Re-run 'issue-flow update' after changing."
        )
    )
    table["step_directives"] = step_directives
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Let issue labels hint the session profile during /iflow-pick "
            "(true/false). Uses deep_model_label / fast_model_label below."
        )
    )
    table["model_label_flows"] = model_label_flows
    table.add(
        tomlkit.comment(
            "GitHub labels that bump the session toward reasoning or economy."
        )
    )
    table["deep_model_label"] = deep_model_label
    table["fast_model_label"] = fast_model_label
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Write a managed .gitattributes block that keeps GitHub Linguist "
            "focused on library source (true/false; default false / opt-in). "
            "Re-run 'issue-flow update' after enabling."
        )
    )
    table["linguist_attributes"] = linguist_attributes
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Soft-remind the user to run /iflow-cleanup after close / cycle "
            "(true/false). Never auto-runs cleanup. false = no in-flow nudges; "
            "cleanup only when the user runs /iflow-cleanup. Re-run "
            "'issue-flow update' after changing."
        )
    )
    table["remind_cleanup"] = remind_cleanup
    table.add(
        tomlkit.comment(
            "When true, each lifecycle step ends with a recommended next "
            "command plus a short relevant /iflow-* list. Default off. "
            "Distinct from --mode novice. Re-run 'issue-flow update'."
        )
    )
    table["noob"] = noob
    table.add(
        tomlkit.comment(
            "When true, /iflow-cleanup runs the GitHub remote-branch audit "
            "(Phase B) by default. Override per run with 'no github' / "
            "'local only'. Re-run 'issue-flow update' after changing."
        )
    )
    table["cleanup_include_github"] = cleanup_include_github
    table.add(
        tomlkit.comment(
            "When true, /iflow-cleanup Phase A1 runs without a yes/no prompt "
            "(the action list is still printed). Trailing 'ask a1' forces the "
            "prompt once. Does not authorize Phase A2. Re-run 'issue-flow update'."
        )
    )
    table["cleanup_yes_a1"] = cleanup_yes_a1
    table.add(
        tomlkit.comment(
            "When true, /iflow-cleanup Phase A2 force-deletes squash-landed "
            "branches without a yes/no prompt (names and tip SHAs are still "
            "printed). Trailing 'ask a2' forces the prompt once. "
            "issue-flow update warns while this is on. Re-run update after changing."
        )
    )
    table["cleanup_yes_a2"] = cleanup_yes_a2
    table.add(
        tomlkit.comment(
            "When true, /iflow-cleanup upgrades the uv-tool install to "
            "issue-flow@latest and runs issue-flow update after a successful "
            "FF pull. Override per run with 'no bleeding' / 'skip self-update'. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["on_bleeding_edge"] = on_bleeding_edge
    table.add(
        tomlkit.comment(
            "Soft-suggest skimming GRAPH_REPORT.md / rebuilding graphify "
            "(true/false). Never auto-runs graphify. Re-run 'issue-flow update'."
        )
    )
    table["suggest_graphify"] = suggest_graphify
    table.add(
        tomlkit.comment(
            "When true, /iflow-plan runs 'issue-flow graphify' (AST update) "
            "before prior-art discovery (true/false; default false). Missing "
            "graphify → note and continue. Re-run 'issue-flow update'."
        )
    )
    table["auto_graphify_on_plan"] = auto_graphify_on_plan
    table.add(
        tomlkit.comment(
            "When true, gitignore the whole graphify-out/ tree and run "
            "issue-flow graphify before /iflow-plan and epic draft "
            "(true/false; default false). Does not git rm tracked files. "
            "Re-run 'issue-flow update'."
        )
    )
    table["graphify_gitignored"] = graphify_gitignored
    table.add(
        tomlkit.comment(
            "After /iflow-close opens a PR, switch back to the default branch "
            "when the tree is clean (true/false). false ≈ always 'stay'."
        )
    )
    table["auto_switchback"] = auto_switchback
    table.add(
        tomlkit.comment(
            "After /iflow-close opens or merges a PR, remove the sibling "
            "issue worktree when the tree is clean (true/false; default true). "
            "false = ask YES/NO. Never deletes the branch. Skip stay / draft / "
            "failed merge. Re-run 'issue-flow update'."
        )
    )
    table["auto_remove_worktree"] = auto_remove_worktree
    table.add(
        tomlkit.comment(
            "When true, /iflow-pick / /iflow-issue / /iflow-issue fix start in a "
            "sibling worktree. false → git switch -c on home (inplace). "
            "Tokens inplace / no worktree / worktree still override. "
            "Re-run 'issue-flow update'."
        )
    )
    table["worktree_first"] = worktree_first
    table.add(
        tomlkit.comment(
            "gh pr merge method for yolo close: 'squash', 'merge', or 'rebase'."
        )
    )
    table["pr_merge_method"] = pr_merge_method
    table.add(
        tomlkit.comment(
            "Default /iflow-run cycle queue safety cap (raise per run with max:<n>)."
        )
    )
    table["cycle_max_issues"] = cycle_max_issues
    table.add(
        tomlkit.comment(
            "Default /iflow-run cycle failure policy: 'stop' (halt) or 'skip' "
            "(park and continue). Per-run onfail:stop|skip overrides. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["cycle_onfail"] = cycle_onfail
    table.add(
        tomlkit.comment(
            "Merge policy for yolo:no issues run hands-off by /iflow-run cycle, "
            "/iflow-run auto and /iflow-run drive: 'merge' (land like yolo), 'pr-only' "
            "(open the PR, continue), or 'stop' (halt at the first one). "
            "Per-run nonyolo:<policy> overrides. Re-run 'issue-flow update'."
        )
    )
    table["cycle_nonyolo"] = cycle_nonyolo
    table.add(
        tomlkit.comment(
            "Default /iflow-run auto inter-epoch adversarial loop budget "
            "(override per run with loops:<n>). Re-run 'issue-flow update'."
        )
    )
    table["auto_adversarial_loops"] = auto_adversarial_loops
    table.add(
        tomlkit.comment(
            "When true, /iflow-build (and /iflow-issue fix end) chain into "
            "/iflow-close automatically once work is ready to ship "
            "(default false). Close keeps its own confirms."
        )
    )
    table["auto_close"] = auto_close
    table.add(
        tomlkit.comment(
            "When true, after a PR exists /iflow-close watches until it merges "
            "(budget: checks_watch_minutes) and then runs /iflow-cleanup. "
            "Does not merge. Independent of auto_close. Default false. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["auto_cleanup"] = auto_cleanup
    table.add(
        tomlkit.comment(
            "When true, /iflow-pick chains into /iflow-plan after pick confirm "
            "+ branch/init (default true). Trailing noplan skips once. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["auto_plan"] = auto_plan
    table.add(
        tomlkit.comment(
            "When true, /iflow-plan chains into /iflow-build on plan Accept "
            "(default true). Trailing nobuild skips once. Re-run "
            "'issue-flow update' after changing."
        )
    )
    table["auto_build"] = auto_build
    table.add(
        tomlkit.comment(
            "When true, the unattended chain (drive / yolo / cycle / auto) "
            "skips its up-front confirm. Drive also accepts a short "
            "description and runs AST graphify before each plan. Distinct "
            "from scaffolding mode. Set with 'issue-flow mode hands-off' "
            "(or 'issue-flow mode standard' to turn off), which re-renders "
            "skills. Default false."
        )
    )
    table["hands_off"] = hands_off
    table.add(
        tomlkit.comment(
            "When true, rendered skills follow the Claude Fable 5.2 prompting "
            "posture (same posture for similar capable models): finish the "
            "task, one-line progress, a recap that stands alone, and bookkeeping "
            "steps leave effort at the editor setting. Set with "
            "'issue-flow prep fable' (also turns caveman_default off) or "
            "'issue-flow prep off'. Default false. Re-renders skills."
        )
    )
    table["capable_model"] = capable_model
    table.add(
        tomlkit.comment(
            "When true, /iflow-build opens a draft PR after the first push "
            "(default false). Trailing early/pr force on; noearly forces off. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["early_pr"] = early_pr
    table.add(
        tomlkit.comment(
            "When true, /iflow-issue fix lets the agent invent the session title/"
            "slug from invoke text or context without a naming confirm "
            "(default false). Create issue+branch still needs one confirm. "
            "Re-run 'issue-flow update' after changing."
        )
    )
    table["fix_auto_name"] = fix_auto_name
    table.add(
        tomlkit.comment(
            "When true, issue-flow update --all lists and skips this repo "
            "(default false). Single-repo update still runs. Project-only; "
            "ISSUEFLOW_LOCKED can override for one process."
        )
    )
    table["locked"] = locked
    table.add(
        tomlkit.comment(
            "When true, non-yolo /iflow-close confirms once about a version "
            "bump if the user did not pass a bump token (default false)."
        )
    )
    table["confirm_version_bump"] = confirm_version_bump
    table.add(
        tomlkit.comment(
            "When true, /iflow-close shows the changelog diff and confirms "
            "once before writing (default false). false = write without "
            "asking so the bullet lands in the PR (same as yolo's history "
            "behaviour). nohistory still skips."
        )
    )
    table["confirm_changelog_update"] = confirm_changelog_update
    table.add(
        tomlkit.comment(
            "When true, issue branches never write HISTORY.md / CHANGELOG.md; "
            "the bullet is recorded on issue<N>_status.md and applied on the "
            "default branch after merge (default false). Re-run "
            "'issue-flow update' after changing."
        )
    )
    table["defer_changelog"] = defer_changelog
    table.add(
        tomlkit.comment(
            "When ruff is present, run ruff check --fix + ruff format from "
            "/iflow-build and /iflow-close (true/false)."
        )
    )
    table["ruff_autofix"] = ruff_autofix
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Opt-in essential-tests paradigm for pytest (true/false; default "
            "false). When true, close/build/doctor skills triage "
            "@pytest.mark.<essential_marker>. Re-run 'issue-flow update'."
        )
    )
    table["essential_tests"] = essential_tests
    table.add(
        tomlkit.comment(
            "Test runner for essential-tests (v1: only 'pytest' supported)."
        )
    )
    table["test_runner"] = test_runner
    table.add(
        tomlkit.comment(
            "pytest mark name for the essential suite (default 'essential')."
        )
    )
    table["essential_marker"] = essential_marker
    table.add(
        tomlkit.comment(
            "When to triage issue-touched tests: 'close', 'build', 'both', "
            "or 'never' (default 'close'). Full-suite audit stays in doctor."
        )
    )
    table["essential_review"] = essential_review
    table.add(tomlkit.nl())
    table.add(
        tomlkit.comment(
            "Vendored pstack skills (https://github.com/cursor/plugins/tree/main/pstack, "
            "MIT) to scaffold next to the iflow-* skills: a list of upstream names "
            'or "all" (default []). Valid names: ' + ", ".join(PSTACK_SKILL_NAMES) + "."
        )
    )
    table.add(
        tomlkit.comment(
            "Re-run 'issue-flow update' after changing (removed skills are pruned)."
        )
    )
    table["pstack_skills"] = list(pstack_skills or [])
    table.add(
        tomlkit.comment(
            "Common folder for issue worktrees, e.g. '~/worktrees' (absolute or "
            "~; best set user-wide with 'config set --global'). Empty = next to "
            "the repo. A missing folder falls back to next-to-repo."
        )
    )
    table["worktrees_dir"] = worktrees_dir
    table.add(
        tomlkit.comment(
            "When the repo sits in a workspace folder (issueflow-workspace.toml "
            "above it), keep worktrees next to the repo, inside that folder "
            "(true/false; default true)."
        )
    )
    table["worktrees_in_workspace"] = worktrees_in_workspace
    table.add(
        tomlkit.comment(
            "Test command 'issue-flow agent verify' runs, e.g. 'npm test'. "
            "Empty = detect (uv, then poetry)."
        )
    )
    table["test_command"] = test_command
    table.add(
        tomlkit.comment(
            "Largest change /iflow-run yolo may merge without a person: files "
            "and changed lines (0 = no limit; tracking and lock files excluded)."
        )
    )
    table["yolo_max_files"] = yolo_max_files
    table["yolo_max_lines"] = yolo_max_lines
    return table
