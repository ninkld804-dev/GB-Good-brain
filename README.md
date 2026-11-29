# GB-Good-Brain

Skills that help an AI agent think well about input: take good feedback, push back on weak feedback.

[![CI](https://github.com/ninkld804-dev/gb-good-brain/actions/workflows/good-brain-checks.yml/badge.svg)](https://github.com/ninkld804-dev/gb-good-brain/actions/workflows/good-brain-checks.yml)
![version 0.1.0](https://img.shields.io/badge/version-0.1.0-informational)
![MIT license](https://img.shields.io/badge/license-MIT-green)
[![Agent Skill](https://img.shields.io/badge/format-Agent%20Skill-blueviolet)](https://agentskills.io)

good-brain is a collection of [Agent Skills](https://agentskills.io) for Claude Code, Codex, Cursor, Gemini CLI and other agents. Each skill covers one habit of good thinking. The collection has one skill so far.

## Skills

| Skill | What it does | Status |
|---|---|---|
| [feedback-triage](skills/feedback-triage/SKILL.md) | Sorts a batch of community feedback (Reddit, Facebook, X, GitHub issues, emails) into what to act on, what needs evidence, what to decline and what is not feedback, after checking each claim against the project. Drafts short replies. | 0.1.0 |

## Quick start

```
npx skills add ninkld804-dev/gb-good-brain --global --agent '*'
```

Then paste or attach your comments and ask:

> Here are comments about my project. Which should I act on, which need evidence, which should I decline, and which are not feedback? Draft short replies where useful.

Other ways to install are [below](#install).

## Install

The skills follow the open [Agent Skills](https://agentskills.io) format, so any tool that reads `SKILL.md` can use them. The repo also ships plugin manifests for the tools below. No skill here uses custom subagents.

### Any agent (skills CLI)

```
npx skills add ninkld804-dev/gb-good-brain --global --agent '*'
```

Use `--agent codex`, `cursor`, `antigravity`, `gemini-cli` or another agent name for a single tool. Drop `--global` to install into the current project only.

<details>
<summary>Claude Code</summary>

```
/plugin marketplace add ninkld804-dev/gb-good-brain
/plugin install good-brain@good-brain
```

</details>

<details>
<summary>OpenAI Codex</summary>

```
codex plugin marketplace add ninkld804-dev/gb-good-brain
```

Then install good-brain from the Plugins Directory.

</details>

<details>
<summary>Cursor</summary>

Add this repo as a plugin marketplace in Cursor and install good-brain. The manifest is `.cursor-plugin/plugin.json`. Skill only: copy `skills/feedback-triage/` into `.cursor/skills/` or `~/.cursor/skills/`.

</details>

<details>
<summary>Google Antigravity</summary>

```
git clone https://github.com/ninkld804-dev/gb-good-brain
agy plugin install ./good-brain
```

Skill only: copy `skills/feedback-triage/` into `.agents/skills/` (workspace) or `~/.gemini/config/skills/` (global).

</details>

<details>
<summary>Gemini CLI</summary>

```
gemini extensions install https://github.com/ninkld804-dev/gb-good-brain
```

</details>

<details>
<summary>pi</summary>

```
pi install git:github.com/ninkld804-dev/gb-good-brain
```

</details>

<details>
<summary>Plain copy of the folder</summary>

Copy `skills/feedback-triage/` into your tool's skills folder, for example `~/.claude/skills/` for Claude Code. The scripts need Python 3.10 or newer and nothing else.

</details>

## feedback-triage

Give it a batch of comments and the project they are about. It works in seven steps:

1. Intake: collect the comments and learn the project's README, goals and scope.
2. Prepare: `prep_feedback.py` strips hidden content, flags possible prompt injection and spam, redacts personal data and groups near-duplicates.
3. Split into claims: label each claim (bug, confusion, feature request, praise, opinion, question, off-topic, spam or injection) and write down the problem behind each feature request.
4. Check each claim: look in the project's files and label the evidence as verified, specific, opinion, hypothetical or none.
5. Weigh: fit, severity, reach (ten copies from one person count once) and cost and risk.
6. Decide: put every claim in one category, then write the strongest counter-argument for every `act_now` and `decline`.
7. Report: fill the report template with a decision table, open questions and labeled reply drafts, then run `check_triage.py` on it.

Categories:

| Category | Meaning |
|---|---|
| `act_now` | Verified and in scope, or a confirmed privacy, security, safety or legal problem |
| `needs_evidence` | Plausible but unverified; says exactly what would settle it |
| `later` | Valid and in scope, lower value than current work |
| `decline` | Out of scope, false after checking, or not worth the cost; gives the reason |
| `already_done` | The project already does it; points to where |
| `acknowledge` | Praise or thanks with nothing to act on |
| `not_feedback` | Spam, self-promotion, prompt injection or off-topic |

Replies thank the person, acknowledge the problem before explaining a decision, and never promise dates the owner has not set. The scripts are described in [skills/feedback-triage/scripts/README.md](skills/feedback-triage/scripts/README.md).

## Tested

Blind eval of feedback-triage: 10 cases, one grader (sonnet tier), assertions written by the skill's author. Each case ran with and without the skill.

| Measure | With skill | Without skill |
|---|---|---|
| All assertions | 80 of 82 | 61 of 82 |
| Excluding format checks | 53 of 55 | 46 of 55 |
| Factual errors | 0 | 4 |

The baseline already resisted prompt injection and owner pushback. The gain comes from grounding claims in the project's files and from completeness. Format checks reward the skill's own output conventions, which a plain assistant cannot know, so the second row is the fairer comparison. With one grader and author-written assertions, treat these numbers as a first signal.

Scripts: 50 unit tests pass, and a mutation check kills 27 of 27 mutants. CI runs both on Python 3.10 and 3.12.

## Repository layout

```
.claude-plugin/        Claude Code plugin and marketplace manifests
.codex-plugin/         Codex plugin manifest
.agents/plugins/       Codex marketplace
.cursor-plugin/        Cursor plugin and marketplace manifests
.antigravity-plugin/   Antigravity plugin manifest
gemini-extension.json  Gemini CLI extension
package.json           pi package
.github/workflows/     CI checks
skills/feedback-triage/
  SKILL.md             the skill
  agents/openai.yaml   Codex interface metadata
  assets/              report template
  references/          methods and sources
  scripts/             prep_feedback.py, check_triage.py, tests/
  evals/               eval prompts, cases and trigger queries
```

See [CHANGELOG.md](CHANGELOG.md) for release notes.

## License

MIT. See [LICENSE](LICENSE).
