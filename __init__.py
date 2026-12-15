"""Hermes Agent plugin for Unity's skills (https://github.com/Unity-Technologies/unity-agent-plugin).

Unity ships first-class manifests for Claude Code, Codex, Grok, Antigravity and
GitHub Copilot CLI. Hermes loads the plugin from this file + ``plugin.yaml`` at
the repo root (Hermes prefers ``plugin.yaml`` over the Agent Plugins v1
``plugin.json`` that sits beside it):

  * registers the ``using-unity`` index skill (``skills/using-unity/SKILL.md`` at
    the repo root) with Hermes' native skill loader, so it is addressable as
    ``unity:using-unity`` and every Unity skill file is readable through
    ``skill_view(name="unity:using-unity", file_path="references/<skill>/<skill>.md")``;
  * registers the session-start nudge (the same sentence ``rules/AGENTS.md`` and
    the Claude Code SessionStart hook carry) as a system prompt section, so it
    is present in every new session regardless of the working folder.

Install (Windows): junction ``%LOCALAPPDATA%\\hermes\\plugins\\unity`` at the repo
root, then ``hermes plugins enable unity``. Or ``hermes plugins install
DrGekoz/Unity-Hermes-Plugin``.
"""

from __future__ import annotations

import re
from pathlib import Path

NUDGE_SECTION_ID = "unity-skills"
SKILL_NAME = "using-unity"

DEFAULT_NUDGE = (
    "If you're working on a Unity project, or the user is starting a new game project, "
    "always load the using-unity skill first: it has references for every part of game "
    "development with Unity and its ecosystem. Check its references against each request, "
    "even when the request doesn't explicitly mention Unity."
)

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def _plugin_dir() -> Path:
    """The plugin root directory this module lives in."""
    return Path(__file__).resolve().parent


def _skill_md() -> Path:
    """The using-unity SKILL.md in the plugin root (skills/using-unity/SKILL.md)."""
    return _plugin_dir() / "skills" / SKILL_NAME / "SKILL.md"


def _skill_description(skill_md: Path) -> str:
    """Read (and unquote) the ``description:`` scalar from a SKILL.md frontmatter block."""
    try:
        text = skill_md.read_text(encoding="utf-8-sig")
    except OSError:
        return ""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        name, sep, value = line.partition(":")
        if sep and name.strip() == "description":
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value.strip()
    return ""


def _nudge_text() -> str:
    """The nudge sentence, kept in sync with scripts/plugin-metadata.json via nudge.txt."""
    try:
        text = (_plugin_dir() / "nudge.txt").read_text(encoding="utf-8").strip()
        if text:
            return text
    except OSError:
        pass
    return DEFAULT_NUDGE


def register(ctx) -> None:
    skill_md = _skill_md()
    if not skill_md.is_file():
        raise RuntimeError(
            "unity plugin: cannot find the skill at %s — install (or junction) the "
            "plugin at the repo root so skills/using-unity/SKILL.md sits beside "
            "plugin.yaml" % skill_md
        )
    ctx.register_skill(SKILL_NAME, skill_md, description=_skill_description(skill_md))
    ctx.register_system_prompt_section(NUDGE_SECTION_ID, _nudge_text(), max_chars=1000)
