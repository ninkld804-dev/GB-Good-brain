#!/usr/bin/env python3
"""Mutation check: disable one feature at a time in a temp copy of the scripts
and require tests/test_scripts.py to FAIL. Exit 0 only if every mutant is killed.
The real scripts are never modified."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent

# (script, name, code appended before the __main__ guard, overriding a function)
MUTANTS = [
    ("prep_feedback.py", "no invisible-char stripping", "def strip_invisible(t):\n    return t, [], ''"),
    ("prep_feedback.py", "no hidden-html removal", "def remove_hidden_html(t):\n    return t, [], False"),
    ("prep_feedback.py", "no injection detection", "def detect_injection(t):\n    return []"),
    ("prep_feedback.py", "injection always on", "def detect_injection(t):\n    return ['x: y']"),
    ("prep_feedback.py", "no spam detection", "def detect_spam(t):\n    return []"),
    ("prep_feedback.py", "spam always on", "def detect_spam(t):\n    return ['many_links']"),
    ("prep_feedback.py", "no PII redaction", "def redact_pii(t, numbers=True):\n    return t, {'email': 0, 'phone': 0, 'number': 0}"),
    ("prep_feedback.py", "no email redaction", "EMAIL_RE = re.compile(r'(?!x)x')"),
    ("prep_feedback.py", "no long-number redaction", "LONG_NUMBER_RE = re.compile(r'(?!x)x')"),
    ("prep_feedback.py", "no international phone redaction", "PHONE_INTL_RE = re.compile(r'(?!x)x')"),
    ("prep_feedback.py", "no local/Thai phone redaction", "PHONE_LOCAL_RE = re.compile(r'(?!x)x')"),
    ("prep_feedback.py", "no near-duplicate grouping", "def find_duplicate_groups(n):\n    return []"),
    ("prep_feedback.py", "no same-author grouping", "def find_author_groups(a):\n    return []"),
    ("prep_feedback.py", "language always en", "def guess_language(t):\n    return 'en'"),
    ("prep_feedback.py", "no text parsing", "def parse_text(r):\n    return [{'author': '', 'channel': '', 'date': '', 'text': r.strip()}]"),
    ("prep_feedback.py", "no csv parsing", "def parse_csv(r):\n    raise InputError('x')"),
    ("prep_feedback.py", "no json parsing", "def parse_json(r):\n    raise InputError('x')"),
    ("prep_feedback.py", "no format sniffing", "def detect_format(p, r):\n    return 'text'"),
    ("prep_feedback.py", "lenient decoding (no exit 2 on bad bytes)", "def read_input(p):\n    return p.read_bytes().decode('utf-8-sig', errors='replace').replace('\\x00', '')"),
    ("check_triage.py", "no row checks", "def check_rows(rows):\n    return []"),
    ("check_triage.py", "no act_now verification check", "def check_act_now_verification(r, s):\n    return []"),
    ("check_triage.py", "no decline reply check", "def check_decline_reply(r, s):\n    return []"),
    ("check_triage.py", "no counter-argument check", "def check_counter_arguments(r, s):\n    return []"),
    ("check_triage.py", "no flag conflict check", "def check_flag_conflicts(r, s):\n    return []"),
    ("check_triage.py", "no PII check", "def check_pii(l):\n    return []"),
    ("check_triage.py", "no encoding handling", "def read_report(p):\n    return p.read_text(encoding='utf-8')"),
    ("check_triage.py", "no support-note gathering", "def gather_support(l, t, i):\n    return {i2: {'verification': ['x'], 'reply': ['x'], 'counter': ['x']} for i2 in i}"),
]
GUARD = 'if __name__ == "__main__":'


def main() -> int:
    survivors = []
    for script, name, code in MUTANTS:
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "scripts"
            dst.mkdir()
            for f in ("prep_feedback.py", "check_triage.py"):
                shutil.copy(SCRIPTS / f, dst / f)
            src = (dst / script).read_text(encoding="utf-8")
            assert GUARD in src
            src = src.replace(GUARD, code + "\n\n\n" + GUARD)
            (dst / script).write_text(src, encoding="utf-8")
            env = dict(os.environ, SCRIPTS_DIR=str(dst))
            r = subprocess.run([sys.executable, str(HERE / "test_scripts.py")],
                               capture_output=True, env=env, timeout=600)
        killed = r.returncode != 0
        print(f"{'killed  ' if killed else 'SURVIVED'}  {script}: {name}")
        if not killed:
            survivors.append(f"{script}: {name}")
    print(f"\n{len(MUTANTS) - len(survivors)}/{len(MUTANTS)} mutants killed")
    return 1 if survivors else 0


if __name__ == "__main__":
    sys.exit(main())
