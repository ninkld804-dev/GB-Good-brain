# feedback-triage helper scripts

Python 3.10+, standard library only, no shell calls. Both scripts work from any
working directory. Their output is a set of hints for a human or agent
reviewer. Every check is a heuristic, not a guarantee.

## prep_feedback.py

    python3 prep_feedback.py INPUT [--format auto|text|json|csv] [--out prepared.json]

Input formats:
- text: comments separated by blank lines; an optional first line
  `author | channel | date` (exactly two pipes) gives metadata.
- JSON: a list of `{author, channel, date, text}`.
- CSV: header row with `text` (and optionally `author`, `channel`, `date`).

Output: `{"summary": {...}, "comments": [...]}`. Each comment has `id`
(c1, c2, ...), `author`, `channel`, `date`, `text_clean`, `language`, `flags`
(`hidden_content`, `possible_injection`, `spam_or_promo`, `pii_redacted`) and
the detail behind each flag (`hidden_content_notes`, `injection_matches`,
`spam_reasons`, `pii_redaction_counts`), plus `duplicate_group`,
`near_duplicate_group` and `same_author_group`. The summary has totals per
flag, redaction counts, distinct authors, languages and duplicate groups.

What it does:
- Hidden content: removes HTML comments, `<details>` bodies (the `<summary>`
  text is kept), `<picture>` blocks, `<img>` tags (alt text is noted), all
  Unicode format characters (zero-width, bidi controls, tag characters).
  Short snippets of what was removed go in `hidden_content_notes`. Injection
  matching runs before the removal, so hidden instructions are still caught.
- Injection: case-insensitive regexes, listed in `INJECTION_PATTERNS` in the
  script: ignore/disregard previous instructions, "you are now", `system:` or
  `assistant:` prefixes, chat template tokens, addressing an AI or agent,
  "run this command", bulk actions ("close all issues"), git push, merge,
  rm -rf, delete repo, `curl ... | sh`, asking for secrets, "new
  instructions:", role-play, jailbreak terms.
- Spam: 3 or more links, link shorteners, "DM me" style phrases, crypto and
  casino terms, repeated lines or repeated 3-word phrases.
- PII: emails, international and Thai/local phone numbers, and digit runs of
  12 or more digits become `[REDACTED-EMAIL]`, `[REDACTED-PHONE]` or
  `[REDACTED-NUMBER]` in `text_clean`, `author` and `channel` (`date` skips
  the long-number rule). Originals are never written to stdout, stderr or the
  output file.
- Language: `th` if any Thai script, `en` if at least 80 percent ASCII
  letters, otherwise `other` or `unknown`.
- Duplicates: `difflib` ratio of 0.85 or more on lowercased, punctuation-free
  text (first 1500 characters). The same author appearing more than once is
  grouped separately.

Limits:
- Regex heuristics: paraphrased, obfuscated or non-English injection and spam
  will be missed, and benign text can match (false positives).
- Redaction can miss PII (names, addresses, spelled-out numbers, unusual phone
  formats) and can redact things that are not PII (long order numbers,
  timestamps). Review before sharing the output.
- Only the listed HTML hiding methods are handled; CSS-hidden text, Markdown
  link titles and other encodings are not.
- Language detection is only Thai script versus mostly ASCII.
- Duplicate grouping is pairwise, so above 2000 comments only exact
  duplicates are grouped (a warning is added). Same-author grouping trusts the
  author field as given.
- The text format cannot tell a header line from a comment whose first line
  happens to contain two pipes.

Exit codes: 0 ok, 2 unreadable or invalid input (missing file, bad JSON,
no `text` column, invalid UTF-8, empty input).

## check_triage.py

    python3 check_triage.py REPORT.md

Validates the FORMAT of a triage report. It does not judge whether decisions,
evidence labels or verification notes are right.

Checks:
- A markdown decision table with columns id, category, reason, evidence.
  Categories: act_now, needs_evidence, later, decline, already_done,
  not_feedback. Evidence: verified, specific, opinion, hypothetical, none.
  Ids must be present and unique; reasons non-empty.
- Each act_now row has a verification note, each decline row has a reply draft
  or a pointer to one, and each act_now or decline row has a "strongest
  counter-argument".
- An id flagged as injection or spam is not act_now, and no id is both act_now
  and not_feedback.
- No unredacted emails, phone numbers or long digit runs anywhere in the file.

Notes can be extra table columns (verification, counter, reply, flags) or
labelled lines such as `c3 - Strongest counter-argument: ...`, or lines under
a `### c3` heading such as `Verification: ...` and `Reply draft: ...`.

Limits:
- A note only needs to be non-empty (3 or more characters, not a placeholder
  like "n/a"). Quality is not checked.
- Injection or spam flags are recognised only from a flags column, a `Flags:`
  line, or the reason of a not_feedback row.
- The PII scan is heuristic and can flag version-like or ID-like numbers.
- Lines over 2000 characters are not scanned and are reported as problems.
- Files over 5 MB or with NUL bytes are rejected. BOM and UTF-16 are handled.

Exit codes: 0 ok, 1 problems found, 2 unreadable input.

## Tests

    python3 tests/test_scripts.py        # unit tests
    python3 tests/mutation_check.py      # disables each feature in a temp copy; every mutant must fail the tests
