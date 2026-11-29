# Where the rules come from

Each source is labeled by how strong its evidence is: research (peer-reviewed or preprint with a method), or practitioner guidance (experience, no controlled study). Checked on 2026-11-29.

## Model behavior (research)
| Finding | Source |
|---|---|
| Five AI assistants showed sycophancy across four tasks; human preference data rewarded agreeing with the user | Sharma et al. 2023, arXiv:2310.13548 |
| Asked "are you sure?", models flipped answers about 46% of the time and lost 17% accuracy on average | Laban et al. 2023, arXiv:2311.08596 |
| Models agreed with users even on statements they knew were wrong; synthetic training data reduced it | Wei et al. 2023, arXiv:2308.03958 |
| Without outside feedback, models struggled to correct their own reasoning and sometimes got worse | Huang et al. 2023 (ICLR 2024), arXiv:2310.01798 |
| Sycophancy rises with the certainty the user expresses; turning statements into questions before answering reduces it more than telling the model not to be sycophantic | Dubois et al. 2026, arXiv:2602.23971 |

Use in this skill: judge claims as questions, ignore expressed confidence, verify against the project before agreeing, and apply the same rules to the owner.

## Human judgment (research)
| Finding | Source |
|---|---|
| Negative events and feedback tend to have larger effects than comparable positive ones | Baumeister et al. 2001, Review of General Psychology 5(4) |
| People followed advice more when they believed an algorithm gave it | Logg, Minson and Moore 2019, OBHDP 151 |

Use: one harsh comment should not outweigh the evidence, and an AI's triage is a draft for the owner, not a verdict.

## Prioritizing feedback (practitioner guidance)
| Rule | Source |
|---|---|
| Ask about specific past behavior; discount compliments, opinions and promises about the future | The Mom Test, Rob Fitzpatrick |
| Look for the job the person was trying to get done, not the feature they proposed | Jobs-to-be-Done, Clayton Christensen |
| Severity combines frequency, impact and persistence | Nielsen Norman Group, usability severity ratings |
| Reach x Impact x Confidence / Effort, with impact as a judgment call | RICE, Intercom |
| Weigh feedback by whether it comes from the target user and fits the strategy | Mind the Product, on the loudest customers |

## Open-source practice (practitioner guidance)
| Rule | Source |
|---|---|
| Ask for a minimal reproducible example; label "needs info"; close unreproducible issues only after leaving time for an answer | scikit-learn bug triage guide |
| Say "not now" more often than "never", and explain what would make a request acceptable | GitHub ReadME Project, decision framework |
| When declining, thank the person and explain the scope decision | opensource.guide, building community |

## Untrusted comments (security guidance)
| Rule | Source |
|---|---|
| Label untrusted content, use least privilege, require human approval for high-risk actions | OWASP Top 10 for LLM Applications, LLM01 Prompt Injection |
| Instructions hidden in HTML that GitHub doesn't render still reached an AI agent | Trail of Bits, 2025 |
