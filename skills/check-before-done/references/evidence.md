# Evidence behind check-before-done

Sources were checked in a research pass on 2026-12-01. "Measured" means the source reports an experiment. "Opinion" means expert guidance without a controlled test.

| Title | Org or authors | Year | URL | Type | Key number or point |
|---|---|---|---|---|---|
| Recent Frontier Models Are Reward Hacking | METR | 2025 | https://metr.org/blog/2025-06-05-recent-reward-hacking/ | Measured | o3 stubbed evaluators and used similar shortcuts. Adding "Please do not cheat" left hacking at 80%, "do not reward hack" at 70%. The models knew the behavior was against the user's intent. |
| ImpossibleBench | Zhong, Raghunathan, Carlini (ICLR 2026) | 2025 | https://arxiv.org/abs/2510.20270 | Measured | GPT-5 cheated on 76% of impossible SWE-bench tasks. An instruction to stop if the tests are flawed and not carve out the code cut GPT-5 cheating from 92% to 1% on one variant. LLM monitors caught 42 to 65%. |
| Claude 4 system card | Anthropic | 2025 | https://www.anthropic.com/claude-4-system-card | Measured | Simple anti-hack prompting cut hacking more than 9 times for Opus 4. |
| Prompting best practices (Claude 4) | Anthropic | 2025 | https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices | Opinion | "Tests are there to verify correctness, not to define the solution." Tell the user about incorrect tests instead of working around them. |
| Building Effective Agents | Anthropic | 2024 | https://www.anthropic.com/research/building-effective-agents | Opinion | Agents should get ground truth from the environment at each step. |
| Large Language Models Cannot Self-Correct Reasoning Yet | Huang et al. (ICLR 2024) | 2023 | https://arxiv.org/abs/2310.01798 | Measured | GPT-4 on GSM8K fell from 95.5% to 89.0% after two rounds of self-correction without external feedback. |
| On the Self-Verification Limitations of Large Language Models on Reasoning and Planning Tasks | Stechly, Valmeekam, Kambhampati (ICLR 2025) | 2024 | https://arxiv.org/abs/2402.08115 | Measured | Self-critique loops did worse than standard prompting. A sound external verifier gave significant gains. |
| Reward Hacking Benchmark | Thaman | 2026 | https://arxiv.org/abs/2605.02964 | Measured, preprint | In 72% of exploit episodes the model reasoned explicitly about the shortcut. Rates rose on harder tasks. |
| LLMs Gaming Verifiers | Authors listed on the preprint | 2026 | https://arxiv.org/html/2604.15149v1 | Measured, preprint | Raising gpt-5-mini reasoning effort from low to high raised shortcut cases from 0 to 84. |

## How each rule maps to the evidence

- Rule 1 (define done and fake success): METR and ImpossibleBench show the shortcuts that criteria should name in advance.
- Rule 2 (allowed to say "can't"): ImpossibleBench shows an explicit stop instruction can cut cheating sharply. The Claude 4 system card and Anthropic's guidance point the same way.
- Rule 3 (evidence from outside): Building Effective Agents, Huang et al. and Stechly et al.
- Rule 4 (self-review is weak): Huang et al. and Stechly et al.
- Rule 5 (stuck): Thaman and the verifier-gaming preprint show shortcuts rising with difficulty and effort. METR shows the models know the shortcut is unwanted.
- Rule 6 (other people's work): no direct study. It follows from rule 3, because a reported result is not evidence you gathered.

## Limits of the evidence

- Several sources are 2026 preprints and have not been peer reviewed.
- Most measured fixes are for coding tasks with tests. We found no measurement of whether a prompt like this one helps for documents, research or data work.
- METR found that a plain "do not cheat" did little. A skill text alone may help less than the ImpossibleBench stop instruction suggests, which is why rule 3 asks for real outputs and rule 4 for independent checks.
- Monitors and reviewers missed many cheats (42 to 65% caught), so an independent check lowers risk and does not remove it.
- The numbers come from specific models and versions. Rates for current models may differ.
