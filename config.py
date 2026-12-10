"""
agentkern/config.py
=========================
M-001: Split AppConfig into GlobalConfig + ProjectConfig.

GlobalConfig  — lives in ~/.config/agentkern/
               User preferences that survive across projects:
               window geometry, fonts, model selection, LLM settings.

ProjectConfig — lives in <project_root>/.agentkern/
               Per-project data: contexts, scripts, hooks, excludes,
               architect instructions, edit history, chat sessions.

AppConfig     — thin compatibility shim that owns both and exposes the
               same dict-style API that all existing call sites use.
               Existing code that does `app.config.settings[key]` or
               `app.config.scripts_dir` continues to work unchanged
               during the migration; call sites are updated incrementally.

Migration
---------
Settings live in ~/.config/agentkern/settings.json.

A project keeps its data in <project>/.agentkern/, created on first use.
"""

from __future__ import annotations
import json
import logging
import os
from pathlib import Path
from typing import Any, NamedTuple


# ── Global defaults ────────────────────────────────────────────────────────────
# Keys that live in GlobalConfig (user preferences, not project-specific).
_NODEF = object()


class Key(NamedTuple):
    """One settings key, declared ONCE. The three views below DERIVE from it.
    A key absent from _REGISTRY routes to the project config with no seed."""
    default: Any = _NODEF    # _NODEF = live value, never seeded
    scope: str = "global"    # global -> ~/.config/agentkern | project -> .agentkern/
    owner: str = "host"      # core -> agentkern reads it | host -> the UI owns it
    group: str = ""          # font | element | layout | panel | agent | env | gpu


_REGISTRY: dict[str, Key] = {
    # -- window + splitter geometry (host) --
    "window_width":        Key(1400, group="layout"),
    "window_height":       Key(950, group="layout"),
    "window_x":            Key(group="layout"),
    "window_y":            Key(group="layout"),
    "browser_width":       Key(group="layout"),
    "browser_height":      Key(group="layout"),
    "browser_x":           Key(group="layout"),
    "browser_y":           Key(group="layout"),
    "sash_v_pane":         Key(group="layout"),
    "sash_h_pane":         Key(group="layout"),
    "sash_left_v_pane":    Key(group="layout"),
    "sash_term_v_pane":    Key(group="layout"),
    "sash_term_h_pane":    Key(group="layout"),
    "sash_work_v1":        Key(group="layout"),
    "sash_work_v2":        Key(group="layout"),
    "sash_settings_main":  Key(group="layout"),
    "sash_settings_main2": Key(group="layout"),
    "sash_settings_top_h": Key(group="layout"),

    # -- fonts: px per role (host). 1156 registers these GLOBAL; they fell
    #    through to the project config before, so fonts were per-project.
    "app_font_family":     Key("DejaVu Sans", group="font"),
    "ui_font_size":        Key(11, group="font"),
    "button_font_size":    Key(11, group="font"),
    "tabs_font_size":      Key(11, group="font"),
    "titles_font_size":    Key(11, group="font"),
    "tree_font_size":      Key(11, group="font"),
    "dropdown_font_size":  Key(11, group="font"),
    "checkbox_font_size":  Key(11, group="font"),
    "editor_font_size":    Key(11, group="font"),
    "term_font_size":      Key(9, group="font"),
    "chat_font_size":      Key(11, group="font"),
    "input_font_size":     Key(11, group="font"),
    "code_font_size":      Key(10, group="font"),
    "table_font_size":     Key(10, group="font"),
    "font_unlinked":       Key([], group="font"),   # roles the global +/- skips

    # -- panel open-state (host) --
    "debug_panel_open":    Key(False, group="panel"),
    "ui_options_open":     Key(True, group="panel"),
    "editor_minimap":      Key(True, group="panel"),
    "auto_expand_presets": Key(True, group="panel"),
    "auto_expand_think":   Key(False, group="panel"),
    "auto_expand_tools":   Key(False, group="panel"),
    "agent_auto_open":     Key(True, group="panel"),
    "agent_auto_expand":   Key(False, group="panel"),
    "cb_open_after_export": Key(True, group="panel"),
    "cb_gpu_limit":        Key(False, group="panel"),
    "autoscroll_backend":  Key(True, group="panel"),
    "autoscroll_frontend": Key(True, group="panel"),
    "autoscroll_script":   Key(True, group="panel"),
    "autoscroll_llama":    Key(True, group="panel"),
    "autoscroll_system":   Key(True, group="panel"),
    "search_delay_ms":     Key(300, group="panel"),
    "tooltip_delay_ms":    Key(group="panel"),
    "append_cmd":          Key(True, group="panel"),
    "copy_think":          Key(False, group="panel"),
    "copy_tools":          Key(False, group="panel"),

    # -- agent / LLM (core reads these) --
    "llm_model":           Key("", owner="core", group="agent"),
    "stream_timeout":      Key(300, owner="core", group="agent"),
    "thinking_budget_tokens": Key(owner="core", group="agent"),  # unset: thinking is unlimited
    "enable_thinking":     Key(True, owner="core", group="agent"),
    "agent_tool_call_limit": Key(25, owner="core", group="agent"),
    "agent_backup":        Key(True, owner="core", group="agent"),
    "confirmation_timeout": Key(300, owner="core", group="agent"),
    "acked_warnings":      Key([], owner="core", group="agent"),
    "sandbox_use_docker":  Key(False, owner="core", group="agent"),
    "sandbox_docker_image": Key("agentkern-sandbox", owner="core", group="agent"),

    # -- env (core) --
    "use_conda":           Key(False, owner="core", group="env"),
    "conda_env":           Key("", owner="core", group="env"),
    "saved_envs":          Key([], owner="core", group="env"),
    "env_type":            Key("none", owner="core", group="env"),

    # -- gpu (host tooling) --
    "gpu_power_limit_w":   Key(350, group="gpu"),
    "gpu_fix_fans":        Key(True, group="gpu"),
    "gpu_apply_on_startup": Key(False, group="gpu"),
    "gpu_fan_speed_pct":   Key(33, group="gpu"),

    # -- project scope --
    "tree_state":          Key({}, scope="project", owner="core"),
    "selected_files":      Key([], scope="project", owner="core"),
    "selected_context":    Key([], scope="project", owner="core"),
    "ask_delete_script":   Key(True, scope="project"),
    "delete_prompt":       Key(True, scope="project"),
    "auto_reload_backend": Key(True, scope="project"),
    # 1156: routing CODIFIED, not changed - this seeded GLOBAL_DEFAULTS while
    # routing project, so it was written to both files. ROADMAP s8.3 owes the
    # value decision (drop the seed vs keep the dial); this only names its home.
    "max_read_tokens":     Key(scope="project", owner="core"),  # a dial only: unset reads half the window
}


def _view(scope, seeded):
    if seeded:
        return {k: m.default for k, m in _REGISTRY.items()
                if m.scope == scope and m.default is not _NODEF}
    return {k for k, m in _REGISTRY.items() if m.scope == scope}


def keys_in_group(group: str) -> list[str]:
    """Every key in one group, e.g. keys_in_group('font'). The Theme Manager
    (layout s6.3) and the preset (s6.4) enumerate through here, never a list."""
    return [k for k, m in _REGISTRY.items() if m.group == group]


def key_default(key: str, fallback=None):
    """The registry's seeded default, or fallback. ONE defaults home."""
    m = _REGISTRY.get(key)
    if m is None or m.default is _NODEF:
        return fallback
    return m.default


# -- retirement ---------------------------------------------------------------
_RETIRED: set[str] = {
    # craftwerk 2026-12-10: the thinking budget slider value (seeded 47, read by nothing since 384); the budget is
    # thinking_budget_tokens now, which llama-server takes per request
    "think_budget_slider",
    # 1156: the pre-rename-era font family. Registered global, seeded into every
    # user's settings.json, read by NOTHING (tree-wide grep, 1156 census).
    # A key must be DECLARED dead to die. Absence from _REGISTRY means
    # "provenance unknown, leave it alone" - tab_style and max_read_chars are
    # both LIVE and unregistered, and a whitelist filter would delete them.
    "font_tree_dirs", "font_tree_files", "font_ui", "font_chat",
    "font_think", "font_input", "font_term", "font_titles",
    "font_dropdown", "font_tabs", "font_ed", "font_cmd", "font_out",
    "font_sys", "font_llama_log", "font_preview", "font_debug_trace",
    # 1160: a pre-rename-era ONE-OFF. It drove a per-widget override on the
    # Settings panel covering QLabel/QCheckBox/QPushButton/QSpinBox/QComboBox,
    # so Base/Buttons/Checkboxes/Dropdowns were SHADOWED in the only panel where
    # their spinners are visible - the controls read as dead. Nothing in Settings
    # is unique. Per-panel overrides arrive via layout s5 (setProperty("panel",X)
    # + QSS specificity), which needs no per-panel KEY.
    "settings_font_size",
}


def _retired_in(settings: dict) -> set:
    """Keys the GLOBAL file must not keep. Two classes, both DECLARED:
    retired outright, or registered project-scope (the real home is elsewhere,
    and the global copy is unreachable because project wins the merged view).
    ProjectConfig._load carries the mirror of this as `k not in GLOBAL_KEYS`."""
    return {k for k in settings
            if k in _RETIRED
            or (k in _REGISTRY and _REGISTRY[k].scope == "project")}


def persisted(settings: dict, defaults: dict) -> dict:
    """The part of settings a file keeps: every value but one equal to its registered default, so a key left at
    its default follows a later change of that default instead of freezing the old one on disk."""
    return {k: v for k, v in settings.items() if not (k in defaults and v == defaults[k])}


# DERIVED - never hand-edit. Add a _REGISTRY row instead.
GLOBAL_KEYS = _view("global", False)
GLOBAL_DEFAULTS: dict[str, Any] = _view("global", True)
PROJECT_DEFAULTS: dict[str, Any] = _view("project", True)


def register_host_keys(keys):
    """Let the host declare its own settings keys, {name: Key(...)}, before any AppConfig is built: a global key
    is kept in the user's global settings and seeded with its default, like an engine key. Redeclaring a key with
    the same Key is a no-op; a different Key for a declared name raises ValueError, so a host never redefines an
    engine key. The derived views are updated in place, so every reader sees the new keys."""
    for name, key in dict(keys).items():
        if not isinstance(key, Key):
            raise TypeError(f"{name}: expected a Key, got {type(key).__name__}")
        cur = _REGISTRY.get(name)
        if cur is not None:
            if cur != key:
                raise ValueError(f"{name} is declared already as {cur}")
            continue
        _REGISTRY[name] = key
        if key.scope == "global":
            GLOBAL_KEYS.add(name)
        if key.default is not _NODEF:
            (GLOBAL_DEFAULTS if key.scope == "global" else PROJECT_DEFAULTS)[name] = key.default


# ---- RoutedDict -------------------------------------------------------------
class RoutedDict(dict):
    """A dict whose __setitem__ and update() route each key to the correct
    sub-config (global vs project) via a callback. This ensures that every
    write path — config["k"]=v, config.settings["k"]=v, and
    config.settings.update({...}) — all go through the same routing logic."""

    def __init__(self, data: dict, on_set):
        super().__init__(data)
        self._on_set = on_set

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self._on_set(key, value)

    def update(self, other=(), **kwargs):  # type: ignore[override]
        items = other.items() if hasattr(other, "items") else other
        for k, v in items:
            self[k] = v
        for k, v in kwargs.items():
            self[k] = v


# ── patch142: project instructions filename + fallback resolver ───────────────
INSTRUCTIONS_FILENAME = "agent_instructions.md"


def project_data_dir(project_root=".") -> "Path":
    """The folder under a project root where the engine keeps its store, logs, skills and hooks."""
    from pathlib import Path as _P
    return _P(project_root) / ".agentkern"


# A host keeps the paths it names here where it chooses; None keeps the agentkern default.
_HOST_PATHS = {"context_dir": None, "excludes_dir": None, "settings_file": None,
               "config_dir": None, "scripts_dir": None}


def set_host_paths(context_dir=None, excludes_dir=None, settings_file=None, config_dir=None,
                   scripts_dir=None):
    """Let the host keep data it shares with the engine in its own folders.

    A relative project path resolves against each project root, since a tool may switch the root per call;
    config_dir is the global settings folder, holding settings.json, models, tokenizers and logs."""
    _HOST_PATHS["context_dir"] = context_dir
    _HOST_PATHS["excludes_dir"] = excludes_dir
    _HOST_PATHS["settings_file"] = settings_file
    _HOST_PATHS["config_dir"] = config_dir
    _HOST_PATHS["scripts_dir"] = scripts_dir


_HOST = {"prompt": None, "skills_dir": None}


def set_host_prompt(line=None):
    """Let the host add one passage to the system prompt, after core.md; None removes it."""
    _HOST["prompt"] = line


def set_host_skills(skills_dir=None):
    """Let the host offer its own skills folder, read between the package skills and the project skills."""
    _HOST["skills_dir"] = skills_dir


def host_prompt():
    """The passage the host set, or None."""
    return _HOST["prompt"]


def host_skills_dir():
    """The host skills folder as a resolved Path, or None where the host set none."""
    value = _HOST["skills_dir"]
    return Path(value).expanduser().resolve() if value is not None else None


def host_path(project_root, key, default):
    """Return the host path named key under one project root, or default where the host set none."""
    value = _HOST_PATHS[key]
    return Path(project_root) / value if value is not None else default


def host_paths(project_root="."):
    """Return the context-preset folder and the excludes.txt path of one project root."""
    root = Path(project_root)
    context = _HOST_PATHS["context_dir"]
    excludes = _HOST_PATHS["excludes_dir"]
    context_dir = root / context if context is not None else project_data_dir(root) / "context"
    excludes_dir = root / excludes if excludes is not None else project_data_dir(root)
    return context_dir, excludes_dir / "excludes.txt"


def resolve_instructions_path(dc_dir):
    """Return the project-instructions path (agent_instructions.md)."""
    from pathlib import Path as _P
    return _P(dc_dir) / INSTRUCTIONS_FILENAME

# ── patch156: per-project agent identity ─────────────────────────────────────
AGENT_NAME_FILENAME = "agent.json"
DEFAULT_AGENT_NAME = "Agent"

def resolve_agent_name(dc_dir):
    """Read the agent's display/persona name from .agentkern/agent.json.
    One source of truth (cf. resolve_instructions_path). Falls back to
    DEFAULT_AGENT_NAME on any miss so prompt assembly never breaks."""
    import json
    from pathlib import Path as _P
    f = _P(dc_dir) / AGENT_NAME_FILENAME
    try:
        name = json.loads(f.read_text(encoding="utf-8")).get("agent_name", "")
        return name.strip() or DEFAULT_AGENT_NAME
    except Exception:
        return DEFAULT_AGENT_NAME


# ── GlobalConfig ───────────────────────────────────────────────────────────────

def user_dir() -> "Path":
    """Settings, models, tokenizers and logs belong to the person, so they live in the platform's config home.

    -> ~/.config/agentkern on Linux, ~/Library/Application Support/agentkern on macOS, %APPDATA%/agentkern on Windows."""
    if _HOST_PATHS["config_dir"] is not None:
        return Path(_HOST_PATHS["config_dir"]).expanduser()
    from platformdirs import user_config_dir
    return Path(user_config_dir("agentkern", appauthor=False))


class GlobalConfig:
    """User preferences stored in settings.json under user_dir()."""

    def __init__(self):
        self.config_dir = user_dir()
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.config_file  = self.config_dir / "settings.json"
        self.models_dir   = self.config_dir / "models"
        self.logs_dir     = self.config_dir / "logs"

        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.settings = self._load()

    def _load(self) -> dict:
        settings = dict(GLOBAL_DEFAULTS)

        if self.config_file.exists():
            try:
                saved = json.loads(self.config_file.read_text(encoding="utf-8"))
                settings.update(saved)
                _drop = _retired_in(settings)
                for _k in _drop:
                    settings.pop(_k, None)
                if _drop:
                    logging.info(
                        "GlobalConfig: dropped %d retired/reclassified key(s) from"
                        " %s (gone from disk on the next save): %s",
                        len(_drop), self.config_file, ", ".join(sorted(_drop)))
            except Exception as e:
                logging.warning("GlobalConfig: could not read %s: %s", self.config_file, e)

        return settings

    def _write(self, data: dict):
        self.config_file.write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    def save(self):
        self._write(persisted(self.settings, GLOBAL_DEFAULTS))

    # dict-style access
    def get(self, key, default=None): return self.settings.get(key, default)
    def __getitem__(self, key):       return self.settings[key]
    def __setitem__(self, key, val):  self.settings[key] = val
    def __contains__(self, key):      return key in self.settings


# ── ProjectConfig ──────────────────────────────────────────────────────────────

class ProjectConfig:
    """Per-project data stored in <project_root>/.agentkern/."""

    DC_DIR = ".agentkern"  # folder name inside every project root

    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.dc_dir       = self.project_root / self.DC_DIR

        self._legacy = False  # a project keeps its data in dc_dir
        self._base = self.dc_dir

        self._base.mkdir(parents=True, exist_ok=True)

        # Public paths — all code should use these, not hardcoded strings
        self.config_file              = host_path(
            self.project_root, "settings_file", self._base / "agentkern_settings.json")
        self.context_dir, self.excludes_file = host_paths(self.project_root)
        self.presets_dir              = self.context_dir   # deprecated alias
        self.scripts_dir              = host_path(self.project_root, "scripts_dir", self._base / "scripts")
        self.reference_dir            = self._base / "reference"
        self.hooks_dir                = self._base / "hooks"
        self.edit_history_db          = self._base / "edit_history.db"
        self.chat_sessions_dir        = self._base / "chat_sessions"
        self.architect_instructions   = resolve_instructions_path(self._base)

        for d in [self.context_dir, self.scripts_dir, self.reference_dir]:
            d.mkdir(parents=True, exist_ok=True)

        self.settings = self._load()

        # Exporter ID lives in project root
        self._id_file  = self.project_root / ".exporter_id"
        self.export_id = self._load_id()

    def _load(self) -> dict:
        settings = dict(PROJECT_DEFAULTS)
        if self.config_file.exists():
            try:
                saved = json.loads(self.config_file.read_text(encoding="utf-8"))
                # Handle old key rename
                if "selected_presets" in saved and "selected_context" not in saved:
                    saved["selected_context"] = saved.pop("selected_presets")
                # Only load project keys — ignore any global keys that may
                # have been saved together in the old combined file
                for k, v in saved.items():
                    if k not in GLOBAL_KEYS:
                        settings[k] = v
                # craftwerk r-084: up to 0.1.18 every project was seeded max_read_tokens 20000, which hid the
                # window-derived cap; clear that seed once, so a value set later - even 20000 - stays a dial
                if not settings.get("max_read_tokens_seed_cleared"):
                    if settings.get("max_read_tokens") == 20000:
                        settings.pop("max_read_tokens")
                    settings["max_read_tokens_seed_cleared"] = True
            except Exception as e:
                logging.warning("ProjectConfig: could not read %s: %s",
                                self.config_file, e)
        return settings

    def save(self):
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(
            json.dumps(persisted(self.settings, PROJECT_DEFAULTS), indent=2), encoding="utf-8"
        )

    def _load_id(self) -> int:
        try:
            return int(self._id_file.read_text().strip())
        except Exception:
            return 1

    def increment_export_id(self):
        self.export_id += 1
        try:
            self._id_file.write_text(str(self.export_id))
        except Exception:
            pass

    # dict-style access
    def get(self, key, default=None): return self.settings.get(key, default)
    def __getitem__(self, key):       return self.settings[key]
    def __setitem__(self, key, val):  self.settings[key] = val
    def __contains__(self, key):      return key in self.settings


# ── AppConfig — compatibility shim ────────────────────────────────────────────

class AppConfig:
    """
    Owns both GlobalConfig and ProjectConfig and merges their settings
    into a single dict-style interface so all existing call sites keep
    working unchanged during the M-001 migration.

    Priority: project settings > global settings > defaults.

    As call sites are migrated to use app.config.global_cfg or
    app.config.project_cfg directly, this shim can be slimmed down.
    """

    def __init__(self, project_root: Path | None = None):
        if project_root is None:
            project_root = Path(
                os.environ.get("AGENTKERN_PROJECT_ROOT", ".")
            ).resolve()

        self.global_cfg  = GlobalConfig()
        self.project_cfg = ProjectConfig(project_root)

        # Expose the most-used paths directly for back-compat
        self.config_file   = self.global_cfg.config_file
        self.context_dir   = self.project_cfg.context_dir
        self.presets_dir   = self.project_cfg.context_dir   # deprecated alias
        self.scripts_dir   = self.project_cfg.scripts_dir
        self.export_id     = self.project_cfg.export_id

        # Merged settings view: project values override global ones.
        # RoutedDict ensures every write (including .update()) routes the key
        # to the correct sub-config so nothing is silently lost on save().
        self.settings = RoutedDict(
            {**self.global_cfg.settings, **self.project_cfg.settings},
            on_set=self._route_key,
        )

    def _route_key(self, key: str, value):
        """Write a key to the correct sub-config immediately."""
        if key in GLOBAL_KEYS:
            self.global_cfg.settings[key] = value
        else:
            self.project_cfg.settings[key] = value

    # ── save ──────────────────────────────────────────────────────────────────

    def save(self):
        """Write each key to the correct config (global vs project).
        Reads from self.settings (the RoutedDict) as the single source of
        truth — avoids stale sub-config values overwriting live changes.
        """
        global_data = {}
        project_data = {}
        for k, v in self.settings.items():
            if k in GLOBAL_KEYS:
                global_data[k] = v
            else:
                project_data[k] = v
        self.global_cfg.settings.update(global_data)
        self.project_cfg.settings.update(project_data)
        self.global_cfg.save()
        self.project_cfg.save()
        self.export_id = self.project_cfg.export_id

    def unset(self, key: str):
        """Remove a key from the merged view and from both sub-configs, so its default or derived value reads
        again, and save. A dict pop on settings alone would come back from the sub-config at the next save."""
        dict.pop(self.settings, key, None)
        self.global_cfg.settings.pop(key, None)
        self.project_cfg.settings.pop(key, None)
        self.save()

    # ── export_id passthrough ─────────────────────────────────────────────────

    def _load_id(self):
        return self.project_cfg._load_id()

    def increment_export_id(self):
        self.project_cfg.increment_export_id()
        self.export_id = self.project_cfg.export_id

    # ── dict-style access (back-compat) ───────────────────────────────────────

    def get(self, key, default=None):
        return self.settings.get(key, default)

    def __getitem__(self, key):
        return self.settings[key]

    def __setitem__(self, key, value):
        self.settings[key] = value  # RoutedDict calls _route_key automatically

    def __contains__(self, key):
        return key in self.settings
