"""Configuration for issue-flow, backed by .env files and environment variables."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import os

from issue_flow import modes as modes_module
from issue_flow.editors import DEFAULT_EDITOR, EditorProfile, get_profile
from issue_flow.modes import (
    DEFAULT_CONFIRM_VERSION_BUMP,
    DEFAULT_AUTO_BUILD,
    DEFAULT_AUTO_CLEANUP,
    DEFAULT_AUTO_CLOSE,
    DEFAULT_AUTO_PLAN,
    DEFAULT_CAPABLE_MODEL,
    DEFAULT_HANDS_OFF,
    DEFAULT_CHECKS_WATCH_MINUTES,
    DEFAULT_CONFIRM_CHANGELOG_UPDATE,
    DEFAULT_DEFER_CHANGELOG,
    DEFAULT_EARLY_PR,
    DEFAULT_FIX_AUTO_NAME,
    DEFAULT_LOCKED,
    DEFAULT_ESSENTIAL_MARKER,
    DEFAULT_ESSENTIAL_REVIEW,
    DEFAULT_ESSENTIAL_TESTS,
    DEFAULT_AUTO_GRAPHIFY_ON_PLAN,
    DEFAULT_GRAPHIFY_GITIGNORED,
    DEFAULT_AUTO_SWITCHBACK,
    DEFAULT_AUTO_REMOVE_WORKTREE,
    DEFAULT_WORKTREE_FIRST,
    DEFAULT_WORKTREES_DIR,
    DEFAULT_TEST_COMMAND,
    DEFAULT_WORKTREES_IN_WORKSPACE,
    DEFAULT_YOLO_MAX_FILES,
    DEFAULT_YOLO_MAX_LINES,
    DEFAULT_AUTO_ADVERSARIAL_LOOPS,
    DEFAULT_CYCLE_MAX_ISSUES,
    DEFAULT_CYCLE_NONYOLO,
    DEFAULT_CYCLE_ONFAIL,
    DEFAULT_DEEP_MODEL_LABEL,
    DEFAULT_FAST_MODEL_LABEL,
    DEFAULT_LABEL_FLOWS,
    DEFAULT_LINGUIST_ATTRIBUTES,
    DEFAULT_PSTACK_SKILLS,
    DEFAULT_MODE,
    DEFAULT_MODEL_LABEL_FLOWS,
    DEFAULT_PR_MERGE_METHOD,
    DEFAULT_CLEANUP_INCLUDE_GITHUB,
    DEFAULT_CLEANUP_YES_A1,
    DEFAULT_CLEANUP_YES_A2,
    DEFAULT_ON_BLEEDING_EDGE,
    DEFAULT_NOOB,
    DEFAULT_REMIND_CLEANUP,
    DEFAULT_RUFF_AUTOFIX,
    DEFAULT_SKILL_LEVEL,
    DEFAULT_STEP_DIRECTIVES,
    DEFAULT_SUGGEST_GRAPHIFY,
    DEFAULT_TEST_RUNNER,
    DEFAULT_YOLO_LABEL,
    DEFAULT_OPS_LABEL,
    DEFAULT_PUBLISH_LABEL,
    Mode,
    normalize_essential_review,
    normalize_pr_merge_method,
    normalize_cycle_nonyolo,
    normalize_cycle_onfail,
    normalize_test_runner,
)
from issue_flow import step_profiles as step_profiles_module
from issue_flow.templating import COMMANDS


# Load .env from the current working directory (the user's project root).
# This runs at import time so that all downstream code sees the env vars.
load_dotenv(override=False)


@dataclass
class Settings:
    """Runtime settings for issue-flow.

    Values come from environment variables (prefixed with ISSUEFLOW_) with
    sensible defaults.  A .env file in the project root is loaded automatically.
    """

    issueflows_dir: str = field(
        default_factory=lambda: os.getenv("ISSUEFLOW_DIR", ".issueflows")
    )
    editor: str = field(
        default_factory=lambda: os.getenv("ISSUEFLOW_EDITOR", DEFAULT_EDITOR)
    )
    # Explicit ``ISSUEFLOW_AGENT_DIR`` override. When unset (``None``) the agent
    # directory is derived from the selected editor profile instead.
    agent_dir_override: str | None = field(
        default_factory=lambda: os.getenv("ISSUEFLOW_AGENT_DIR")
    )
    docs_dir: str = field(
        default_factory=lambda: os.getenv("ISSUEFLOW_DOCS_DIR", "docs")
    )
    history_file: str = field(
        default_factory=lambda: os.getenv("ISSUEFLOW_HISTORY_FILE", "HISTORY.md")
    )

    # Give a deprecation warning if the user is using the old ISSUEFLOW_CURSOR_DIR environment variable
    if os.getenv("ISSUEFLOW_CURSOR_DIR"):
        print(
            "WARNING: The ISSUEFLOW_CURSOR_DIR environment variable is deprecated (replaced by ISSUEFLOW_AGENT_DIR)."
        )

    # Subdirectory names inside .issueflows/
    tools_folder: str = "00-tools"
    current_issues_folder: str = "01-current-issues"
    partly_solved_folder: str = "02-partly-solved-issues"
    solved_folder: str = "03-solved-issues"
    designs_folder: str = "04-designs-and-guides"
    epics_folder: str = "05-epics"

    @property
    def issueflows_subdirs(self) -> list[str]:
        return [
            self.tools_folder,
            self.current_issues_folder,
            self.partly_solved_folder,
            self.solved_folder,
            self.designs_folder,
            self.epics_folder,
        ]

    def agent_dir_for(self, profile: EditorProfile) -> str:
        """Agent directory for ``profile``: explicit override wins, else profile default."""
        return self.agent_dir_override or profile.agent_dir

    @property
    def agent_dir(self) -> str:
        """Agent directory for the default/selected editor (back-compat helper)."""
        return self.agent_dir_for(get_profile(self.editor))

    def config_path(self, project_root: Path) -> Path:
        """Path to the project's ``.issueflows/config.toml``."""
        return modes_module.config_path(project_root, self.issueflows_dir)

    def user_global_or(self, key: str, fallback: Any) -> Any:
        """Return the user-global value for ``key``, else ``fallback``.

        ``mode`` and ``locked`` are never read from the user-global file.
        Missing file = no layer (today's behaviour).
        """
        from issue_flow.user_global import user_global_value

        value = user_global_value(key)
        return fallback if value is None else value

    def resolve_active_mode_id(self, project_root: Path) -> str:
        """Resolve the active mode id for ``project_root`` (no CLI ``--mode``).

        The CLI ``--mode`` argument takes precedence over everything and is
        applied by ``run_init`` before this fallback is consulted. Here the order
        is: persisted ``.issueflows/config.toml [issueflow].mode`` >
        ``ISSUEFLOW_MODE`` env/``.env`` > :data:`DEFAULT_MODE`.

        The persisted (init-chosen) mode deliberately beats the environment so a
        stray ``ISSUEFLOW_MODE`` cannot silently override the project's mode on
        ``update`` — switching modes is an ``init --mode`` action.
        """
        persisted = modes_module.read_active_mode(self.config_path(project_root))
        if persisted:
            return persisted
        env = os.getenv("ISSUEFLOW_MODE")
        if env and env.strip():
            return env.strip()
        return DEFAULT_MODE

    def resolve_mode(self, project_root: Path) -> Mode:
        """Resolve the active :class:`Mode` (built-ins + project overrides).

        Opted-in pstack skills (:meth:`resolve_pstack_skills`) are unioned into the
        resolved surface.
        """
        return modes_module.resolve_mode(
            self.resolve_active_mode_id(project_root),
            self.config_path(project_root),
            pstack_skills=self.resolve_pstack_skills(project_root),
        )

    def resolve_pstack_skills(self, project_root: Path) -> list[str]:
        """Resolve which vendored pstack skills to scaffold (upstream names).

        Order: persisted ``.issueflows/config.toml [issueflow].pstack_skills`` >
        ``ISSUEFLOW_PSTACK_SKILLS`` env/``.env`` (comma-separated names or
        ``all``) > none. The persisted value beats the environment so a stray env
        var cannot silently add skills on ``update``. Unknown names raise
        :class:`ValueError`.
        """
        persisted = modes_module.read_pstack_skills(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("pstack_skills", None)
        if user is not None:
            return modes_module.normalize_pstack_skills(user)
        return modes_module.normalize_pstack_skills(
            os.getenv("ISSUEFLOW_PSTACK_SKILLS") or list(DEFAULT_PSTACK_SKILLS)
        )

    def resolve_caveman_default(self, project_root: Path) -> bool:
        """Resolve whether the caveman style is on by default for ``project_root``.

        Order: persisted ``.issueflows/config.toml [issueflow].caveman_default`` >
        ``ISSUEFLOW_CAVEMAN_DEFAULT`` env/``.env`` > ``False``. As with the active
        mode, the persisted value deliberately beats the environment so a stray
        env var cannot silently flip the behavior on ``update``.

        Only meaningful when the ``caveman`` skill is part of the active mode; the
        rule template gates the always-on pointer on skill membership too.
        """
        persisted = modes_module.read_caveman_default(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "caveman_default", _env_flag("ISSUEFLOW_CAVEMAN_DEFAULT")
        )

    def resolve_grill_me_default(self, project_root: Path) -> bool:
        """Resolve whether the grill-me skill is on by default for ``project_root``.

        Order: persisted ``.issueflows/config.toml [issueflow].grill_me_default`` >
        ``ISSUEFLOW_GRILL_ME_DEFAULT`` env/``.env`` > ``False``. As with the active
        mode, the persisted value deliberately beats the environment so a stray
        env var cannot silently flip the behavior on ``update``.

        Only meaningful when the ``grill_me`` skill is part of the active mode; the
        rule and plan templates gate the always-on pointer on skill membership too.
        """
        persisted = modes_module.read_grill_me_default(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "grill_me_default", _env_flag("ISSUEFLOW_GRILL_ME_DEFAULT")
        )

    def resolve_label_flows(self, project_root: Path) -> bool:
        """Resolve whether label-driven flow selection is allowed for ``project_root``.

        Order: persisted ``.issueflows/config.toml [issueflow].label_flows`` >
        ``ISSUEFLOW_LABEL_FLOWS`` env/``.env`` > ``True``. As with the active
        mode, the persisted value deliberately beats the environment so a stray
        env var cannot silently flip the behavior on ``update``.
        """
        persisted = modes_module.read_label_flows(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "label_flows",
            _env_flag("ISSUEFLOW_LABEL_FLOWS", default=DEFAULT_LABEL_FLOWS),
        )

    def resolve_linguist_attributes(self, project_root: Path) -> bool:
        """Resolve whether to write a managed Linguist ``.gitattributes`` block.

        Order: persisted ``.issueflows/config.toml [issueflow].linguist_attributes`` >
        ``ISSUEFLOW_LINGUIST_ATTRIBUTES`` env/``.env`` > ``False`` (opt-in).
        """
        persisted = modes_module.read_linguist_attributes(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "linguist_attributes",
            _env_flag(
                "ISSUEFLOW_LINGUIST_ATTRIBUTES", default=DEFAULT_LINGUIST_ATTRIBUTES
            ),
        )

    def resolve_yolo_label(self, project_root: Path) -> str:
        """Resolve the GitHub label that triggers the yolo flow for ``project_root``.

        Order: persisted ``.issueflows/config.toml [issueflow].yolo_label`` >
        ``ISSUEFLOW_YOLO_LABEL`` env/``.env`` > ``"yolo"``.
        """
        persisted = modes_module.read_yolo_label(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("yolo_label", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_YOLO_LABEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_YOLO_LABEL

    def resolve_ops_label(self, project_root: Path) -> str:
        """Resolve the GitHub label that triggers the ops / no-PR flow.

        Order: persisted ``.issueflows/config.toml [issueflow].ops_label`` >
        ``ISSUEFLOW_OPS_LABEL`` env/``.env`` > ``"ops"``.
        """
        persisted = modes_module.read_ops_label(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("ops_label", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_OPS_LABEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_OPS_LABEL

    def resolve_publish_label(self, project_root: Path) -> str:
        """Resolve the GitHub label that triggers publish-on-success.

        Order: persisted ``.issueflows/config.toml [issueflow].publish_label`` >
        ``ISSUEFLOW_PUBLISH_LABEL`` env/``.env`` > ``"publish"``.
        """
        persisted = modes_module.read_publish_label(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("publish_label", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_PUBLISH_LABEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_PUBLISH_LABEL

    def resolve_checks_watch_minutes(self, project_root: Path) -> int:
        """Resolve the ``gh pr checks --watch`` wall-clock budget (minutes).

        Order: persisted ``.issueflows/config.toml [issueflow].checks_watch_minutes`` >
        ``ISSUEFLOW_CHECKS_WATCH_MINUTES`` env/``.env`` > ``15``. Non-positive or
        unparseable values fall through to the next layer, then the default.
        """
        persisted = modes_module.read_checks_watch_minutes(
            self.config_path(project_root)
        )
        if persisted is not None and persisted > 0:
            return persisted
        user = self.user_global_or("checks_watch_minutes", None)
        if isinstance(user, int) and user > 0:
            return user
        env = os.getenv("ISSUEFLOW_CHECKS_WATCH_MINUTES")
        if env and env.strip():
            try:
                minutes = int(env.strip())
            except ValueError:
                minutes = 0
            if minutes > 0:
                return minutes
        return DEFAULT_CHECKS_WATCH_MINUTES

    def resolve_step_directives(self, project_root: Path) -> bool:
        """Resolve whether step model directives are baked into lifecycle skills."""
        persisted = modes_module.read_step_directives(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "step_directives",
            _env_flag("ISSUEFLOW_STEP_DIRECTIVES", default=DEFAULT_STEP_DIRECTIVES),
        )

    def resolve_model_label_flows(self, project_root: Path) -> bool:
        """Resolve whether /iflow-pick announces label-driven profile overrides."""
        persisted = modes_module.read_model_label_flows(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "model_label_flows",
            _env_flag("ISSUEFLOW_MODEL_LABEL_FLOWS", default=DEFAULT_MODEL_LABEL_FLOWS),
        )

    def resolve_deep_model_label(self, project_root: Path) -> str:
        """Resolve the GitHub label that hints a reasoning session profile."""
        persisted = modes_module.read_deep_model_label(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("deep_model_label", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_DEEP_MODEL_LABEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_DEEP_MODEL_LABEL

    def resolve_fast_model_label(self, project_root: Path) -> str:
        """Resolve the GitHub label that hints an economy session profile."""
        persisted = modes_module.read_fast_model_label(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("fast_model_label", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_FAST_MODEL_LABEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_FAST_MODEL_LABEL

    def resolve_skill_level(self, project_root: Path) -> str:
        """Resolve the skill level for ``project_root``.

        Order: persisted ``.issueflows/config.toml [issueflow].skill_level`` >
        ``ISSUEFLOW_SKILL_LEVEL`` env/``.env`` > :data:`DEFAULT_SKILL_LEVEL`. The
        persisted value deliberately beats the environment so a stray env var cannot
        silently change the level on ``update`` — switching skill levels is an
        ``init --skill-level`` action.
        """
        persisted = modes_module.read_skill_level(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("skill_level", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_SKILL_LEVEL")
        if env and env.strip():
            return env.strip()
        return DEFAULT_SKILL_LEVEL

    def resolve_noob(self, project_root: Path) -> bool:
        """Resolve whether skills print a next-step help footer."""
        persisted = modes_module.read_noob(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "noob",
            _env_flag("ISSUEFLOW_NOOB", default=DEFAULT_NOOB),
        )

    def resolve_remind_cleanup(self, project_root: Path) -> bool:
        """Resolve whether skills remind the user to run ``/iflow-cleanup``."""
        persisted = modes_module.read_remind_cleanup(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "remind_cleanup",
            _env_flag("ISSUEFLOW_REMIND_CLEANUP", default=DEFAULT_REMIND_CLEANUP),
        )

    def resolve_cleanup_include_github(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-cleanup`` runs the GitHub audit by default."""
        persisted = modes_module.read_cleanup_include_github(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "cleanup_include_github",
            _env_flag(
                "ISSUEFLOW_CLEANUP_INCLUDE_GITHUB",
                default=DEFAULT_CLEANUP_INCLUDE_GITHUB,
            ),
        )

    def resolve_cleanup_yes_a1(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-cleanup`` skips the Phase A1 yes/no prompt."""
        persisted = modes_module.read_cleanup_yes_a1(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "cleanup_yes_a1",
            _env_flag("ISSUEFLOW_CLEANUP_YES_A1", default=DEFAULT_CLEANUP_YES_A1),
        )

    def resolve_cleanup_yes_a2(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-cleanup`` skips the Phase A2 yes/no prompt."""
        persisted = modes_module.read_cleanup_yes_a2(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "cleanup_yes_a2",
            _env_flag("ISSUEFLOW_CLEANUP_YES_A2", default=DEFAULT_CLEANUP_YES_A2),
        )

    def resolve_on_bleeding_edge(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-cleanup`` self-upgrades the CLI."""
        persisted = modes_module.read_on_bleeding_edge(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "on_bleeding_edge",
            _env_flag(
                "ISSUEFLOW_ON_BLEEDING_EDGE",
                default=DEFAULT_ON_BLEEDING_EDGE,
            ),
        )

    def resolve_suggest_graphify(self, project_root: Path) -> bool:
        """Resolve whether skills soft-suggest graphify skim/rebuild."""
        persisted = modes_module.read_suggest_graphify(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "suggest_graphify",
            _env_flag("ISSUEFLOW_SUGGEST_GRAPHIFY", default=DEFAULT_SUGGEST_GRAPHIFY),
        )

    def resolve_auto_graphify_on_plan(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-plan`` auto-runs ``issue-flow graphify``."""
        persisted = modes_module.read_auto_graphify_on_plan(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_graphify_on_plan",
            _env_flag(
                "ISSUEFLOW_AUTO_GRAPHIFY_ON_PLAN", default=DEFAULT_AUTO_GRAPHIFY_ON_PLAN
            ),
        )

    def resolve_graphify_gitignored(self, project_root: Path) -> bool:
        """Resolve whether ``graphify-out/`` is fully gitignored."""
        persisted = modes_module.read_graphify_gitignored(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "graphify_gitignored",
            _env_flag(
                "ISSUEFLOW_GRAPHIFY_GITIGNORED", default=DEFAULT_GRAPHIFY_GITIGNORED
            ),
        )

    def resolve_auto_switchback(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-close`` switches back to the default branch."""
        persisted = modes_module.read_auto_switchback(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_switchback",
            _env_flag("ISSUEFLOW_AUTO_SWITCHBACK", default=DEFAULT_AUTO_SWITCHBACK),
        )

    def resolve_auto_remove_worktree(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-close`` removes the sibling issue worktree."""
        persisted = modes_module.read_auto_remove_worktree(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_remove_worktree",
            _env_flag(
                "ISSUEFLOW_AUTO_REMOVE_WORKTREE", default=DEFAULT_AUTO_REMOVE_WORKTREE
            ),
        )

    def resolve_worktree_first(self, project_root: Path) -> bool:
        """Resolve whether start skills create a sibling worktree."""
        persisted = modes_module.read_worktree_first(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "worktree_first",
            _env_flag("ISSUEFLOW_WORKTREE_FIRST", default=DEFAULT_WORKTREE_FIRST),
        )

    def resolve_worktrees_dir(self, project_root: Path) -> str:
        """Resolve the common worktrees folder (``""`` = next to the repo).

        Order: project ``config.toml`` (an explicit ``""`` switches a user-wide
        value off) > user-global > ``ISSUEFLOW_WORKTREES_DIR`` > ``""``. The
        raw value is returned; expansion and validation happen when a worktree
        location is resolved (#328).
        """
        persisted = modes_module.read_worktrees_dir(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("worktrees_dir", None)
        if user is not None:
            return str(user).strip()
        env = os.getenv("ISSUEFLOW_WORKTREES_DIR")
        if env is not None:
            return env.strip()
        return DEFAULT_WORKTREES_DIR

    def resolve_worktrees_in_workspace(self, project_root: Path) -> bool:
        """Resolve whether worktrees stay next to a repo inside a workspace folder."""
        persisted = modes_module.read_worktrees_in_workspace(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "worktrees_in_workspace",
            _env_flag(
                "ISSUEFLOW_WORKTREES_IN_WORKSPACE",
                default=DEFAULT_WORKTREES_IN_WORKSPACE,
            ),
        )

    def resolve_test_command(self, project_root: Path) -> str:
        """Resolve the test command for ``agent verify`` (``""`` = detect)."""
        persisted = modes_module.read_test_command(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("test_command", None)
        if user is not None:
            return str(user).strip()
        return (os.getenv("ISSUEFLOW_TEST_COMMAND") or DEFAULT_TEST_COMMAND).strip()

    def resolve_yolo_max_files(self, project_root: Path) -> int:
        """Resolve the most files a hands-off yolo merge may change (0 = no limit)."""
        return self._resolve_yolo_limit(
            project_root, "yolo_max_files", DEFAULT_YOLO_MAX_FILES
        )

    def resolve_yolo_max_lines(self, project_root: Path) -> int:
        """Resolve the most lines a hands-off yolo merge may change (0 = no limit)."""
        return self._resolve_yolo_limit(
            project_root, "yolo_max_lines", DEFAULT_YOLO_MAX_LINES
        )

    def _resolve_yolo_limit(self, project_root: Path, key: str, default: int) -> int:
        persisted = modes_module.read_yolo_limit(self.config_path(project_root), key)
        if persisted is not None:
            return persisted
        user = self.user_global_or(key, None)
        if isinstance(user, int) and not isinstance(user, bool) and user >= 0:
            return user
        return _env_limit(f"ISSUEFLOW_{key.upper()}", default)

    def resolve_pr_merge_method(self, project_root: Path) -> str:
        """Resolve the ``gh pr merge`` method for yolo close (squash/merge/rebase)."""
        persisted = modes_module.read_pr_merge_method(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("pr_merge_method", None)
        if user:
            normalized_user = normalize_pr_merge_method(str(user))
            if normalized_user:
                return normalized_user
        normalized = normalize_pr_merge_method(os.getenv("ISSUEFLOW_PR_MERGE_METHOD"))
        if normalized:
            return normalized
        return DEFAULT_PR_MERGE_METHOD

    def resolve_cycle_onfail(self, project_root: Path) -> str:
        """Resolve the default ``/iflow-run cycle`` onfail policy (stop/skip)."""
        persisted = modes_module.read_cycle_onfail(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("cycle_onfail", None)
        if user:
            normalized_user = normalize_cycle_onfail(str(user))
            if normalized_user:
                return normalized_user
        normalized = normalize_cycle_onfail(os.getenv("ISSUEFLOW_CYCLE_ONFAIL"))
        if normalized:
            return normalized
        return DEFAULT_CYCLE_ONFAIL

    def resolve_cycle_nonyolo(self, project_root: Path) -> str:
        """Resolve the non-yolo lane merge policy (merge / pr-only / stop)."""
        persisted = modes_module.read_cycle_nonyolo(self.config_path(project_root))
        if persisted:
            return persisted
        user = self.user_global_or("cycle_nonyolo", None)
        if user:
            normalized_user = normalize_cycle_nonyolo(str(user))
            if normalized_user:
                return normalized_user
        normalized = normalize_cycle_nonyolo(os.getenv("ISSUEFLOW_CYCLE_NONYOLO"))
        if normalized:
            return normalized
        return DEFAULT_CYCLE_NONYOLO

    def resolve_cycle_max_issues(self, project_root: Path) -> int:
        """Resolve the default ``/iflow-run cycle`` queue safety cap.

        Order: persisted ``.issueflows/config.toml [issueflow].cycle_max_issues`` >
        ``ISSUEFLOW_CYCLE_MAX_ISSUES`` env/``.env`` > ``10``. Non-positive or
        unparseable values fall through to the next layer, then the default.
        """
        persisted = modes_module.read_cycle_max_issues(self.config_path(project_root))
        if persisted is not None and persisted > 0:
            return persisted
        user = self.user_global_or("cycle_max_issues", None)
        if isinstance(user, int) and user > 0:
            return user
        env = os.getenv("ISSUEFLOW_CYCLE_MAX_ISSUES")
        if env and env.strip():
            try:
                value = int(env.strip())
            except ValueError:
                value = 0
            if value > 0:
                return value
        return DEFAULT_CYCLE_MAX_ISSUES

    def resolve_auto_adversarial_loops(self, project_root: Path) -> int:
        """Resolve the default ``/iflow-run auto`` adversarial loop budget.

        Order: persisted ``[issueflow].auto_adversarial_loops`` >
        ``ISSUEFLOW_AUTO_ADVERSARIAL_LOOPS`` env > ``2``. Non-positive or
        unparseable values fall through to the next layer, then the default.
        """
        persisted = modes_module.read_auto_adversarial_loops(
            self.config_path(project_root)
        )
        if persisted is not None and persisted > 0:
            return persisted
        user = self.user_global_or("auto_adversarial_loops", None)
        if isinstance(user, int) and user > 0:
            return user
        env = os.getenv("ISSUEFLOW_AUTO_ADVERSARIAL_LOOPS")
        if env and env.strip():
            try:
                value = int(env.strip())
            except ValueError:
                value = 0
            if value > 0:
                return value
        return DEFAULT_AUTO_ADVERSARIAL_LOOPS

    def resolve_confirm_version_bump(self, project_root: Path) -> bool:
        """Resolve whether non-yolo close asks about a version bump when unset."""
        persisted = modes_module.read_confirm_version_bump(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "confirm_version_bump",
            _env_flag(
                "ISSUEFLOW_CONFIRM_VERSION_BUMP", default=DEFAULT_CONFIRM_VERSION_BUMP
            ),
        )

    def resolve_ruff_autofix(self, project_root: Path) -> bool:
        """Resolve whether start/close run ``ruff check --fix`` / ``ruff format``."""
        persisted = modes_module.read_ruff_autofix(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "ruff_autofix",
            _env_flag("ISSUEFLOW_RUFF_AUTOFIX", default=DEFAULT_RUFF_AUTOFIX),
        )

    def resolve_auto_close(self, project_root: Path) -> bool:
        """Resolve whether start/fix chain into ``/iflow-close`` when ready to ship."""
        persisted = modes_module.read_auto_close(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_close", _env_flag("ISSUEFLOW_AUTO_CLOSE", default=DEFAULT_AUTO_CLOSE)
        )

    def resolve_auto_cleanup(self, project_root: Path) -> bool:
        """Resolve whether close watches for merge and then runs ``/iflow-cleanup``."""
        persisted = modes_module.read_auto_cleanup(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_cleanup",
            _env_flag("ISSUEFLOW_AUTO_CLEANUP", default=DEFAULT_AUTO_CLEANUP),
        )

    def resolve_auto_plan(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-pick`` chains into ``/iflow-plan`` after confirm."""
        persisted = modes_module.read_auto_plan(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_plan", _env_flag("ISSUEFLOW_AUTO_PLAN", default=DEFAULT_AUTO_PLAN)
        )

    def resolve_auto_build(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-plan`` chains into ``/iflow-build`` on Accept."""
        persisted = modes_module.read_auto_build(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "auto_build", _env_flag("ISSUEFLOW_AUTO_BUILD", default=DEFAULT_AUTO_BUILD)
        )

    def resolve_hands_off(self, project_root: Path) -> bool:
        """Resolve whether the unattended chain skips its up-front confirms."""
        persisted = modes_module.read_hands_off(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "hands_off", _env_flag("ISSUEFLOW_HANDS_OFF", default=DEFAULT_HANDS_OFF)
        )

    def resolve_capable_model(self, project_root: Path) -> bool:
        """Resolve the Fable-class prompting posture (``issue-flow prep fable``)."""
        persisted = modes_module.read_capable_model(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "capable_model",
            _env_flag("ISSUEFLOW_CAPABLE_MODEL", default=DEFAULT_CAPABLE_MODEL),
        )

    def resolve_early_pr(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-build`` opens a draft PR after the first push."""
        persisted = modes_module.read_early_pr(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "early_pr", _env_flag("ISSUEFLOW_EARLY_PR", default=DEFAULT_EARLY_PR)
        )

    def resolve_locked(self, project_root: Path) -> bool:
        """Resolve whether ``update --all`` should skip this repo.

        ``ISSUEFLOW_LOCKED`` wins for this process (the one exception to
        project-beats-env). Else project ``config.toml``. User-global
        ``locked`` is ignored. Missing key = unlocked.
        """
        raw = os.getenv("ISSUEFLOW_LOCKED")
        if raw is not None and raw.strip():
            return _env_flag("ISSUEFLOW_LOCKED", default=DEFAULT_LOCKED)
        persisted = modes_module.read_locked(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return DEFAULT_LOCKED

    def resolve_fix_auto_name(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-issue fix`` lets the agent invent the session name."""
        persisted = modes_module.read_fix_auto_name(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "fix_auto_name",
            _env_flag("ISSUEFLOW_FIX_AUTO_NAME", default=DEFAULT_FIX_AUTO_NAME),
        )

    def resolve_confirm_changelog_update(self, project_root: Path) -> bool:
        """Resolve whether ``/iflow-close`` confirms before writing the changelog."""
        persisted = modes_module.read_confirm_changelog_update(
            self.config_path(project_root)
        )
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "confirm_changelog_update",
            _env_flag(
                "ISSUEFLOW_CONFIRM_CHANGELOG_UPDATE",
                default=DEFAULT_CONFIRM_CHANGELOG_UPDATE,
            ),
        )

    def resolve_defer_changelog(self, project_root: Path) -> bool:
        """Resolve whether changelog writes wait until the default branch after merge."""
        persisted = modes_module.read_defer_changelog(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "defer_changelog",
            _env_flag("ISSUEFLOW_DEFER_CHANGELOG", default=DEFAULT_DEFER_CHANGELOG),
        )

    def resolve_essential_tests(self, project_root: Path) -> bool:
        """Resolve whether essential-tests skill hooks are enabled."""
        persisted = modes_module.read_essential_tests(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return self.user_global_or(
            "essential_tests",
            _env_flag("ISSUEFLOW_ESSENTIAL_TESTS", default=DEFAULT_ESSENTIAL_TESTS),
        )

    def resolve_test_runner(self, project_root: Path) -> str:
        """Resolve the test runner id for essential-tests (v1: pytest)."""
        persisted = modes_module.read_test_runner(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("test_runner", None)
        if user is not None:
            normalized_user = normalize_test_runner(str(user))
            if normalized_user:
                return normalized_user
        normalized = normalize_test_runner(os.getenv("ISSUEFLOW_TEST_RUNNER"))
        return normalized or DEFAULT_TEST_RUNNER

    def resolve_essential_marker(self, project_root: Path) -> str:
        """Resolve the pytest mark name for the essential suite."""
        persisted = modes_module.read_essential_marker(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("essential_marker", None)
        if user:
            return str(user)
        env = os.getenv("ISSUEFLOW_ESSENTIAL_MARKER")
        if env and env.strip():
            return env.strip()
        return DEFAULT_ESSENTIAL_MARKER

    def resolve_essential_review(self, project_root: Path) -> str:
        """Resolve when to triage issue-touched tests for essential marks."""
        persisted = modes_module.read_essential_review(self.config_path(project_root))
        if persisted is not None:
            return persisted
        user = self.user_global_or("essential_review", None)
        if user is not None:
            normalized_user = normalize_essential_review(str(user))
            if normalized_user:
                return normalized_user
        normalized = normalize_essential_review(os.getenv("ISSUEFLOW_ESSENTIAL_REVIEW"))
        return normalized or DEFAULT_ESSENTIAL_REVIEW

    def resolve_canonical_format(self, project_root: Path) -> bool:
        """Return whether the project uses the canonical agent store in git."""
        persisted = modes_module.read_canonical_format(self.config_path(project_root))
        if persisted is not None:
            return persisted
        return False

    def resolve_persisted_editor(self, project_root: Path) -> str | None:
        """Return the editor id persisted in ``config.toml``, if any."""
        return modes_module.read_persisted_editor(self.config_path(project_root))

    def resolve_target_editor(self, project_root: Path, cli_editor: str | None) -> str:
        """Resolve the editor for ``convert --to <editor>``.

        Order: explicit CLI value > ``ISSUEFLOW_EDITOR`` env > persisted
        ``config.toml`` > default ``cursor``. The special value ``canonical`` is
        passed through unchanged.
        """
        if cli_editor:
            return cli_editor.strip().lower()
        env = os.getenv("ISSUEFLOW_EDITOR")
        if env and env.strip():
            return env.strip().lower()
        persisted = self.resolve_persisted_editor(project_root)
        if persisted:
            return persisted
        return DEFAULT_EDITOR

    def seed_config_values(self) -> dict[str, object]:
        """Values for a freshly created ``config.toml``: env/``.env`` else defaults.

        Returns the ``[issueflow]`` keys issue-flow reads from ``config.toml``,
        taking each from its ``ISSUEFLOW_*`` env var (loaded from ``.env`` at
        import) when set, otherwise the issue-flow default. Deliberately ignores
        any existing ``config.toml`` since that is the layer being written.
        """
        mode = os.getenv("ISSUEFLOW_MODE")
        skill_level = os.getenv("ISSUEFLOW_SKILL_LEVEL")
        yolo_label = os.getenv("ISSUEFLOW_YOLO_LABEL")
        ops_label = os.getenv("ISSUEFLOW_OPS_LABEL")
        publish_label = os.getenv("ISSUEFLOW_PUBLISH_LABEL")
        deep_model_label = os.getenv("ISSUEFLOW_DEEP_MODEL_LABEL")
        fast_model_label = os.getenv("ISSUEFLOW_FAST_MODEL_LABEL")
        checks_watch_raw = os.getenv("ISSUEFLOW_CHECKS_WATCH_MINUTES")
        checks_watch_minutes = DEFAULT_CHECKS_WATCH_MINUTES
        if checks_watch_raw and checks_watch_raw.strip():
            try:
                parsed = int(checks_watch_raw.strip())
            except ValueError:
                parsed = 0
            if parsed > 0:
                checks_watch_minutes = parsed
        cycle_max_raw = os.getenv("ISSUEFLOW_CYCLE_MAX_ISSUES")
        cycle_max_issues = DEFAULT_CYCLE_MAX_ISSUES
        if cycle_max_raw and cycle_max_raw.strip():
            try:
                parsed_cycle = int(cycle_max_raw.strip())
            except ValueError:
                parsed_cycle = 0
            if parsed_cycle > 0:
                cycle_max_issues = parsed_cycle
        loops_raw = os.getenv("ISSUEFLOW_AUTO_ADVERSARIAL_LOOPS")
        auto_adversarial_loops = DEFAULT_AUTO_ADVERSARIAL_LOOPS
        if loops_raw and loops_raw.strip():
            try:
                parsed_loops = int(loops_raw.strip())
            except ValueError:
                parsed_loops = 0
            if parsed_loops > 0:
                auto_adversarial_loops = parsed_loops
        pr_merge = normalize_pr_merge_method(os.getenv("ISSUEFLOW_PR_MERGE_METHOD"))
        cycle_onfail = normalize_cycle_onfail(os.getenv("ISSUEFLOW_CYCLE_ONFAIL"))
        cycle_nonyolo = normalize_cycle_nonyolo(os.getenv("ISSUEFLOW_CYCLE_NONYOLO"))
        test_runner = normalize_test_runner(os.getenv("ISSUEFLOW_TEST_RUNNER"))
        essential_marker_env = os.getenv("ISSUEFLOW_ESSENTIAL_MARKER")
        essential_review = normalize_essential_review(
            os.getenv("ISSUEFLOW_ESSENTIAL_REVIEW")
        )
        return {
            "mode": mode.strip() if mode and mode.strip() else DEFAULT_MODE,
            "skill_level": (
                skill_level.strip()
                if skill_level and skill_level.strip()
                else DEFAULT_SKILL_LEVEL
            ),
            "caveman_default": _env_flag("ISSUEFLOW_CAVEMAN_DEFAULT"),
            "grill_me_default": _env_flag("ISSUEFLOW_GRILL_ME_DEFAULT"),
            "label_flows": _env_flag(
                "ISSUEFLOW_LABEL_FLOWS", default=DEFAULT_LABEL_FLOWS
            ),
            "yolo_label": (
                yolo_label.strip()
                if yolo_label and yolo_label.strip()
                else DEFAULT_YOLO_LABEL
            ),
            "ops_label": (
                ops_label.strip()
                if ops_label and ops_label.strip()
                else DEFAULT_OPS_LABEL
            ),
            "publish_label": (
                publish_label.strip()
                if publish_label and publish_label.strip()
                else DEFAULT_PUBLISH_LABEL
            ),
            "checks_watch_minutes": checks_watch_minutes,
            "step_directives": _env_flag(
                "ISSUEFLOW_STEP_DIRECTIVES", default=DEFAULT_STEP_DIRECTIVES
            ),
            "model_label_flows": _env_flag(
                "ISSUEFLOW_MODEL_LABEL_FLOWS", default=DEFAULT_MODEL_LABEL_FLOWS
            ),
            "deep_model_label": (
                deep_model_label.strip()
                if deep_model_label and deep_model_label.strip()
                else DEFAULT_DEEP_MODEL_LABEL
            ),
            "fast_model_label": (
                fast_model_label.strip()
                if fast_model_label and fast_model_label.strip()
                else DEFAULT_FAST_MODEL_LABEL
            ),
            "linguist_attributes": _env_flag(
                "ISSUEFLOW_LINGUIST_ATTRIBUTES",
                default=DEFAULT_LINGUIST_ATTRIBUTES,
            ),
            "pstack_skills": modes_module.normalize_pstack_skills(
                os.getenv("ISSUEFLOW_PSTACK_SKILLS") or list(DEFAULT_PSTACK_SKILLS)
            ),
            "remind_cleanup": _env_flag(
                "ISSUEFLOW_REMIND_CLEANUP", default=DEFAULT_REMIND_CLEANUP
            ),
            "noob": _env_flag("ISSUEFLOW_NOOB", default=DEFAULT_NOOB),
            "cleanup_include_github": _env_flag(
                "ISSUEFLOW_CLEANUP_INCLUDE_GITHUB",
                default=DEFAULT_CLEANUP_INCLUDE_GITHUB,
            ),
            "cleanup_yes_a1": _env_flag(
                "ISSUEFLOW_CLEANUP_YES_A1", default=DEFAULT_CLEANUP_YES_A1
            ),
            "cleanup_yes_a2": _env_flag(
                "ISSUEFLOW_CLEANUP_YES_A2", default=DEFAULT_CLEANUP_YES_A2
            ),
            "on_bleeding_edge": _env_flag(
                "ISSUEFLOW_ON_BLEEDING_EDGE",
                default=DEFAULT_ON_BLEEDING_EDGE,
            ),
            "suggest_graphify": _env_flag(
                "ISSUEFLOW_SUGGEST_GRAPHIFY", default=DEFAULT_SUGGEST_GRAPHIFY
            ),
            "auto_graphify_on_plan": _env_flag(
                "ISSUEFLOW_AUTO_GRAPHIFY_ON_PLAN",
                default=DEFAULT_AUTO_GRAPHIFY_ON_PLAN,
            ),
            "graphify_gitignored": _env_flag(
                "ISSUEFLOW_GRAPHIFY_GITIGNORED",
                default=DEFAULT_GRAPHIFY_GITIGNORED,
            ),
            "auto_switchback": _env_flag(
                "ISSUEFLOW_AUTO_SWITCHBACK", default=DEFAULT_AUTO_SWITCHBACK
            ),
            "auto_remove_worktree": _env_flag(
                "ISSUEFLOW_AUTO_REMOVE_WORKTREE",
                default=DEFAULT_AUTO_REMOVE_WORKTREE,
            ),
            "worktree_first": _env_flag(
                "ISSUEFLOW_WORKTREE_FIRST", default=DEFAULT_WORKTREE_FIRST
            ),
            "worktrees_dir": (
                os.getenv("ISSUEFLOW_WORKTREES_DIR") or DEFAULT_WORKTREES_DIR
            ).strip(),
            "worktrees_in_workspace": _env_flag(
                "ISSUEFLOW_WORKTREES_IN_WORKSPACE",
                default=DEFAULT_WORKTREES_IN_WORKSPACE,
            ),
            "test_command": (
                os.getenv("ISSUEFLOW_TEST_COMMAND") or DEFAULT_TEST_COMMAND
            ).strip(),
            "yolo_max_files": _env_limit(
                "ISSUEFLOW_YOLO_MAX_FILES", DEFAULT_YOLO_MAX_FILES
            ),
            "yolo_max_lines": _env_limit(
                "ISSUEFLOW_YOLO_MAX_LINES", DEFAULT_YOLO_MAX_LINES
            ),
            "pr_merge_method": pr_merge or DEFAULT_PR_MERGE_METHOD,
            "cycle_max_issues": cycle_max_issues,
            "cycle_onfail": cycle_onfail or DEFAULT_CYCLE_ONFAIL,
            "cycle_nonyolo": cycle_nonyolo or DEFAULT_CYCLE_NONYOLO,
            "auto_adversarial_loops": auto_adversarial_loops,
            "confirm_version_bump": _env_flag(
                "ISSUEFLOW_CONFIRM_VERSION_BUMP", default=DEFAULT_CONFIRM_VERSION_BUMP
            ),
            "ruff_autofix": _env_flag(
                "ISSUEFLOW_RUFF_AUTOFIX", default=DEFAULT_RUFF_AUTOFIX
            ),
            "auto_close": _env_flag("ISSUEFLOW_AUTO_CLOSE", default=DEFAULT_AUTO_CLOSE),
            "auto_cleanup": _env_flag(
                "ISSUEFLOW_AUTO_CLEANUP", default=DEFAULT_AUTO_CLEANUP
            ),
            "auto_plan": _env_flag("ISSUEFLOW_AUTO_PLAN", default=DEFAULT_AUTO_PLAN),
            "auto_build": _env_flag("ISSUEFLOW_AUTO_BUILD", default=DEFAULT_AUTO_BUILD),
            "hands_off": _env_flag("ISSUEFLOW_HANDS_OFF", default=DEFAULT_HANDS_OFF),
            "capable_model": _env_flag(
                "ISSUEFLOW_CAPABLE_MODEL", default=DEFAULT_CAPABLE_MODEL
            ),
            "early_pr": _env_flag("ISSUEFLOW_EARLY_PR", default=DEFAULT_EARLY_PR),
            "fix_auto_name": _env_flag(
                "ISSUEFLOW_FIX_AUTO_NAME", default=DEFAULT_FIX_AUTO_NAME
            ),
            "locked": _env_flag("ISSUEFLOW_LOCKED", default=DEFAULT_LOCKED),
            "confirm_changelog_update": _env_flag(
                "ISSUEFLOW_CONFIRM_CHANGELOG_UPDATE",
                default=DEFAULT_CONFIRM_CHANGELOG_UPDATE,
            ),
            "defer_changelog": _env_flag(
                "ISSUEFLOW_DEFER_CHANGELOG", default=DEFAULT_DEFER_CHANGELOG
            ),
            "essential_tests": _env_flag(
                "ISSUEFLOW_ESSENTIAL_TESTS", default=DEFAULT_ESSENTIAL_TESTS
            ),
            "test_runner": test_runner or DEFAULT_TEST_RUNNER,
            "essential_marker": (
                essential_marker_env.strip()
                if essential_marker_env and essential_marker_env.strip()
                else DEFAULT_ESSENTIAL_MARKER
            ),
            "essential_review": essential_review or DEFAULT_ESSENTIAL_REVIEW,
        }

    def effective_config(self, project_root: Path) -> dict[str, object]:
        """Resolved ``[issueflow]`` values for ``project_root`` (config > env > default).

        Same key set as :meth:`seed_config_values`, but honouring a persisted
        ``config.toml`` via the ``resolve_*`` helpers (project > user-global >
        env > default).
        """
        return {
            "mode": self.resolve_mode(project_root).id,
            "skill_level": self.resolve_skill_level(project_root),
            "caveman_default": self.resolve_caveman_default(project_root),
            "grill_me_default": self.resolve_grill_me_default(project_root),
            "label_flows": self.resolve_label_flows(project_root),
            "yolo_label": self.resolve_yolo_label(project_root),
            "ops_label": self.resolve_ops_label(project_root),
            "publish_label": self.resolve_publish_label(project_root),
            "checks_watch_minutes": self.resolve_checks_watch_minutes(project_root),
            "step_directives": self.resolve_step_directives(project_root),
            "model_label_flows": self.resolve_model_label_flows(project_root),
            "deep_model_label": self.resolve_deep_model_label(project_root),
            "fast_model_label": self.resolve_fast_model_label(project_root),
            "linguist_attributes": self.resolve_linguist_attributes(project_root),
            "pstack_skills": self.resolve_pstack_skills(project_root),
            "remind_cleanup": self.resolve_remind_cleanup(project_root),
            "noob": self.resolve_noob(project_root),
            "cleanup_include_github": self.resolve_cleanup_include_github(project_root),
            "cleanup_yes_a1": self.resolve_cleanup_yes_a1(project_root),
            "cleanup_yes_a2": self.resolve_cleanup_yes_a2(project_root),
            "on_bleeding_edge": self.resolve_on_bleeding_edge(project_root),
            "suggest_graphify": self.resolve_suggest_graphify(project_root),
            "auto_graphify_on_plan": self.resolve_auto_graphify_on_plan(project_root),
            "graphify_gitignored": self.resolve_graphify_gitignored(project_root),
            "auto_switchback": self.resolve_auto_switchback(project_root),
            "auto_remove_worktree": self.resolve_auto_remove_worktree(project_root),
            "worktree_first": self.resolve_worktree_first(project_root),
            "worktrees_dir": self.resolve_worktrees_dir(project_root),
            "worktrees_in_workspace": self.resolve_worktrees_in_workspace(project_root),
            "test_command": self.resolve_test_command(project_root),
            "yolo_max_files": self.resolve_yolo_max_files(project_root),
            "yolo_max_lines": self.resolve_yolo_max_lines(project_root),
            "pr_merge_method": self.resolve_pr_merge_method(project_root),
            "cycle_max_issues": self.resolve_cycle_max_issues(project_root),
            "cycle_onfail": self.resolve_cycle_onfail(project_root),
            "cycle_nonyolo": self.resolve_cycle_nonyolo(project_root),
            "auto_adversarial_loops": self.resolve_auto_adversarial_loops(project_root),
            "confirm_version_bump": self.resolve_confirm_version_bump(project_root),
            "ruff_autofix": self.resolve_ruff_autofix(project_root),
            "auto_close": self.resolve_auto_close(project_root),
            "auto_cleanup": self.resolve_auto_cleanup(project_root),
            "auto_plan": self.resolve_auto_plan(project_root),
            "auto_build": self.resolve_auto_build(project_root),
            "hands_off": self.resolve_hands_off(project_root),
            "capable_model": self.resolve_capable_model(project_root),
            "early_pr": self.resolve_early_pr(project_root),
            "fix_auto_name": self.resolve_fix_auto_name(project_root),
            "locked": self.resolve_locked(project_root),
            "confirm_changelog_update": self.resolve_confirm_changelog_update(
                project_root
            ),
            "defer_changelog": self.resolve_defer_changelog(project_root),
            "essential_tests": self.resolve_essential_tests(project_root),
            "test_runner": self.resolve_test_runner(project_root),
            "essential_marker": self.resolve_essential_marker(project_root),
            "essential_review": self.resolve_essential_review(project_root),
        }

    def template_context(
        self,
        project_root: Path,
        profile: EditorProfile | None = None,
        mode: Mode | None = None,
        skill_level: str | None = None,
    ) -> dict[str, object]:
        """Build the Jinja2 template context dictionary for ``profile``.

        When ``profile`` is omitted, the context targets the editor configured
        via ``ISSUEFLOW_EDITOR`` (default ``cursor``). When ``mode`` is omitted,
        the active mode is resolved from env / persisted config / default. When
        ``skill_level`` is omitted, the active level is resolved.

        Templates can branch on the resolved mode via ``mode`` / ``mode_name``
        and, more robustly, on surface membership via ``included_skills`` /
        ``included_commands`` (so new modes and surfaces need no per-mode
        conditionals). Templates can also branch on ``skill_level`` for
        complexity-gated guidance.
        """
        profile = profile or get_profile(self.editor)
        mode = mode or self.resolve_mode(project_root)
        skill_level = skill_level or self.resolve_skill_level(project_root)
        from issue_flow import __version__ as issue_flow_version

        project_name = _detect_project_name(project_root)
        return {
            "issue_flow_version": issue_flow_version,
            "issueflows_dir": self.issueflows_dir,
            "agent_dir": self.agent_dir_for(profile),
            "docs_dir": self.docs_dir,
            "history_file": self.history_file,
            "tools_folder": self.tools_folder,
            "current_issues_folder": self.current_issues_folder,
            "partly_solved_folder": self.partly_solved_folder,
            "solved_folder": self.solved_folder,
            "designs_folder": self.designs_folder,
            "epics_folder": self.epics_folder,
            "project_name": project_name,
            "editor": profile.id,
            "editor_name": profile.name,
            "commands_dir": profile.commands_dir or "commands",
            "commands_supported": profile.commands_dir is not None,
            "graphify_installer": profile.graphify_installer or "",
            "mode": mode.id,
            "mode_name": mode.name,
            "included_skills": sorted(mode.skills),
            "included_commands": sorted(mode.commands),
            # (command, purpose, modes) rows for the commands this mode installs,
            # in lifecycle order; the rule body and workflow doc render them.
            "command_rows": [
                row for row in COMMANDS if row[0] in mode.commands
            ],
            "all_command_rows": list(COMMANDS),
            "command_modes": modes_module.command_mode_membership(
                self.config_path(project_root)
            ),
            # Upstream names of the vendored pstack skills in the surface (also
            # covers custom modes that `add` pstack stems directly).
            "pstack_skills": modes_module.pstack_names_for(mode.skills),
            "caveman_default": self.resolve_caveman_default(project_root),
            "grill_me_default": self.resolve_grill_me_default(project_root),
            "label_flows": self.resolve_label_flows(project_root),
            "yolo_label": self.resolve_yolo_label(project_root),
            "ops_label": self.resolve_ops_label(project_root),
            "publish_label": self.resolve_publish_label(project_root),
            "checks_watch_minutes": self.resolve_checks_watch_minutes(project_root),
            "step_directives": self.resolve_step_directives(project_root),
            "model_label_flows": self.resolve_model_label_flows(project_root),
            "deep_model_label": self.resolve_deep_model_label(project_root),
            "fast_model_label": self.resolve_fast_model_label(project_root),
            "step_profiles": step_profiles_module.resolve_all(
                self.config_path(project_root)
            ),
            "skill_level": skill_level,
            "remind_cleanup": self.resolve_remind_cleanup(project_root),
            "noob": self.resolve_noob(project_root),
            "cleanup_include_github": self.resolve_cleanup_include_github(project_root),
            "cleanup_yes_a1": self.resolve_cleanup_yes_a1(project_root),
            "cleanup_yes_a2": self.resolve_cleanup_yes_a2(project_root),
            "on_bleeding_edge": self.resolve_on_bleeding_edge(project_root),
            "suggest_graphify": self.resolve_suggest_graphify(project_root),
            "auto_graphify_on_plan": self.resolve_auto_graphify_on_plan(project_root),
            "graphify_gitignored": self.resolve_graphify_gitignored(project_root),
            "auto_switchback": self.resolve_auto_switchback(project_root),
            "auto_remove_worktree": self.resolve_auto_remove_worktree(project_root),
            "worktree_first": self.resolve_worktree_first(project_root),
            "pr_merge_method": self.resolve_pr_merge_method(project_root),
            "cycle_max_issues": self.resolve_cycle_max_issues(project_root),
            "cycle_onfail": self.resolve_cycle_onfail(project_root),
            "cycle_nonyolo": self.resolve_cycle_nonyolo(project_root),
            "auto_adversarial_loops": self.resolve_auto_adversarial_loops(project_root),
            "confirm_version_bump": self.resolve_confirm_version_bump(project_root),
            "ruff_autofix": self.resolve_ruff_autofix(project_root),
            "auto_close": self.resolve_auto_close(project_root),
            "auto_cleanup": self.resolve_auto_cleanup(project_root),
            "auto_plan": self.resolve_auto_plan(project_root),
            "auto_build": self.resolve_auto_build(project_root),
            "hands_off": self.resolve_hands_off(project_root),
            "capable_model": self.resolve_capable_model(project_root),
            "early_pr": self.resolve_early_pr(project_root),
            "fix_auto_name": self.resolve_fix_auto_name(project_root),
            "confirm_changelog_update": self.resolve_confirm_changelog_update(
                project_root
            ),
            "defer_changelog": self.resolve_defer_changelog(project_root),
            "essential_tests": self.resolve_essential_tests(project_root),
            "test_runner": self.resolve_test_runner(project_root),
            "essential_marker": self.resolve_essential_marker(project_root),
            "essential_review": self.resolve_essential_review(project_root),
        }


def _env_limit(name: str, default: int) -> int:
    """Read a non-negative integer env var; anything else means ``default``."""
    raw = (os.getenv(name) or "").strip()
    return int(raw) if raw.isdecimal() else default


def _env_flag(name: str, default: bool = False) -> bool:
    """Interpret an environment variable as a boolean flag (``default`` when unset)."""
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _detect_project_name(project_root: Path) -> str:
    """Try to read the project name from pyproject.toml, fall back to dir name."""
    pyproject = project_root / "pyproject.toml"
    if pyproject.exists():
        for line in pyproject.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("name") and "=" in stripped:
                # e.g.  name = "my-project"
                value = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                if value:
                    return value
    return project_root.resolve().name
