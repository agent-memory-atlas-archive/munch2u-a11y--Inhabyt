# 06 · Persona, evidence checks and routing

## Three separate decisions

1. **How to respond.** Profile identity supplies names, voice and a starting temperament. The speaker can receive task, chat, banter, reflection or support instructions plus one compatible mannerism. Active shortcut and teaching requests bypass tone inference. [identity.py L10–38](../identity.py#L10-L38) · [persona.py L10–42](../persona.py#L10-L42) · [persona.py L90–100](../persona.py#L90-L100)
2. **Whether to act first.** The default D1 classifier receives the new message and at most the preceding pair. It classifies mode, scope, requested help and style. Tool scope plus an action request forces task mode and can open with a real `plan_task` exchange. This automatic handoff is disabled for a paste or a current reader source. [persona.py L96–119](../persona.py#L96-L119) · [agent.py L552–559](../agent.py#L552-L559) · [agent.py L665–670](../agent.py#L665-L670)
3. **Whether evidence is sufficient.** If prior material exists and the request qualifies, the speaker can invoke recall before generating. The memory worker can check its own search results again. A missing verdict supplies a search query or reuses the original question. [agent.py L553–560](../agent.py#L553-L560) · [memory.py L86–116](../memory.py#L86-L116) · [memory.py L284–310](../memory.py#L284-L310)

## Models and fallback behavior

| Configuration | Runtime path | Consequence |
|---|---|---|
| Default D1 | Pinned local Transformers model. PyTorch uses CUDA when available, otherwise CPU. It uses bfloat16 on supported CUDA devices and float32 elsewhere. The binary memory decision uses a strict probability above 0.5. | Supports both tone routing and evidence decisions. [memory.py L17–43](../memory.py#L17-L43) · [memory.py L65–78](../memory.py#L65-L78) |
| Other registered checkpoint | Same checkpoint loader and a categorical evidence question. | Tone falls back to a worker schema containing mode and style only. [memory.py L17–26](../memory.py#L17-L26) · [memory.py L65–78](../memory.py#L65-L78) · [persona.py L96–110](../persona.py#L96-L110) |
| Other nonempty checker tag | Ollama structured decision via the shared generation path. | Can supply a rewritten search query. The worker tone schema still has no scope or action fields. [memory.py L81–107](../memory.py#L81-L107) · [persona.py L37–42](../persona.py#L37-L42) |
| Empty checker setting | Skip evidence checking. | Tone classification can still invoke the worker. [memory.py L86–90](../memory.py#L86-L90) · [persona.py L104–110](../persona.py#L104-L110) |

D1 temporarily disables the PyTorch fast path during classification, restores it in `finally` and discards a result at the configured model length. The setup path downloads named revisions. Inference loads cached code with `trust_remote_code=True`. The checkpoint is part of the executable dependency boundary. [setup L39–49](../setup#L39-L49) · [memory.py L30–62](../memory.py#L30-L62)

## How personality persists

Task and support modes skip mannerism and earlier-view recall. Banter admits humor styles. Other conversational modes draw from non-humor styles. A current compatible cue wins. Otherwise the most frequent compatible style needs more than one observation. Review counts are combined with post-review events and invalidated by a later retraction. [persona.py L45–76](../persona.py#L45-L76)

The system searches earlier prompts and eligible reviewed answers, excludes replies already in recent context and separates banter from other views. It may add one sufficiently similar earlier answer within the page allowance. The speaker prompt combines identity, mode and style. The task worker receives a separate task prompt. Persona events are recorded when the turn had no tool steps and no automatic memory focus. [persona.py L77–87](../persona.py#L77-L87) · [persona.py L109–124](../persona.py#L109-L124) · [agent.py L541–544](../agent.py#L541-L544) · [agent.py L573–595](../agent.py#L573-L595)

## Audit findings

- **Changing the checker can also change routing.** The worker fallback cannot produce the two fields that enable the direct handoff. The speaker still has `plan_task`. Compare initial tool calls when changing evidence models. [persona.py L40–42](../persona.py#L40-L42) · [persona.py L96–112](../persona.py#L96-L112) · [agent.py L632–641](../agent.py#L632-L641)
- **A successful answer can hide a degraded decision path.** A tone exception logs `persona_error` and uses the introduction. An evidence failure logs `evidence_error` and returns no search. Check these events independently of response quality. [persona.py L120–124](../persona.py#L120-L124) · [memory.py L108–116](../memory.py#L108-L116)
- **The classifier sees intended evidence.** Final prompt fitting can still remove a session pair, recent dialogue or excerpts after the evidence decision. Compare the eventual `input` event with the decision state before diagnosing a recall miss. [memory.py L65–78](../memory.py#L65-L78) · [agent.py L553–573](../agent.py#L553-L573) · [context_window.py L76–101](../context_window.py#L76-L101)

**Acceptance check · pending.** Compare a conversational discussion, a request for advice about an app and an explicit request to use that app. Verify the visible action, actual tool sequence, decision records and whether a persona observation was saved.

[Return to the audit index](README.md)
