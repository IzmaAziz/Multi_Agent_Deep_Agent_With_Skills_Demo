import re
from pathlib import Path

SKILLS_DIR = Path("./skills")
SKILL_REGISTRY: dict[str, dict] = {}


def _parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    return {k.strip(): v.strip()
            for line in m.group(1).splitlines() if ":" in line
            for k, v in [line.split(":", 1)]}


def scan_skills() -> None:
    SKILL_REGISTRY.clear()
    if not SKILLS_DIR.exists():
        SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        return
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        skill_file = skill_dir / "SKILL.md"
        if skill_dir.is_dir() and skill_file.exists():
            try:
                fm = _parse_frontmatter(skill_file.read_text(encoding="utf-8"))
                name = fm.get("name", skill_dir.name)
                SKILL_REGISTRY[name] = {
                    "name": name,
                    "description": fm.get("description", ""),
                    "path": f"/skills/{skill_dir.name}/SKILL.md",
                }
                print(f"Loaded skill: {name}")
            except Exception as e:
                print(f"Error loading skill: {e}")
                pass
    print(f"Loaded {len(SKILL_REGISTRY)} skills")
    return SKILL_REGISTRY


def detect_skill_in_text(text: str) -> str | None:
    lower = text.lower()
    for skill in SKILL_REGISTRY:
        if skill in lower or f"skills/{skill}" in lower:
            return skill
    return None
