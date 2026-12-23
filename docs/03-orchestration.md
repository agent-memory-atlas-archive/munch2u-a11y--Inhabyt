# 03 · Turn orchestration, delegation and tool receipts

**Runtime unit.** An Agent owns one SQLite connection, cancellation event, tool table, browser, skills and reader. A task specialist is a nested model loop with a different prompt, model choice or tool scope. The worker defaults to the speaker model. Both operate in the same process and share state. [agent.py L23–36](../agent.py#L23-L36) · [agent.py L95–141](../agent.py#L95-L141) · [agent.py L590–611](../agent.py#L590-L611) · [agent.py L662–688](../agent.py#L662-L688)

## Follow one request

1. `ask` clears cancellation, logs the original user text, establishes a session ID from the first user event and converts oversized input to a working request. It refreshes tools and browser state before assembling prior dialogue. [agent.py L491–527](../agent.py#L491-L527)
2. It attempts preference learning, selects session and general evidence, prepares persona and adds source context. A decision can trigger a direct task handoff or a memory lookup before the speaker runs. Pasted material and an active source suppress the automatic task handoff. [agent.py L528–560](../agent.py#L528-L560)
3. The speaker receives first-person instructions and the current request. A direct handoff dispatches `plan_task` and records its call and result as the opening exchange. Otherwise the model can answer or request tools. [agent.py L561–573](../agent.py#L561-L573) · [agent.py L662–690](../agent.py#L662-L690)
4. Each tool exchange feeds the next model invocation. A reply without calls ends the loop. Only then does `ask` insert the original question and final answer into history, annotate an answer event, optionally log persona and attempt routine learning. [agent.py L574–587](../agent.py#L574-L587) · [agent.py L689–706](../agent.py#L689-L706)

## Tool visibility and isolation

| Path | Model-facing interface | Enforcement |
|---|---|---|
| Speaker | `plan_task` and a reduced `recall` schema, conditional file read, continuation, long writing and reader tools. | [agent.py L632–650](../agent.py#L632-L650) |
| Task worker | Active groups and pinned tools, excluding `plan_task`. `load_tools` enumerates unopened groups. `continue_work` recomputes focus. | [agent.py L357–371](../agent.py#L357-L371) · [agent.py L624–631](../agent.py#L624-L631) |
| Document worker | `consult_source` with the source receipt injected by the caller. Only pages created in this scope are exposed. | [agent.py L671–683](../agent.py#L671-L683) · [agent.py L700–705](../agent.py#L700-L705) |
| Memory worker | Search and optional document queries supplied as a specific method dictionary. | [memory.py L284–315](../memory.py#L284-L315) · [agent.py L671–685](../agent.py#L671-L685) |

The decorator sets a group attribute. Schema generation reads declared parameters or infers string, boolean and integer properties from signatures. Each dispatch records arguments, checks the tool name against the available table, calls Python, serializes results and logs a receipt. Model JSON schema describes arguments, while Python functions perform the operative validation. [agent.py L43–61](../agent.py#L43-L61) · [agent.py L422–444](../agent.py#L422-L444)

A normal delegated task saves the outer active groups and request, merges its newly selected groups, passes the previous exchange only when the delegated task equals the original request, then restores those two fields in `finally`. Pinned names, active skills, pending pages and browser state are shared. A paraphrased task therefore depends heavily on the context included in the handoff. [agent.py L526–539](../agent.py#L526-L539) · [agent.py L590–611](../agent.py#L590-L611) · [agent.py L649–660](../agent.py#L649-L660)

## Receipts and failure semantics

- **Trace a result.** Join `result.payload.call` to the event ID of `call`. The model sees the result event ID in a receipt prefix. Original values remain retrievable even when the model receives an overview or page. Answer events link to user events and history turns, while ordinary calls carry no explicit parent request ID. Interleaved processes complicate reconstruction. [agent.py L173–175](../agent.py#L173-L175) · [agent.py L422–478](../agent.py#L422-L478) · [agent.py L574–577](../agent.py#L574-L577)
- **Tool success has layers.** A caught exception sets the error flag and marks skill learning as failed. A normal return containing an application-level error may still have `error=false`. Media status has a special stop condition. Inspect the payload and the tool's independent read-back before interpreting a success. [agent.py L431–450](../agent.py#L431-L450)
- **A repeat guard is local.** An identical non-paging call from the immediately preceding step stops the speaker or returns observations from a delegated worker. Longer cycles and changed arguments can continue. Multiple calls within a response run serially. [agent.py L689–706](../agent.py#L689-L706)
- **Persistence is incremental.** SQLite autocommit and separate history and event writes permit an action receipt without a final answer, or a history row without session metadata after interruption. A cancellation raised inside dispatch can leave a call with no result. [agent.py L106–128](../agent.py#L106-L128) · [agent.py L422–444](../agent.py#L422-L444) · [agent.py L574–586](../agent.py#L574-L586)

**Acceptance check · pending.** Ask for a sound check through the normal window. Compare the displayed answer with the active desktop player and system volume. Trace the outer delegation and inner observations. Ask for clarification of that result and confirm the second answer uses the same conversation.

[Return to the audit index](README.md)
