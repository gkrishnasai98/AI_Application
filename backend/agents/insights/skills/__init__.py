"""Load SKILL markdown documentation for agent prompts."""

from pathlib import Path

from config import get_settings


def load_skill_docs() -> str:
    """Load all skill docs (folder-based SKILL_*.md and legacy flat .md files)."""
    settings = get_settings()
    skills_dir = settings.skills_dir
    parts: list[str] = []

    # Folder-based skills: each subfolder has SKILL_guidance.md, SKILL_schema.md, etc.
    for skill_folder in sorted(skills_dir.iterdir()):
        if not skill_folder.is_dir() or skill_folder.name.startswith("__"):
            continue
        md_files = sorted(
            f for f in skill_folder.iterdir()
            if f.name.upper().startswith("SKILL") and f.suffix == ".md"
        )
        if md_files:
            parts.append(f"## Skill: {skill_folder.name}\n")
            for md_file in md_files:
                parts.append(md_file.read_text(encoding="utf-8"))
                parts.append("\n")

    # Legacy: flat .md files in skills_dir root (backward compat)
    for md_file in sorted(skills_dir.glob("*.md")):
        if md_file.is_file():
            parts.append(f"## Skill: {md_file.stem}\n")
            parts.append(md_file.read_text(encoding="utf-8"))
            parts.append("\n")

    return "\n".join(parts)


def load_skill_for_dashboard(dashboard_name: str) -> str:
    """Load skill docs for a specific dashboard folder."""
    settings = get_settings()
    skills_dir = settings.skills_dir
    skill_folder = skills_dir / dashboard_name

    if not skill_folder.is_dir():
        # Fall back to legacy flat file
        legacy_path = skills_dir / f"{dashboard_name.replace('-', '_')}.md"
        if legacy_path.exists():
            return legacy_path.read_text(encoding="utf-8")
        return ""

    md_files = sorted(
        f for f in skill_folder.iterdir()
        if f.name.upper().startswith("SKILL") and f.suffix == ".md"
    )
    parts: list[str] = []
    for md_file in md_files:
        parts.append(md_file.read_text(encoding="utf-8"))
        parts.append("\n")

    return "\n".join(parts)
