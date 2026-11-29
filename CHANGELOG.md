# Changelog

Newest first.

## 0.1.0: 2026-11-29

Initial release of the good-brain collection with one skill, feedback-triage.

Added
- `feedback-triage`: sorts community feedback into `act_now`, `needs_evidence`, `later`, `decline`, `already_done`, `acknowledge` and `not_feedback`, after checking each claim against the project.
- `prep_feedback.py` and `check_triage.py` (Python 3.10+, standard library only), a report template, and 50 unit tests with a mutation check (27 of 27 mutants killed).
- Plugin manifests for Claude Code, Codex, Cursor, Antigravity, Gemini CLI and pi, and a CI workflow on Python 3.10 and 3.12.

Fixes made after the first blind eval
- Added the `acknowledge` category for praise and thanks.
- Reply drafts carry a label ("cN reply draft") that the checker matches to a row.
- Thai reply guidance: use the owner's polite particle, or ask.
- Claims about behavior that cannot be reproduced from files (for example what a model says) are tried by running the project, and otherwise go to `needs_evidence`.
- The Verification column holds the exact step or command to run.
- Replies acknowledge the problem before explaining a decision.

Tests
- Blind eval, 10 cases, one grader: 80 of 82 assertions with the skill against 61 of 82 without; 53 of 55 against 46 of 55 excluding format checks; 0 factual errors against 4.
