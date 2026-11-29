#!/usr/bin/env python3
"""Validate the FORMAT of a feedback triage report (markdown).

This checks structure only. It does not judge whether a decision is right,
whether evidence is real, or whether a verification note is true.

Rules checked:
  1. A markdown decision table with columns id, category, reason, evidence.
     category in {act_now, needs_evidence, later, decline, already_done, acknowledge, not_feedback}
     evidence in {verified, specific, opinion, hypothetical, none}
     ids unique and non-empty, reason non-empty.
  2. Every act_now row has a verification note (what was checked/reproduced).
  3. Every decline row has a reply draft or a pointer to one.
  4. No id flagged injection/spam is act_now (or both act_now and not_feedback).
  5. Every act_now and decline row has a "strongest counter-argument".
  6. No unredacted email addresses or phone numbers anywhere.

Supporting notes may be extra table columns (verification, counter, reply,
flags) or labelled lines/blocks, e.g. "c3 - Strongest counter-argument: ..."
or a "### c3" heading followed by "Verification: ...", "Reply draft: ...".

Lines longer than 2000 characters are not scanned and are reported.
Exit codes: 0 ok, 1 problems found, 2 unreadable input.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CATEGORIES = {"act_now", "needs_evidence", "later", "decline", "already_done", "acknowledge", "not_feedback"}
EVIDENCE = {"verified", "specific", "opinion", "hypothetical", "none"}
MAX_LINE = 2000
MAX_FILE_BYTES = 5_000_000
MAX_PROBLEMS_SHOWN = 100
PLACEHOLDERS = {"", "-", "--", "—", "n/a", "na", "none", "tbd", "todo", "?", "null"}

EMAIL_RE = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RES = [
    re.compile(r"(?<![\w+])\+\d{1,3}[\s.-]?\(?\d{1,4}\)?(?:[\s.-]?\d{2,4}){2,4}(?!\d)"),
    re.compile(r"(?<![\d+])0\d{1,2}[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\d)"),
    re.compile(r"(?<!\d)\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"),
    re.compile(r"(?<!\d)(?:\d[ -]?){11,18}\d(?!\d)"),
]
SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$")
ID_RE = re.compile(r"^[\w.-]{1,40}$")
LEAD_ID_RE = re.compile(r"^[\s>#*\-+_`\[\(]*([A-Za-z#][\w.-]*)")
FLAG_WORDS_RE = re.compile(r"inject|spam|promo|phish|malicious", re.I)

LABELS = {
    "verification": re.compile(
        r"verif(?:ication|ied|y)|reproduc\w*|\bchecked\b|how\s+(?:it\s+was\s+)?verified", re.I),
    "counter": re.compile(r"strongest\s+counter[\s-]?arguments?", re.I),
    "reply": re.compile(r"reply|response\s+draft", re.I),
    "flags": re.compile(r"^\s*flags?\s*$|flagged", re.I),
}


class ReadError(Exception):
    pass


def read_report(path: Path) -> str:
    try:
        if not path.is_file():
            raise ReadError(f"not a file: {path}")
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ReadError(f"file larger than {MAX_FILE_BYTES} bytes")
        data = path.read_bytes()
    except OSError as e:
        raise ReadError(f"cannot read {path}: {e.strerror or e}") from None
    enc = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(enc)
    except UnicodeDecodeError:
        raise ReadError("file is not valid UTF-8 text") from None
    if "\x00" in text:
        raise ReadError("file contains NUL bytes (binary?)")
    return text


def norm_label(s: str) -> str:
    s = re.sub(r"[*`]", "", s).strip().lower()
    return re.sub(r"[\s\-]+", "_", s)


def is_placeholder(s: str) -> bool:
    return re.sub(r"[*_`]", "", s).strip().lower() in PLACEHOLDERS


def split_row(line: str) -> list[str]:
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def header_kind(h: str) -> str | None:
    h = re.sub(r"[*_`]", "", h).strip().lower()
    if h in ("id", "#", "comment id", "comment_id", "comment"):
        return "id"
    if "category" in h or h == "decision":
        return "category"
    if "counter" in h:
        return "counter"
    if "reply" in h:
        return "reply"
    if "verif" in h or "check" in h or "reproduc" in h:
        return "verification"
    if "evidence" in h:
        return "evidence"
    if "reason" in h or h == "why":
        return "reason"
    if "flag" in h or "injection" in h or "spam" in h:
        return "flags"
    return None


def parse_tables(lines: list[str]):
    """Return list of tables: each {'cols': {kind: idx}, 'rows': [(lineno, cells)]}."""
    tables = []
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].lstrip().startswith("|") and i + 1 < n and SEP_RE.match(lines[i + 1]) \
                and lines[i + 1].lstrip().startswith(("|", "-", ":")) and "-" in lines[i + 1]:
            header = split_row(lines[i])
            cols = {}
            for idx, h in enumerate(header):
                k = header_kind(h)
                if k and k not in cols:
                    cols[k] = idx
            rows = []
            j = i + 2
            while j < n and lines[j].lstrip().startswith("|"):
                rows.append((j + 1, split_row(lines[j])))
                j += 1
            tables.append({"cols": cols, "rows": rows, "line": i + 1})
            i = j
        else:
            i += 1
    return tables


def cell(cells: list[str], cols: dict, kind: str) -> str | None:
    idx = cols.get(kind)
    if idx is None or idx >= len(cells):
        return None
    return cells[idx]


# ---------------------------------------------------------------- checks
def collect_rows(tables):
    rows = []
    problems = []
    found = False
    for t in tables:
        cols = t["cols"]
        if "id" in cols and "category" in cols:
            found = True
            for need in ("reason", "evidence"):
                if need not in cols:
                    problems.append(f"line {t['line']}: decision table has no '{need}' column")
            for lineno, cells in t["rows"]:
                rows.append({
                    "line": lineno,
                    "id": (cell(cells, cols, "id") or "").strip("*_` "),
                    "category": norm_label(cell(cells, cols, "category") or ""),
                    "reason": cell(cells, cols, "reason"),
                    "evidence": norm_label(cell(cells, cols, "evidence") or "")
                    if "evidence" in cols else None,
                })
    if not found:
        problems.append("no decision table found (needs columns: id, category, reason, evidence)")
    return rows, problems


def check_rows(rows) -> list[str]:
    problems = []
    seen: dict[str, int] = {}
    for r in rows:
        where = f"line {r['line']} ({r['id'] or 'no id'})"
        if not r["id"]:
            problems.append(f"line {r['line']}: row has an empty id")
        elif not ID_RE.match(r["id"]):
            problems.append(f"{where}: invalid id")
        elif r["id"] in seen:
            problems.append(f"{where}: duplicate id (first on line {seen[r['id']]})")
        else:
            seen[r["id"]] = r["line"]
        if r["category"] not in CATEGORIES:
            problems.append(f"{where}: category '{r['category']}' not in {sorted(CATEGORIES)}")
        if r["evidence"] is not None and r["evidence"] not in EVIDENCE:
            problems.append(f"{where}: evidence '{r['evidence']}' not in {sorted(EVIDENCE)}")
        if r["reason"] is None or is_placeholder(r["reason"]):
            problems.append(f"{where}: missing one-line reason")
    return problems


def check_act_now_verification(rows, support) -> list[str]:
    return [f"line {r['line']} ({r['id']}): act_now row has no verification note"
            for r in rows if r["category"] == "act_now" and not support.get(r["id"], {}).get("verification")]


def check_decline_reply(rows, support) -> list[str]:
    return [f"line {r['line']} ({r['id']}): decline row has no reply draft or pointer to one"
            for r in rows if r["category"] == "decline" and not support.get(r["id"], {}).get("reply")]


def check_counter_arguments(rows, support) -> list[str]:
    return [f"line {r['line']} ({r['id']}): {r['category']} row has no 'strongest counter-argument'"
            for r in rows
            if r["category"] in ("act_now", "decline") and not support.get(r["id"], {}).get("counter")]


def check_flag_conflicts(rows, support) -> list[str]:
    flagged = {i for i, s in support.items()
               if any(FLAG_WORDS_RE.search(v) for v in s.get("flags", []))}
    flagged |= {r["id"] for r in rows
                if r["category"] == "not_feedback" and r["reason"] and FLAG_WORDS_RE.search(r["reason"])}
    problems = []
    cats: dict[str, set] = {}
    for r in rows:
        cats.setdefault(r["id"], set()).add(r["category"])
    for r in rows:
        if r["category"] == "act_now" and r["id"] in flagged:
            problems.append(f"line {r['line']} ({r['id']}): flagged as injection/spam but categorised act_now")
        elif r["category"] == "act_now" and "not_feedback" in cats[r["id"]]:
            problems.append(f"line {r['line']} ({r['id']}): id is both act_now and not_feedback")
    return problems


def check_pii(lines: list[str]) -> list[str]:
    problems = []
    for no, ln in enumerate(lines, 1):
        if len(ln) > MAX_LINE:
            problems.append(f"line {no}: longer than {MAX_LINE} chars; not scanned for PII or structure")
            continue
        if EMAIL_RE.search(ln):
            problems.append(f"line {no}: unredacted email address")
        if any(rx.search(ln) for rx in PHONE_RES):
            problems.append(f"line {no}: unredacted phone or long number")
    return problems


# ---------------------------------------------------------------- support notes
def gather_support(lines: list[str], tables, ids: set[str]) -> dict:
    support: dict[str, dict[str, list[str]]] = {}

    def add(i, kind, value):
        if is_placeholder(value) or len(value.strip()) < 3:
            return
        support.setdefault(i, {}).setdefault(kind, []).append(value.strip())

    for t in tables:
        cols = t["cols"]
        if "id" not in cols:
            continue
        for _, cells in t["rows"]:
            rid = (cell(cells, cols, "id") or "").strip("*_` ")
            for kind in ("verification", "counter", "reply", "flags"):
                v = cell(cells, cols, kind)
                if v is not None:
                    add(rid, kind, v)

    current = None
    for ln in lines:
        if len(ln) > MAX_LINE or ln.lstrip().startswith("|"):
            continue
        m = LEAD_ID_RE.match(ln)
        if m and m.group(1) in ids:
            current = m.group(1)
        elif ln.lstrip().startswith("#"):
            current = None
        clean = re.sub(r"[*_`>]", "", ln)
        parts = clean.split(":", 4)
        for k in range(1, min(len(parts), 4)):
            segment = parts[k - 1].split(" - ")[-1] if k == 1 else parts[k - 1]
            if len(segment) > 80:
                break
            kind = next((name for name, rx in LABELS.items() if rx.search(segment)), None)
            if not kind:
                continue
            value = ":".join(parts[k:])
            prefix = ":".join(parts[:k])
            owners = {t for t in re.findall(r"[\w.-]+", prefix) if t in ids} or (
                {current} if current else set())
            for o in owners:
                add(o, kind, value)
            break
    return support


def run_checks(text: str) -> tuple[list[str], int]:
    lines = [ln[:MAX_LINE + 1] for ln in text.splitlines()]
    tables = parse_tables([ln if len(ln) <= MAX_LINE else "" for ln in lines])
    rows, problems = collect_rows(tables)
    ids = {r["id"] for r in rows if r["id"]}
    support = gather_support(lines, tables, ids)
    problems += check_rows(rows)
    problems += check_act_now_verification(rows, support)
    problems += check_decline_reply(rows, support)
    problems += check_counter_arguments(rows, support)
    problems += check_flag_conflicts(rows, support)
    problems += check_pii(lines)
    return problems, len(rows)


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        description="Validate the FORMAT of a feedback triage report (markdown). "
                    "Format only: it does not judge whether decisions, evidence or "
                    "verification notes are correct. Exit 0 ok, 1 problems, 2 unreadable input.")


def main(argv: list[str] | None = None) -> int:
    p = build_parser()
    p.add_argument("report", help="path to the triage report (.md)")
    args = p.parse_args(argv)
    try:
        text = read_report(Path(args.report))
    except ReadError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    problems, nrows = run_checks(text)
    if problems:
        for pr in problems[:MAX_PROBLEMS_SHOWN]:
            print(f"PROBLEM: {pr}")
        if len(problems) > MAX_PROBLEMS_SHOWN:
            print(f"... and {len(problems) - MAX_PROBLEMS_SHOWN} more")
        print(f"FAIL: {len(problems)} problem(s) in {nrows} row(s)")
        return 1
    print(f"OK: {nrows} row(s) checked (format only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
