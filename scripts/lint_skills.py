#!/usr/bin/env python3
"""Lint every skills/*/SKILL.md in this repository. Standard library only.

Usage: python scripts/lint_skills.py [repo_root]
Prints PASS or FAIL per check and exits 1 if any check fails.
"""
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DASHES = ("—", "–")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def parse_frontmatter(text):
    """Return (dict, body) or (None, text). Handles the simple YAML this repo uses."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, text
    data = {}
    parent = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        key, sep, value = raw.strip().partition(":")
        if not sep:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if indent == 0:
            if value == "":
                data[key] = {}
                parent = key
            else:
                data[key] = value
                parent = None
        elif parent is not None and isinstance(data.get(parent), dict):
            data[parent][key] = value
    return data, "\n".join(lines[end + 1:])


def check_skill(skill_dir):
    """Return a list of (check name, ok, detail) for one skill folder."""
    results = []

    def add(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        add("SKILL.md exists", False, "missing")
        return results
    text = skill_md.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(text)
    add("frontmatter exists", fm is not None)
    fm = fm or {}

    name = fm.get("name", "")
    add("name matches folder", name == skill_dir.name,
        f"name={name!r} folder={skill_dir.name!r}")
    add("name is lowercase-hyphen", bool(NAME_RE.match(name)), repr(name))

    desc = fm.get("description", "")
    add("description present", bool(desc))
    add("description <= 1024 chars", len(desc) <= 1024, f"{len(desc)} chars")
    add("license present", bool(fm.get("license")))
    meta = fm.get("metadata")
    version = meta.get("version") if isinstance(meta, dict) else None
    add("metadata.version present", bool(version))

    n_lines = len(body.split("\n"))
    add("body <= 500 lines", n_lines <= 500, f"{n_lines} lines")

    prose = [skill_md] + sorted((skill_dir / "references").glob("*.md"))
    bad = [p.relative_to(skill_dir).as_posix() for p in prose
           if any(d in p.read_text(encoding="utf-8") for d in DASHES)]
    add("no em or en dashes", not bad, ", ".join(bad))

    broken = []
    for target in LINK_RE.findall(text):
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
            continue
        path = target.split("#", 1)[0]
        if path and not (skill_dir / path).exists():
            broken.append(target)
    add("relative links resolve", not broken, ", ".join(broken))

    for fname in ("evals/evals.json", "evals/trigger-queries.json"):
        p = skill_dir / fname
        if not p.is_file():
            add(f"{fname} parses", False, "missing")
            continue
        try:
            json.loads(p.read_text(encoding="utf-8"))
            add(f"{fname} parses", True)
        except ValueError as e:
            add(f"{fname} parses", False, str(e))

    add("agents/openai.yaml exists", (skill_dir / "agents" / "openai.yaml").is_file())
    return results


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    skills = sorted(p for p in (root / "skills").glob("*") if p.is_dir())
    if not skills:
        print("FAIL no skills found under", root / "skills")
        return 1
    failed = 0
    for sd in skills:
        print(f"== {sd.name}")
        for name, ok, detail in check_skill(sd):
            print(f"  {'PASS' if ok else 'FAIL'} {name}" + (f" ({detail})" if detail and not ok else ""))
            failed += 0 if ok else 1
    print(f"{len(skills)} skills, {failed} failed checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
