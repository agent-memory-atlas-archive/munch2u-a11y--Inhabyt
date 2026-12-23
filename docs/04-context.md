# 04 · Context allocation and model transport

## Defaults and units

| Setting or derived quantity | Default | What it measures |
|---|---:|---|
| `INHABYT_CONTEXT` | 10,240 | Model context passed as `num_ctx` |
| `INHABYT_REPLY_RESERVE` | 3,413 | Space held back during fitting |
| Rendered prompt allowance | 6,827 | Context minus reserve, including template and tool definitions |
| `INHABYT_PAGE` | 3,413 | **Characters** per recent-history pool, ordinary retrieval pool or tool page, independently |
| `INHABYT_SESSION_TOKENS` | 65,536 | Scan allowance for older same-session pairs |
| `INHABYT_SESSION_RECALL` | 800 | Maximum content cost for one optional earlier exchange |
| Reader `BUDGET` | 2,275 | One third of the remaining prompt allowance, rounded down |

Definitions and consumers · [agent.py L17–36](../agent.py#L17-L36) · [agent.py L195–213](../agent.py#L195-L213) · [agent.py L300–316](../agent.py#L300-L316) · [agent.py L508–527](../agent.py#L508-L527) · [reader.py L15–26](../reader.py#L15-L26) · [context_window.py L45–83](../context_window.py#L45-L83)

The reply reserve is planning headroom. `generate` does not convert it into an output token limit. The recent-history scan stops at the first complete pair that would exceed its character allowance. Older requests become retrieval candidates. This is a rolling selection, with no automatic summary created at that boundary. [agent.py L319–326](../agent.py#L319-L326) · [agent.py L506–537](../agent.py#L506-L537)

## How a prompt fits

`tokenizer` reads vocabulary, merges and special token types from the running model's Ollama metadata. It recognizes `qwen35` and `granite-docling` pre-tokenizers. Other identifiers fall back to UTF-8 byte length. Each fit invokes Ollama's render-only path, measures the resulting template, and repeats after any removal. [context_window.py L13–30](../context_window.py#L13-L30) · [context_window.py L45–83](../context_window.py#L45-L83)

The system message holds reference material, older requests and archived receipt labels. A selected session pair goes before recent dialogue. The current request precedes tool steps. Once tools have run, ordinary older request excerpts drop out while reference entries remain eligible. A memory worker can reorder presentation without changing removal priority. [context_window.py L51–75](../context_window.py#L51-L75)

**Removal order when over budget**

1. Release the session pair and restore ordinary entries it covered.
2. Remove the oldest recent pair while more than one remains.
3. Pop the lowest-priority remaining retrieval entry.
4. Archive the oldest complete call and results while more than one step remains.
5. Release the last recent exchange. If the rest still cannot fit, raise an error with measured size, reserve and context.

The current request and newest tool exchange survive this procedure. The store still holds the original turn and tool result. [context_window.py L84–101](../context_window.py#L84-L101) · [agent.py L444–478](../agent.py#L444-L478)

## Transport and audit findings

- **Measurement depends on Ollama internals.** The render-only response must provide `_debug_info.rendered_template`. The code records image count separately and measures template text. It does not explicitly add a model-specific image embedding cost. Compare the logged input budget with returned `prompt_eval_count` when changing the backend or using screenshots. [context_window.py L76–83](../context_window.py#L76-L83) · [agent.py L325–350](../agent.py#L325-L350)
- **RAG size varies per call.** `budget.rag` counts selected notes and older requests together. It excludes the separate session pair, role wrappers and inline skill text. `retrieval.chars` is the configured pool size. Use the actual `input` events and their units for averages. A selected candidate may later be displaced during fitting. [agent.py L300–316](../agent.py#L300-L316) · [agent.py L328–329](../agent.py#L328-L329) · [context_window.py L57–83](../context_window.py#L57-L83)
- **Reopening an archive depends on scope.** Fit adds receipt labels, but the tool list is built before fitting. A newly archived result may lack an exposed receipt parameter during that same invocation. Scoped document and memory workers have narrower tools throughout. [agent.py L633–641](../agent.py#L633-L641) · [agent.py L671–688](../agent.py#L671-L688) · [context_window.py L66–67](../context_window.py#L66-L67) · [context_window.py L94–96](../context_window.py#L94-L96)
- **Reply validation is independent of hardware.** The stream requests no automatic truncation or shifting. A final reason other than `stop` logs `incomplete` and fails. A completed reply needs text or a tool call. The output log records loaded models when available. A CPU-only model, an unloaded model or a failed status request does not invalidate the reply. Calls have no explicit HTTP deadline and cancellation checks occur between stream records. [agent.py L319–359](../agent.py#L319-L359)

**Acceptance check · pending.** In a normal chat, follow a long file read with a question about earlier dialogue. Compare the rendered input budget, chosen excerpt hashes, session turn, archived results and measured model input. Confirm the visible answer still addresses the full current request.

[Return to the audit index](README.md)
