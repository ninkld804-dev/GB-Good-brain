# Evidence behind ask-when-it-matters

Sources were checked in a research pass on 2026-12-01. "Measured" means the source reports an experiment. "Opinion" means vendor or practitioner guidance without a controlled test.

| Title | Org / authors | Year | URL | Type | Key number or claim |
|---|---|---|---|---|---|
| Ambig-DS | Stoisser et al. | 2026 | https://arxiv.org/abs/2605.09698 | Measured (preprint) | Agents silently committed to a wrong framing on 39 to 63% of ambiguous target tasks. One question recovered much of the loss. No model and prompt combination asked in a calibrated way: permissive prompts over-asked on clear tasks, conservative prompts defaulted silently. |
| ClarifyMT-Bench | Luo et al. | 2025 | https://arxiv.org/abs/2512.21120 | Measured | Ten LLMs showed an under-clarification bias, worse deeper into a dialogue. |
| Clarify When Necessary (NAACL Findings) | Zhang and Choi | 2025 | https://arxiv.org/abs/2311.09469 | Measured | Asking on 10% of examples chosen by intent uncertainty doubled the gains of asking on a random 10%. |
| ClarifyGPT (FSE) | Mu et al. | 2024 | https://dl.acm.org/doi/10.1145/3660810 | Measured | Detect ambiguity by checking whether candidate solutions behave differently. GPT-4 Pass@1 rose from 70.96% to 80.80% with answers. |
| QuestBench (NeurIPS) | Li et al. | 2025 | https://arxiv.org/abs/2503.22674 | Measured | Models picked the right question only 40 to 50% of the time on logic and planning tasks they could solve when fully specified. |
| CLAMBER (ACL) | Zhang et al. | 2024 | https://aclanthology.org/2024.acl-long.578.pdf | Measured | The best model identified ambiguity with 54.25% accuracy. Small models over-flag. |
| GPT-5 prompting guide | OpenAI | 2025 | https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_prompting_guide | Opinion | Set uncertainty thresholds per action, lower for payments and deletes. Proceed on the most reasonable assumption and document it. |
| Model Spec | OpenAI | n/a | https://github.com/openai/model_spec/blob/main/model_spec.md | Opinion | Answer usefully across plausible readings, state assumptions, ask as appropriate. |
| Prompting best practices | Anthropic | n/a | https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices | Opinion | Take local, reversible actions. Ask before hard-to-reverse or destructive ones. |

## Where each rule comes from

- Rule 1 (find out yourself first): the cost of a question is the user's time. Studies that gain from asking pick the questions carefully (Zhang and Choi 2025).
- Rule 2 (list readings, test whether results differ): ClarifyGPT uses the same idea, checking whether candidate solutions behave differently.
- Rule 3 (scale by cost and reversibility): the OpenAI and Anthropic guidance.
- Rule 4 (state the assumption): the OpenAI guidance and Model Spec. Ambig-DS measures the harm of the silent version.
- Rule 5 (few, well-chosen questions): Zhang and Choi 2025, and QuestBench, which shows that choosing the right question is hard for models.
- Rule 6 (ask the user, not the content): see the limits below.
- Rule 7 (unattended runs): extension of rules 3 and 4. No study tested it directly.
- Rule 8 (do not over-ask): Ambig-DS and CLAMBER both found over-asking and over-flagging.

## Limits of the evidence

- Asking behavior is very prompt-sensitive. A result for one model and prompt may not hold for another.
- The studies use cooperative simulated users who answer correctly. Real users are slower, vaguer and sometimes annoyed, so the real gains are an upper bound.
- One secondary report says that clarification-seeking can raise prompt-injection success. It is unverified. It is one reason rule 6 exists.
- Ambig-DS is a preprint and has not been peer reviewed.
- The numbers above come from benchmarks. This skill has no measured effect of its own until its evals are run.
