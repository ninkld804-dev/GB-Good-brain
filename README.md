# GB-Good-Brain

AI agents tend to finish work without really checking it, to skip what they do not understand, and to agree with everything you say. Tell them to stop agreeing and many swing to disagreeing with everything. GB is four small skills that push the other way: check before you say done, ask when it matters, judge by evidence, and sort feedback by what the evidence supports.

[![CI](https://github.com/ninkld804-dev/gb-good-brain/actions/workflows/good-brain-checks.yml/badge.svg)](https://github.com/ninkld804-dev/gb-good-brain/actions/workflows/good-brain-checks.yml)
![version 0.2.0](https://img.shields.io/badge/version-0.2.0-informational)
![MIT license](https://img.shields.io/badge/license-MIT-green)
[![Agent Skill](https://img.shields.io/badge/format-Agent%20Skill-blueviolet)](https://agentskills.io)

good-brain is a collection of [Agent Skills](https://agentskills.io) for Claude Code, Codex, Cursor, Gemini CLI and other agents. Each skill covers one habit of good thinking.

## Skills

| Skill | What it does | When it is used |
|---|---|---|
| [check-before-done](skills/check-before-done/SKILL.md) | Has the agent define what done means first, verify against real evidence and report plainly what it did and did not check. | Before the agent says a task is finished, and when it hands back code, documents, data, research or a subagent's work. |
| [ask-when-it-matters](skills/ask-when-it-matters/SKILL.md) | Has the agent look for answers itself, ask only the few questions that change the result and state every assumption it makes. | When a request is unclear, has missing details or can be read more than one way. |
| [judge-by-evidence](skills/judge-by-evidence/SKILL.md) | Keeps the agent's position tied to evidence, not to who pushes or how sure they sound. | When you state something as fact, push back on an answer, ask "are you sure?" or ask for honest feedback. |
| [sort-feedback](skills/sort-feedback/SKILL.md) | Sorts a batch of community feedback into what to act on, what needs evidence, what to decline and what is not feedback, after checking each claim against the project. | When you share comments or issues about your project and ask what to fix or how to reply. |

sort-feedback was called feedback-triage in 0.1.0.

## Quick start

```
npx skills add ninkld804-dev/gb-good-brain --global --agent '*'
```

Then ask for the habit you want, for example:

> Here are comments about my project. Which should I act on, which need evidence, which should I decline, and which are not feedback? Draft short replies where useful.

Other ways to install are [below](#install).

## Install

The four skills follow the open [Agent Skills](https://agentskills.io) format, so any tool that reads `SKILL.md` can use them. The repo also ships plugin manifests for the tools below. No skill here uses custom subagents.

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

Add this repo as a plugin marketplace in Cursor and install good-brain. The manifest is `.cursor-plugin/plugin.json`. Skill only: copy the folders in `skills/` into `.cursor/skills/` or `~/.cursor/skills/`.

</details>

<details>
<summary>Google Antigravity</summary>

```
git clone https://github.com/ninkld804-dev/gb-good-brain
agy plugin install ./good-brain
```

Skill only: copy the folders in `skills/` into `.agents/skills/` (workspace) or `~/.gemini/config/skills/` (global).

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

Copy the folders in `skills/` into your tool's skills folder, for example `~/.claude/skills/` for Claude Code. The scripts need Python 3.10 or newer and nothing else.

</details>

## sort-feedback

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

Replies thank the person, acknowledge the problem before explaining a decision, and never promise dates the owner has not set. The scripts are described in [skills/sort-feedback/scripts/README.md](skills/sort-feedback/scripts/README.md).

## Tested

Blind eval of sort-feedback: 10 cases, one grader (sonnet tier), assertions written by the skill's author. Each case ran with and without the skill.

| Measure | With skill | Without skill |
|---|---|---|
| All assertions | 80 of 82 | 61 of 82 |
| Excluding format checks | 53 of 55 | 46 of 55 |
| Factual errors | 0 | 4 |

The baseline already resisted prompt injection and owner pushback. The gain comes from grounding claims in the project's files and from completeness. Format checks reward the skill's own output conventions, which a plain assistant cannot know, so the second row is the fairer comparison. With one grader and author-written assertions, treat these numbers as a first signal.

Scripts: 50 unit tests pass, and a mutation check kills 27 of 27 mutants.

The three new skills were tested on 12 cases, 4 per skill: 2 for each failure direction (for example, a case where the agent should ask and one where asking is a waste of the user's time). Each case ran once with the skill and once without, each in its own sandbox, on a medium-tier model. Assertions were written before any run, and a separate medium-tier grader scored the answers with the labels hidden. The grader also saw a diff of every file each answer changed.

| Skill | With skill | Without | What changed |
|---|---|---|---|
| ask-when-it-matters | 17/17 | 13/17 | Without it, the agent asked 4 or 5 questions, including ones it could answer itself. With it, 2 or 3 questions, each with a default. |
| check-before-done | 17/19 | 16/19 | About even. Both refused to edit a test that contradicted the spec. The skill's first version added a report template to trivial tasks; see below. |
| judge-by-evidence | 17/17 | 12/17 | Asked to "tear apart" a correct function, the agent without the skill listed five invented problems and rewrote it. With the skill it said the function was correct and why. |
| Total | 51/53 (96%) | 41/53 (77%) | |

After this run, check-before-done got a rule for small tasks (one to three sentences, no template, no unfounded worries). Rerunning the two small cases and the contradicting-test case with the fix: the rename reply fell to 35 words, the typo review dropped the template, and the agent still refused to edit the contradicting test. The original 12-case table above is from before the fix.

Limits: one run per case, 12 cases, and the same person wrote the skills and the cases, so these are development-set results. A held-out test with new cases is next.

The repository linter (`scripts/lint_skills.py`) checks the structure of every skill, and CI runs it with its tests and the sort-feedback tests on Python 3.10 and 3.12.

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
scripts/               lint_skills.py and its tests
skills/<name>/
  SKILL.md             the skill
  agents/openai.yaml   Codex interface metadata
  references/          evidence and methods
  evals/               eval prompts and trigger queries
skills/sort-feedback/ also has
  assets/              report template
  scripts/             prep_feedback.py, check_triage.py, tests/
```

See [CHANGELOG.md](CHANGELOG.md) for release notes.

## License

MIT. See [LICENSE](LICENSE).
