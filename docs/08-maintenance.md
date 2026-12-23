# 08 · Overnight maintenance and publication

## Trigger and consistency model

The installer configures a persistent 03:00 systemd user timer when available. Manual `./inhabyt --maintain` uses the same interpreter and entry point. The command acquires a nonblocking profile lock. With no journal it reports an uninitialized agent. Maintenance constructs the Agent in a mode that skips normal hardware discovery and startup seeding. [setup L79–107](../setup#L79-L107) · [inhabyt L7–9](../inhabyt#L7-L9) · [maintenance.py L113–121](../maintenance.py#L113-L121) · [maintenance.py L189–192](../maintenance.py#L189-L192) · [agent.py L131–151](../agent.py#L131-L151)

Three values serve different roles. `cursor` is a high-water mark over selected events. `through` is the latest conversation ID. `inventory` hashes skill and note paths and contents and includes worker, embedding model, skill budget and page size. Unchanged cursor and inventory return early. A pass can cover more than a calendar day. [maintenance.py L12–28](../maintenance.py#L12-L28) · [maintenance.py L113–131](../maintenance.py#L113-L131)

## Review sequence

1. Embed fragments of newly completed questions. Rebuild compatible style counts from observed persona and viewpoint events for non-retracted answers. Embed eligible new conversational answers and current note fragments. [maintenance.py L128–147](../maintenance.py#L128-L147)
2. Require a recognized worker tokenizer. Review existing shortcut bindings, repeated routines and oversized methods. The default skill budget is one third of context after reserving reply space. `INHABYT_SKILL_TOKENS` can override it. [maintenance.py L12–21](../maintenance.py#L12-L21) · [maintenance.py L71–110](../maintenance.py#L71-L110) · [maintenance.py L148–153](../maintenance.py#L148-L153)
3. Count selected failures since the previous cursor. Apply proposed plans in memory, embed resulting labels and measure their combined size. Oversized labels split into library groups only when there is meaningful group diversity. [maintenance.py L154–171](../maintenance.py#L154-L171)
4. Begin an immediate SQLite transaction, recheck progress and inventory, append one `maintenance` event and commit. A mismatch aborts publication. A later ordinary tool refresh reads the latest snapshot and checks each source signature before applying its plan. [maintenance.py L172–186](../maintenance.py#L172-L186) · [skills.py L70–114](../skills.py#L70-L114)

## Which changes qualify

**Repeated reads.** Review joins the receipt back to its call, requires an error-free result and a supported read with allowed arguments, and groups uses by the signature of the original Markdown. More than one use must agree on every step. The published shortcut requires argument-free steps within the declared suite. [maintenance.py L47–68](../maintenance.py#L47-L68) · [maintenance.py L85–93](../maintenance.py#L85-L93)

**Large procedures.** A section candidate retains the preamble and a complete level-two Markdown section. Fenced code, missing content, ambiguous names, collisions, overly large parts and existing shortcuts can prevent a split. The worker is asked whether sections make sense independently. If the review input cannot fit, the independence check declines the split. [skills.py L38–50](../skills.py#L38-L50) · [maintenance.py L31–44](../maintenance.py#L31-L44) · [maintenance.py L94–110](../maintenance.py#L94-L110)

**Applying a split.** A matching plan constructs derived entries and replaces the in-memory parent body with navigation instructions. Where possible it narrows each part to already-declared built-ins mentioned there. The original disk file remains authoritative and changing it invalidates the prior plan. [skills.py L91–114](../skills.py#L91-L114)

## Audit findings

- **Publication is atomic only for the review event.** Cache writes precede the final transaction and may remain after a rejected publication. The inventory recheck observes files at a point in time. It cannot lock out an external editor. [agent.py L181–193](../agent.py#L181-L193) · [maintenance.py L128–181](../maintenance.py#L128-L181)
- **Failure totals are selective.** Progress excludes standalone result failures and some decision events. A trailing tool error may remain beyond the cursor until a qualifying event advances it. The summary cannot substitute for querying raw events during an incident. [maintenance.py L24–28](../maintenance.py#L24-L28) · [maintenance.py L154–161](../maintenance.py#L154-L161)
- **Maintenance has a stricter tokenizer dependency than chat.** Unrecognized tokenizers can use byte accounting in the chat fitter. Maintenance raises before publishing its plan. [context_window.py L14–20](../context_window.py#L14-L20) · [context_window.py L45–49](../context_window.py#L45-L49) · [maintenance.py L148–153](../maintenance.py#L148-L153)
- **No forced nightly rewrite.** The pass publishes derived views, counts and issue descriptions. The source procedures, fine-tuned weights and historical conversation are outside its write path. A reported oversized skill can remain unchanged. [maintenance.py L94–110](../maintenance.py#L94-L110) · [maintenance.py L160–186](../maintenance.py#L160-L186)

**Acceptance check · pending.** After normal use of a repeated workflow, run maintenance on that profile. Compare its reported review with the next request's actual skill binding and the original Markdown. A second pass without new work should report no changes. Edit the original skill and check that the previous derived plan ceases to apply.

[Return to the audit index](README.md)
