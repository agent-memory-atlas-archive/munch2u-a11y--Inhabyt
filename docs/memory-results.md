# Conversation memory evaluation

**108 of 150 answers were fully correct (72%).** The first 50 questions were used during development. The remaining 100 came from seven other conversations that had not been used for those trials. Treat **70/100** as the stronger indication of performance on fresh questions. The combined result weights every question equally.

| Question | Dev | Fresh | Total |
|---|---:|---:|---:|
| Single-hop factual recall | 12/13 | 23/26 | 35/39 |
| Multi-hop reasoning | 8/13 | 18/26 | 26/39 |
| Temporal reasoning | 8/12 | 16/24 | 24/36 |
| Detecting a false premise | 6/7 | 13/14 | 19/21 |
| Open-domain inference | 4/5 | 0/10 | 4/15 |
| **All questions** | **38/50** | **70/100** | **108/150** |

## What was measured

The test used a custom subset of [LoCoMo](https://github.com/snap-research/locomo). Each conversation supplied its first nine sessions as text, including available captions. Each question started from a separate copy of the corresponding imported history. The application answered through the terminal launcher. The model did not receive the reference answer.

The two recorded runs used the same application sources, Qwen3.5 9B, Qwen3 Embedding 0.6B, LiquidAI D1 Omni 600M on CUDA and a 10,240-token window. The historical run used private development revision `b083ce8`, which predates the public release. The product has since been renamed and work on conversational prompts has continued. No new benchmark run is implied by the rename.

## Scoring and limitations

Each completed answer was graded manually against the requested facts. Only a response that supplied all requested facts without contradicting them earned a full point. Across the two sets there were **108 complete, 14 partial, 25 misses and 3 source-supported alternatives** that differed from the key. The question and answer for every scored case were checked against the corresponding saved journal. Private profiles and raw test journals are excluded from this repository.

- The score combines retrieval, interpretation and the final response. A model can retrieve the right line and still give the wrong answer.
- The development set was reused to compare earlier designs. Multiple questions share the same underlying conversations. A single score cannot describe all users, tasks or hardware.
- The fresh set had no fully correct open-domain inference answers. Asking for an implication or recommendation proved harder than asking for an explicitly stated fact.
- Limiting the input to nine sessions can exclude later evidence. The grade concerns the requested answer and does not certify every extra statement in a reply.

[How memory works](05-memory.md) · [Context limits](04-context.md) · [Return to Inhabyt](../README.md)
