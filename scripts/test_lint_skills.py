#!/usr/bin/env python3
"""Tests for lint_skills.py. Run: python scripts/test_lint_skills.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_skills  # noqa: E402

GOOD = """---
name: demo-skill
description: Does a demo thing. Use when testing.
license: MIT
metadata:
  version: "0.1.0"
---

# demo-skill

See [the evidence](references/evidence.md).
"""


def make_skill(root, name="demo-skill", skill_md=GOOD, evals=True, openai=True):
    d = Path(root) / name
    (d / "references").mkdir(parents=True)
    (d / "SKILL.md").write_text(skill_md, encoding="utf-8")
    (d / "references" / "evidence.md").write_text("Evidence.\n", encoding="utf-8")
    if evals:
        (d / "evals").mkdir()
        (d / "evals" / "evals.json").write_text(json.dumps({"evals": []}), encoding="utf-8")
        (d / "evals" / "trigger-queries.json").write_text("[]", encoding="utf-8")
    if openai:
        (d / "agents").mkdir()
        (d / "agents" / "openai.yaml").write_text("interface: {}\n", encoding="utf-8")
    return d


def failures(skill_dir):
    return [n for n, ok, _ in lint_skills.check_skill(skill_dir) if not ok]


class LintTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def test_good_skill_passes(self):
        self.assertEqual(failures(make_skill(self.root)), [])

    def test_name_mismatch(self):
        d = make_skill(self.root, name="other-name")
        self.assertIn("name matches folder", failures(d))

    def test_long_description(self):
        md = GOOD.replace("Does a demo thing. Use when testing.", "x" * 1025)
        self.assertIn("description <= 1024 chars", failures(make_skill(self.root, skill_md=md)))

    def test_em_dash(self):
        md = GOOD + "\nThis is wrong — really.\n"
        self.assertIn("no em or en dashes", failures(make_skill(self.root, skill_md=md)))

    def test_en_dash_in_reference(self):
        d = make_skill(self.root)
        (d / "references" / "evidence.md").write_text("1–2\n", encoding="utf-8")
        self.assertIn("no em or en dashes", failures(d))

    def test_broken_link(self):
        md = GOOD + "\n[missing](references/nope.md)\n"
        self.assertIn("relative links resolve", failures(make_skill(self.root, skill_md=md)))

    def test_missing_evals(self):
        d = make_skill(self.root, evals=False)
        f = failures(d)
        self.assertIn("evals/evals.json parses", f)
        self.assertIn("evals/trigger-queries.json parses", f)

    def test_missing_openai_yaml(self):
        self.assertIn("agents/openai.yaml exists", failures(make_skill(self.root, openai=False)))

    def test_no_frontmatter(self):
        d = make_skill(self.root, skill_md="# demo-skill\n")
        self.assertIn("frontmatter exists", failures(d))

    def test_main_exit_codes(self):
        make_skill(Path(self.root) / "skills")
        self.assertEqual(lint_skills.main(["x", self.root]), 0)
        make_skill(Path(self.root) / "skills", name="bad-one", skill_md=GOOD)
        self.assertEqual(lint_skills.main(["x", self.root]), 1)


if __name__ == "__main__":
    unittest.main()
