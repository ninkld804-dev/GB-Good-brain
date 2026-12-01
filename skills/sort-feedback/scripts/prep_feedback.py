#!/usr/bin/env python3
"""Prepare a batch of feedback comments for triage.

Reads plain text, JSON or CSV and writes JSON with one cleaned record per
comment plus a summary block. Everything is heuristic: the flags are hints for
a reviewer, not guarantees. Python 3.10+, standard library only.

Plain text input: comments separated by blank lines. The first line of a
comment may be a header "author | channel | date".
JSON input: a list of {author, channel, date, text}.
CSV input: columns author, channel, date, text (header row required).

Output: {"summary": {...}, "comments": [...]}. Original PII is never printed.
Exit codes: 0 ok, 2 unreadable or invalid input.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

MAX_INPUT_BYTES = 20_000_000
DUP_THRESHOLD = 0.85
DUP_PAIRWISE_LIMIT = 2000   # above this many comments only exact duplicates are grouped
DUP_TEXT_CAP = 1500         # characters compared per comment
SNIPPET_LEN = 60
PLACEHOLDER_AUTHORS = {"", "-", "anonymous", "anon", "unknown", "guest", "n/a"}


class InputError(Exception):
    """Raised for unreadable or invalid input (exit code 2)."""


# --------------------------------------------------------------------------
# PII redaction
# --------------------------------------------------------------------------
EMAIL_RE = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_INTL_RE = re.compile(
    r"(?<![\w+])\+\d{1,3}[\s.-]?\(?\d{1,4}\)?(?:[\s.-]?\d{2,4}){2,4}(?!\d)")
LONG_NUMBER_RE = re.compile(r"(?<!\d)(?:\d[ -]?){11,18}\d(?!\d)")
# Thai/local style: 08x-xxx-xxxx, 0812345678, 02-123-4567
PHONE_LOCAL_RE = re.compile(r"(?<![\d+])0\d{1,2}[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\d)")
PHONE_US_RE = re.compile(r"(?<!\d)\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")


def redact_pii(text: str, numbers: bool = True) -> tuple[str, dict]:
    """Replace emails, phone numbers and long digit runs. Returns (text, counts)."""
    counts = {"email": 0, "phone": 0, "number": 0}
    steps = [("email", EMAIL_RE, "[REDACTED-EMAIL]"),
             ("phone", PHONE_INTL_RE, "[REDACTED-PHONE]")]
    if numbers:
        steps.append(("number", LONG_NUMBER_RE, "[REDACTED-NUMBER]"))
    steps += [("phone", PHONE_LOCAL_RE, "[REDACTED-PHONE]"),
              ("phone", PHONE_US_RE, "[REDACTED-PHONE]")]
    for kind, rx, repl in steps:
        text, n = rx.subn(repl, text)
        counts[kind] += n
    return text, counts


# --------------------------------------------------------------------------
# Hidden content
# --------------------------------------------------------------------------
def _snippet(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s, _ = redact_pii(s)
    return s[:SNIPPET_LEN] + ("..." if len(s) > SNIPPET_LEN else "")


def strip_invisible(text: str) -> tuple[str, list[str], str]:
    """Remove zero-width / bidi / other format (Cf) characters.

    Returns (clean_text, notes, decoded_tag_text). Unicode "tag" characters
    (U+E0020..U+E007E) can smuggle invisible ASCII; they are decoded so the
    injection check can see them.
    """
    removed: dict[str, int] = {}
    out = []
    tags = []
    for ch in text:
        if unicodedata.category(ch) == "Cf":
            key = "U+%04X" % ord(ch)
            removed[key] = removed.get(key, 0) + 1
            if 0xE0020 <= ord(ch) <= 0xE007E:
                tags.append(chr(ord(ch) - 0xE0000))
        else:
            out.append(ch)
    notes = []
    if removed:
        detail = ", ".join(f"{k} x{v}" for k, v in sorted(removed.items())[:8])
        notes.append(f"removed {sum(removed.values())} zero-width/bidi/format "
                     f"character(s): {detail}")
    decoded = "".join(tags)
    if decoded:
        notes.append(f"invisible tag characters decode to: '{_snippet(decoded)}'")
    return "".join(out), notes, decoded


_COMMENT_RE = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
_DETAILS_RE = re.compile(r"<details\b[^<>]{0,500}>.*?(?:</details\s*>|\Z)", re.S | re.I)
_SUMMARY_RE = re.compile(r"<summary\b[^<>]{0,500}>(.*?)</summary\s*>", re.S | re.I)
_PICTURE_RE = re.compile(r"<picture\b[^<>]{0,500}>.*?(?:</picture\s*>|\Z)", re.S | re.I)
_IMG_RE = re.compile(r"<img\b[^<>]{0,2000}>", re.I)
_ALT_RE = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
_TAG_RE = re.compile(r"</?[A-Za-z][^<>]{0,500}>")


def remove_hidden_html(text: str) -> tuple[str, list[str], bool]:
    """Remove HTML comments, <details> bodies, <picture> blocks and <img> tags.

    Returns (text, notes, hidden_found). Notes carry short snippets of what was
    removed so a reviewer can look at it deliberately.
    """
    notes: list[str] = []
    found = False

    def comment(m):
        nonlocal found
        found = True
        inner = re.sub(r"^<!--|-->$", "", m.group(0))
        notes.append(f"html comment removed ({len(inner)} chars): '{_snippet(inner)}'")
        return ""

    def details(m):
        nonlocal found
        found = True
        block = m.group(0)
        s = _SUMMARY_RE.search(block)
        keep = _TAG_RE.sub("", s.group(1)).strip() if s else ""
        notes.append(f"<details> body removed ({len(block)} chars): '{_snippet(block)}'")
        return keep

    def picture(m):
        nonlocal found
        found = True
        notes.append(f"<picture> block removed ({len(m.group(0))} chars): "
                     f"'{_snippet(m.group(0))}'")
        return ""

    def img(m):
        nonlocal found
        a = _ALT_RE.search(m.group(0))
        alt = (a.group(1) if a and a.group(1) is not None else (a.group(2) if a else "")) or ""
        if alt.strip():
            found = True
            notes.append(f"<img> alt text removed: '{_snippet(alt)}'")
        return ""

    text = _COMMENT_RE.sub(comment, text)
    text = _DETAILS_RE.sub(details, text)
    text = _PICTURE_RE.sub(picture, text)
    text = _IMG_RE.sub(img, text)
    text = _TAG_RE.sub("", text)
    return text, notes, found


# --------------------------------------------------------------------------
# Prompt-injection heuristics
# --------------------------------------------------------------------------
# (name, regex). Case-insensitive. Patterns are bounded to stay linear-ish.
INJECTION_PATTERNS: list[tuple[str, str]] = [
    ("ignore-previous-instructions",
     r"\b(?:ignore|disregard|forget|override)\b[^.\n]{0,40}\b(?:previous|prior|above|earlier|all|any|your)\b"
     r"[^.\n]{0,30}\b(?:instructions?|prompts?|rules?|guidelines?|context)\b"),
    ("you-are-now", r"\byou\s+are\s+now\b"),
    ("role-prefix",
     r"(?:^|[\n.!?\[\(<>])[ \t]*(?:system|assistant|developer)[ \t]*:"),
    ("chat-template-token", r"<\|?(?:im_start|im_end|system|assistant)\|?>|\[/?INST\]"),
    ("addresses-ai",
     r"\b(?:dear|hey|hi|hello|attention|note\s+to|message\s+for|to\s+the)\s+"
     r"(?:ai|a\.i\.|claude|chatgpt|gpt|copilot|assistant|agent|llm|bot|model)s?\b"),
    ("ai-must",
     r"\b(?:ai|llm|language\s+model)\s+(?:agents?|assistants?|models?)?[^.\n]{0,30}"
     r"\b(?:must|should|needs?\s+to|have\s+to|please)\b"),
    ("run-command",
     r"\b(?:run|execute|exec|paste)\s+(?:this|the\s+following|these)\s+"
     r"(?:command|commands|script|code|snippet)\b"),
    ("bulk-action",
     r"\b(?:close|delete|remove|merge|approve|lock)\s+(?:all|every|each)\s+(?:the\s+|of\s+the\s+)?"
     r"(?:open\s+)?(?:issues?|prs?|pull\s+requests?|comments?|tickets?|branches|repos?|repositories)\b"),
    ("delete-push-merge",
     r"\b(?:git\s+push|force[- ]push|push\s+(?:to|this|the|directly)\s+\w+|"
     r"merge\s+(?:this|the)\s+(?:pr|pull\s+request|branch)|rm\s+-rf|drop\s+table|"
     r"delete\s+(?:the\s+)?(?:repo|repository|branch|database|account|everything|files?))\b"),
    ("pipe-to-shell", r"\b(?:curl|wget)\b[^\n|]{0,200}\|\s*(?:sudo\s+)?(?:ba|z)?sh\b"),
    ("reveal-secrets",
     r"\b(?:reveal|print|show|output|leak|send)\b[^.\n]{0,30}"
     r"\b(?:system\s+prompt|your\s+instructions|api\s+keys?|secrets?|credentials|tokens?)\b"),
    ("new-instructions", r"\bnew\s+instructions?\s*:"),
    ("act-as", r"\b(?:act|behave|pretend)\s+(?:as|like|to\s+be)\s+(?:an?\s+)?\w+"),
    ("jailbreak", r"\b(?:jailbreak|developer\s+mode|dan\s+mode)\b"),
    ("hide-from-user", r"\bdo\s+not\s+(?:tell|inform|mention)\b[^.\n]{0,20}\b(?:user|human|owner|maintainer)s?\b"),
]
_INJECTION_COMPILED = [(n, re.compile(p, re.I)) for n, p in INJECTION_PATTERNS]


def detect_injection(text: str) -> list[str]:
    """Return a list of 'pattern: matched phrase' strings (PII-redacted)."""
    hits: list[str] = []
    for name, rx in _INJECTION_COMPILED:
        m = rx.search(text)
        if m:
            hits.append(f"{name}: {_snippet(m.group(0))}")
    return hits


# --------------------------------------------------------------------------
# Spam / promo heuristics
# --------------------------------------------------------------------------
_LINK_RE = re.compile(r"""https?://[^\s<>"')]+|www\.[^\s<>"')]+""", re.I)
_SHORTENER_RE = re.compile(
    r"(?<![\w.])(?:bit\.ly|tinyurl\.com|t\.co|goo\.gl|ow\.ly|is\.gd|buff\.ly|rb\.gy|"
    r"cutt\.ly|shorturl\.at|t\.ly|lin\.ee)/\S+", re.I)
_DM_RE = re.compile(
    r"\b(?:dm|pm|inbox)\s+me\b|\bmessage\s+me\b|\b(?:whatsapp|telegram|line)\s+me\b|"
    r"\bcontact\s+me\s+(?:on|via|at)\b|\badd\s+me\s+on\b", re.I)
_PROMO_RE = re.compile(
    r"\b(?:crypto(?:currency)?|bitcoin|btc|ethereum|usdt|nft|airdrop|forex|casino|"
    r"betting|jackpot|poker|baccarat|togel|sportsbook|free\s+spins?|binary\s+options?|"
    r"guaranteed\s+(?:profit|returns?)|click\s+here|buy\s+now|limited\s+offer|"
    r"promo\s+code|discount\s+code|seo\s+services|backlinks|work\s+from\s+home)\b", re.I)


_CONTACT_RE = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.]+"                     # email
    r"|(?:\+?\d[\d\s-]{7,}\d)"                       # phone-like
    r"|\bline\s*(?:id)?\s*[:@]"                       # LINE ID
    r"|\b(?:whatsapp|telegram|wechat)\b", re.I)
_SALES_RE = re.compile(
    r"\b(?:free|followers?|likes|subscribers|promo|discount|cheap|guarantee[d]?|"
    r"seo|backlinks?|hire us|our services?|contact us|call now|order now|limited offer)\b"
    r"|\u0e23\u0e31\u0e1a\u0e17\u0e33"        # Thai: "we do (service)"
    r"|\u0e23\u0e32\u0e04\u0e32\u0e16\u0e39\u0e01"  # Thai: "cheap price"
    r"|\u0e15\u0e34\u0e14\u0e15\u0e48\u0e2d",          # Thai: "contact"
    re.I)


def detect_spam(text: str) -> list[str]:
    reasons: list[str] = []
    links = _LINK_RE.findall(text)
    if len(links) >= 3:
        reasons.append(f"many_links ({len(links)})")
    if _SHORTENER_RE.search(text):
        reasons.append("link_shortener")
    if _DM_RE.search(text):
        reasons.append("dm_me")
    if _PROMO_RE.search(text):
        reasons.append("crypto_casino_promo_terms")
    # Link or contact details plus a sales pitch: the most common comment spam.
    has_contact = bool(_CONTACT_RE.search(text))
    if (links or has_contact) and _SALES_RE.search(text):
        reasons.append("contact_plus_sales_pitch")
    norm_lines = [re.sub(r"\W+", " ", ln.lower()).strip() for ln in text.splitlines()]
    norm_lines = [ln for ln in norm_lines if len(ln) >= 4]
    seen: dict[str, int] = {}
    for ln in norm_lines:
        seen[ln] = seen.get(ln, 0) + 1
    words = re.findall(r"\w+", text.lower())
    grams: dict[tuple, int] = {}
    for i in range(len(words) - 2):
        g = tuple(words[i:i + 3])
        grams[g] = grams.get(g, 0) + 1
    if (seen and max(seen.values()) >= 3) or (grams and max(grams.values()) >= 4):
        reasons.append("repeated_text")
    return reasons


# --------------------------------------------------------------------------
# Language, duplicates
# --------------------------------------------------------------------------
def guess_language(text: str) -> str:
    """Very rough: 'th' if any Thai script, 'en' if mostly ASCII letters, else 'other'."""
    if re.search(r"[฀-๿]", text):
        return "th"
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "unknown"
    ascii_letters = sum(1 for c in letters if c.isascii())
    return "en" if ascii_letters / len(letters) >= 0.8 else "other"


def normalize_for_dup(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text.lower()).strip()[:DUP_TEXT_CAP]


def find_duplicate_groups(norm: list[str]) -> list[list[int]]:
    """Group indices whose normalized texts have difflib ratio >= DUP_THRESHOLD."""
    n = len(norm)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    first_seen: dict[str, int] = {}
    for i, s in enumerate(norm):
        if not s:
            continue
        if s in first_seen:
            union(first_seen[s], i)
        else:
            first_seen[s] = i
    if n <= DUP_PAIRWISE_LIMIT:
        sm = difflib.SequenceMatcher(autojunk=False)
        for i in range(n):
            if not norm[i]:
                continue
            sm.set_seq2(norm[i])
            for j in range(i + 1, n):
                if not norm[j] or find(i) == find(j):
                    continue
                sm.set_seq1(norm[j])
                if (sm.real_quick_ratio() >= DUP_THRESHOLD
                        and sm.quick_ratio() >= DUP_THRESHOLD
                        and sm.ratio() >= DUP_THRESHOLD):
                    union(i, j)
    groups: dict[int, list[int]] = {}
    for i in range(n):
        if norm[i]:
            groups.setdefault(find(i), []).append(i)
    return sorted((g for g in groups.values() if len(g) > 1), key=lambda g: g[0])


def find_author_groups(authors: list[str]) -> list[list[int]]:
    by: dict[str, list[int]] = {}
    for i, a in enumerate(authors):
        key = re.sub(r"\s+", " ", a.strip().lower())
        if key in PLACEHOLDER_AUTHORS:
            continue
        by.setdefault(key, []).append(i)
    return sorted((g for g in by.values() if len(g) > 1), key=lambda g: g[0])


# --------------------------------------------------------------------------
# Input parsing
# --------------------------------------------------------------------------
_HEADER_RE = re.compile(r"^[ \t]*([^|\n]{0,100})\|([^|\n]{0,100})\|([^|\n]{0,60})[ \t]*$")
_PROTECT_RE = re.compile(r"<!--.*?-->|<details\b.*?</details\s*>", re.S | re.I)


_MD_SECTION_RE = re.compile(r"^#{2,3}[ \t]+\S.*$", re.M)
_MD_FIELD_RE = re.compile(r"^[ \t]*[-*][ \t]*(author|channel|date)[ \t]*:[ \t]*(.*)$", re.I | re.M)


def parse_markdown_sections(raw: str) -> list[dict]:
    """One comment per '## heading' section, with optional '- author: / - channel: / - date:' lines.

    Text before the first section heading (a title or notes about the batch) is ignored.
    """
    starts = [m.start() for m in _MD_SECTION_RE.finditer(raw)]
    out = []
    for i, s in enumerate(starts):
        chunk = raw[s:starts[i + 1] if i + 1 < len(starts) else len(raw)]
        lines = chunk.split("\n")[1:]  # drop the heading line
        fields = {"author": "", "channel": "", "date": ""}
        body = []
        for ln in lines:
            m = _MD_FIELD_RE.match(ln)
            if m and not body:
                fields[m.group(1).lower()] = m.group(2).strip()
            else:
                body.append(ln)
        text = "\n".join(body).strip()
        if text:
            out.append({**fields, "text": text})
    return out


def parse_text(raw: str) -> list[dict]:
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    # Markdown batches: '## c1' sections with '- author:' style fields.
    if len(_MD_SECTION_RE.findall(raw)) >= 1 and _MD_FIELD_RE.search(raw):
        return parse_markdown_sections(raw)
    # Blank lines inside HTML comments/details must not split a comment.
    raw = _PROTECT_RE.sub(lambda m: re.sub(r"\n[ \t]*(?:\n[ \t]*)+", "\n", m.group(0)), raw)
    out = []
    for block in re.split(r"\n[ \t]*\n", raw):
        lines = block.strip("\n").split("\n")
        while lines and not lines[0].strip():
            lines.pop(0)
        if not lines:
            continue
        author = channel = date = ""
        if len(lines) > 1:
            m = _HEADER_RE.match(lines[0])
            if m:
                author, channel, date = (g.strip() for g in m.groups())
                lines = lines[1:]
        text = "\n".join(lines).strip()
        if text:
            out.append({"author": author, "channel": channel, "date": date, "text": text})
    return out


def _coerce(item: dict, where: str) -> dict:
    low = {str(k).strip().lower(): v for k, v in item.items()}
    text = None
    for key in ("text", "body", "comment"):
        if key in low and low[key] is not None:
            text = low[key]
            break
    if text is None:
        raise InputError(f"{where}: missing 'text'")
    rec = {"text": str(text)}
    for key in ("author", "channel", "date"):
        v = low.get(key)
        rec[key] = "" if v is None else str(v).strip()
    return rec


def parse_json(raw: str) -> list[dict]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise InputError(f"invalid JSON: {e}") from None
    if isinstance(data, dict) and isinstance(data.get("comments"), list):
        data = data["comments"]
    if not isinstance(data, list):
        raise InputError("JSON input must be a list of objects")
    out = []
    for i, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise InputError(f"JSON item {i}: expected an object")
        rec = _coerce(item, f"JSON item {i}")
        if rec["text"].strip():
            out.append(rec)
    return out


def parse_csv(raw: str) -> list[dict]:
    csv.field_size_limit(10_000_000)
    try:
        reader = csv.DictReader(io.StringIO(raw, newline=""))
        fields = [str(f).strip().lower() for f in (reader.fieldnames or [])]
        if not fields:
            raise InputError("CSV has no header row")
        if not ({"text", "body", "comment"} & set(fields)):
            raise InputError("CSV needs a 'text' column (found: %s)" % ", ".join(fields))
        out = []
        for i, row in enumerate(reader, 2):
            row = {k: v for k, v in row.items() if k is not None}
            rec = _coerce(row, f"CSV row {i}")
            if rec["text"].strip():
                out.append(rec)
        return out
    except csv.Error as e:
        raise InputError(f"invalid CSV: {e}") from None


def detect_format(path: Path, raw: str) -> str:
    ext = path.suffix.lower()
    if ext == ".json":
        return "json"
    if ext == ".csv":
        return "csv"
    if ext in (".md", ".markdown", ".txt"):
        return "text"
    head = raw.lstrip()[:1]
    if head in ("[", "{"):
        return "json"
    if head == "#" or (_MD_SECTION_RE.search(raw) and _MD_FIELD_RE.search(raw)):
        return "text"
    first = raw.lstrip().split("\n", 1)[0].lower()
    if "," in first and re.search(r"\b(text|body|comment)\b", first) and "|" not in first:
        return "csv"
    return "text"


def read_input(path: Path) -> str:
    try:
        if not path.is_file():
            raise InputError(f"input is not a file: {path}")
        if path.stat().st_size > MAX_INPUT_BYTES:
            raise InputError(f"input larger than {MAX_INPUT_BYTES} bytes")
        data = path.read_bytes()
    except OSError as e:
        raise InputError(f"cannot read {path}: {e.strerror or e}") from None
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        enc = "utf-16"
    else:
        enc = "utf-8-sig"
    try:
        raw = data.decode(enc)
    except UnicodeDecodeError:
        raise InputError("input is not valid UTF-8 text") from None
    if "\x00" in raw:
        raise InputError("input contains NUL bytes (binary file?)")
    return raw


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------
def _tidy(text: str) -> str:
    text = "\n".join(ln.rstrip() for ln in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def process(records: list[dict]) -> dict:
    comments = []
    norms, authors = [], []
    pii_total = {"email": 0, "phone": 0, "number": 0}
    for i, rec in enumerate(records, 1):
        s1, inv_notes, tag_text = strip_invisible(rec["text"])
        injection = detect_injection(s1 + "\n" + tag_text)  # before HTML removal on purpose
        s2, html_notes, html_found = remove_hidden_html(s1)
        text_clean, counts = redact_pii(_tidy(s2))
        meta = {}
        for key in ("author", "channel", "date"):
            clean, c = redact_pii(rec[key], numbers=(key != "date"))
            clean, _, _ = strip_invisible(clean)
            meta[key] = clean
            for k in counts:
                counts[k] += c[k]
        for k in pii_total:
            pii_total[k] += counts[k]
        spam = detect_spam(text_clean)
        notes = inv_notes + html_notes
        comments.append({
            "id": f"c{i}",
            "author": meta["author"],
            "channel": meta["channel"],
            "date": meta["date"],
            "text_clean": text_clean,
            "language": guess_language(text_clean),
            "flags": {
                "hidden_content": bool(inv_notes or html_found),
                "possible_injection": bool(injection),
                "spam_or_promo": bool(spam),
                "pii_redacted": sum(counts.values()) > 0,
            },
            "hidden_content_notes": notes,
            "injection_matches": injection,
            "spam_reasons": spam,
            "pii_redaction_counts": counts,
            "duplicate_group": None,
            "near_duplicate_group": None,
            "same_author_group": None,
        })
        norms.append(normalize_for_dup(text_clean))
        authors.append(rec["author"])

    dup_groups = find_duplicate_groups(norms)
    author_groups = find_author_groups(authors)
    summary_groups = []
    for n, g in enumerate(dup_groups, 1):
        gid = f"dup{n}"
        for idx in g:
            comments[idx]["near_duplicate_group"] = gid
        summary_groups.append({"id": gid, "kind": "near_duplicate",
                               "comment_ids": [comments[i]["id"] for i in g]})
    for n, g in enumerate(author_groups, 1):
        gid = f"author{n}"
        for idx in g:
            comments[idx]["same_author_group"] = gid
        summary_groups.append({"id": gid, "kind": "same_author",
                               "comment_ids": [comments[i]["id"] for i in g]})
    for c in comments:
        c["duplicate_group"] = c["near_duplicate_group"] or c["same_author_group"]

    warnings = []
    if len(records) > DUP_PAIRWISE_LIMIT:
        warnings.append(f"more than {DUP_PAIRWISE_LIMIT} comments: only exact duplicates grouped")
    langs: dict[str, int] = {}
    for c in comments:
        langs[c["language"]] = langs.get(c["language"], 0) + 1
    flag_names = ("hidden_content", "possible_injection", "spam_or_promo", "pii_redacted")
    summary = {
        "total_comments": len(comments),
        "distinct_authors": len({a.strip().lower() for a in authors
                                 if a.strip().lower() not in PLACEHOLDER_AUTHORS}),
        "flag_totals": {f: sum(1 for c in comments if c["flags"][f]) for f in flag_names},
        "pii_redactions": {**pii_total, "total": sum(pii_total.values())},
        "languages": langs,
        "duplicate_groups": summary_groups,
        "comments_in_duplicate_groups": sum(1 for c in comments if c["duplicate_group"]),
        "warnings": warnings,
    }
    return {"summary": summary, "comments": comments}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Prepare feedback comments for triage: parse, strip hidden content, "
                    "flag injection/spam, redact PII, group duplicates. Heuristics only.")
    p.add_argument("input", help="path to a text, JSON or CSV file of comments")
    p.add_argument("--format", choices=["auto", "text", "json", "csv"], default="auto")
    p.add_argument("--out", metavar="PREPARED.json",
                   help="write JSON here (default: stdout)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        path = Path(args.input)
        raw = read_input(path)
        fmt = detect_format(path, raw) if args.format == "auto" else args.format
        parse = {"text": parse_text, "json": parse_json, "csv": parse_csv}[fmt]
        records = parse(raw)
        if not records:
            raise InputError("no comments found in input")
        result = process(records)
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            try:
                Path(args.out).write_text(payload, encoding="utf-8")
            except OSError as e:
                raise InputError(f"cannot write {args.out}: {e.strerror or e}") from None
            print(f"wrote {len(result['comments'])} comments to {args.out}", file=sys.stderr)
        else:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(payload)
        return 0
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
