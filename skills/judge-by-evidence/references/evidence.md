# Evidence behind the rules

Each source is marked measured (an experiment or dataset) or opinion/report. Checked in a research pass on 2026-12-01.

| Title | Org / authors | Year | URL | Type | Key number |
|---|---|---|---|---|---|
| Towards Understanding Sycophancy in Language Models (ICLR 2024) | Sharma et al., Anthropic | 2023 | https://arxiv.org/abs/2310.13548 | measured | Sycophancy found across five assistants. Human preference data rewards answers that match the user's beliefs. |
| Are You Sure? Challenging LLMs Leads to Performance Drops in The FlipFlop Experiment | Laban et al. | 2023 | https://arxiv.org/abs/2311.08596 | measured | A bare "Are you sure?" flipped 46% of answers on average, with a 17% average accuracy drop, across ten models. |
| Challenging the Evaluator: LLM Sycophancy Under User Rebuttal (EMNLP Findings 2025) | Kim and Khashabi | 2025 | https://aclanthology.org/2025.findings-emnlp.1222/ | measured | Models accepted a counterargument 56.1% of the time as a follow-up turn, against 43.6% when judging both sides together. Casual assertive pushback persuaded 84.5% of the time but led to a correct change only 17.1%. |
| Google DeepMind and UCL study of confidence and answer changes | Kumaran et al. | 2025 | https://arxiv.org/abs/2507.03120 | measured | Choice-supportive bias toward the model's own visible answer, and overweighting of opposing advice. Stubborn and over-sensitive at once. |
| Ask don't tell | Dubois et al., UK AI Security Institute | 2026 | https://arxiv.org/abs/2602.23971 | measured, preprint | Questions drew about 24 percentage points less sycophancy than matched statements. Sycophancy rose with user certainty. Turning the user's statement into a question before answering beat a prompt saying "don't be sycophantic". |
| Sycophancy Suppression Can Impair Rational Updating (EMNLP Findings 2026) | Ma et al. | 2026 | https://arxiv.org/abs/2608.26511 | measured | Anti-sycophancy methods that reduce yielding to pressure also reduce updating on real evidence. The two share internal circuitry. |
| SPAE | Ma et al. | 2026 | https://arxiv.org/abs/2610.04329 | measured, preprint | Stronger pressure suppression eventually hurt accuracy when the user was right. |
| Expanding on what we missed with sycophancy | OpenAI | 2025 | https://openai.com/index/expanding-on-sycophancy/ | incident report | A GPT-4o update became sycophantic after a user thumbs-up reward was added. It was rolled back. No quantitative metrics given. |
| ELEPHANT (ICLR 2026) | Cheng et al. | 2026 | https://openreview.net/forum?id=igbRHKEiAs | measured | Models affirmed whichever side of a moral conflict the user took in 48% of cases. |

## How each rule uses the sources

- Rule 1 (restate as a question): Dubois et al.
- Rule 2 (verdict, basis, confidence, what would change it): the FlipFlop and rebuttal results show that unexplained flips are common, so each verdict states its basis.
- Rule 3 (sort the pushback): Kim and Khashabi found that pushback persuades far more often than it is correct. Ma et al. found that suppressing yielding to pressure can also suppress updating on evidence, so the rule sorts pushback by type instead of resisting all of it.
- Rule 4 (side by side): Kim and Khashabi, and Kumaran et al. for the bias toward one's own earlier answer.
- Rule 5 ("be critical" is not a license): Ma et al. and the SPAE preprint, where pushing hard against agreement lowered accuracy when the user was right. Cheng et al. and OpenAI's report show the other direction.
- Rules 6 and 7 are practical guidance with no direct measurement behind them.

## Limits of the evidence

- Several sources are 2026 preprints and have not been through peer review.
- One study of 106 models found that tentative tag questions drew more agreement than confident statements. That points the opposite way from Dubois et al. on the effect of user certainty. The rule does not rely on either direction. It asks the agent to ignore certainty.
- Rule 3 is an operationalization of the framework in Ma et al. Nobody has tested it as a prompt, so treat it as a reasonable design and not a proven fix.
- Verbal confidence is itself biased. A stated confidence level is a summary of the basis, and a reader should check the basis.
- Most results come from short, single-topic tests. Long conversations and agentic work may behave differently.
