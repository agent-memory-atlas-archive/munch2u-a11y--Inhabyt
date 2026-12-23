# 05 · Journal, automatic retrieval and explicit recall

## Durable state

`journal.db` has three primary tables. `history` holds paired questions and answers. `events` holds serialized observations and decisions. `vectors` maps literal text to float32 blobs. Temporary views are recreated on each connection. `conversation` includes personal and hands-free branches. `memory` hides retracted answers while retaining questions. `exchanges` adds session, answer timestamp and local user-event day via left joins, preserving older rows with incomplete provenance. [agent.py L95–130](../agent.py#L95-L130) · [agent.py L173–193](../agent.py#L173-L193)

An Agent takes its first user event ID as the session ID. A newly constructed Agent starts a new session even if it shares the same profile and visible transcript. The main history uses the original user input, including oversized pastes. [agent.py L491–504](../agent.py#L491-L504) · [agent.py L573–579](../agent.py#L573-L579)

## Four routes back into context

| Route | Sources and selection | Destination |
|---|---|---|
| Recent dialogue | Newest complete non-retracted pairs within a character page | Original user and assistant roles, in chronological order. [agent.py L508–527](../agent.py#L508-L527) |
| Earlier in this session | Older complete pairs in this Agent's session, selected by either side | At most one pair, independently removable. [agent.py L195–234](../agent.py#L195-L234) · [context_window.py L33–42](../context_window.py#L33-L42) |
| Automatic general recall | Older user requests, Markdown notes and generated guide sections | Ranked labeled excerpts attached to the system message. [agent.py L236–265](../agent.py#L236-L265) · [agent.py L288–317](../agent.py#L288-L317) |
| Explicit or triggered recall | Both speakers across sessions, notes, skill descriptions, document overviews and targeted searches | A scoped worker's answer, or literal search and raw receipt lookup via applicable tool variants. [agent.py L470–489](../agent.py#L470-L489) · [memory.py L195–226](../memory.py#L195-L226) · [memory.py L284–318](../memory.py#L284-L318) |

### Session selection and de-duplication

The scan starts with the first pair outside the recent pool. It subtracts the cost of both messages, including the session label, before testing the individual pair allowance. An oversized pair consumes scan budget even if ineligible. The first pair crossing the total scan limit ends the scan. Either nonpositive setting disables this route. [agent.py L195–215](../agent.py#L195-L215)

Each side competes independently. For a side to qualify it needs an exact clue or semantic score above 0.48. Exact clues include capitalized names matched by the expression, numbers and quoted phrases. Final score adds semantic similarity, up to 0.2 of normalized BM25, a recency term of `0.04 / (age + 1)` and 0.3 for an exact clue. The winner contributes both speakers. [agent.py L216–234](../agent.py#L216-L234)

An ordinary excerpt is marked covered if its text is a substring of either winning side. Persona checks the turn ID separately. The evidence checker and final fitting omit covered entries. Dropping the pair during fitting restores the original eligible entries. This catches literal overlap, while paraphrases, independently generated summaries and later memory-worker answers can still repeat content. [agent.py L308–312](../agent.py#L308-L312) · [agent.py L541–560](../agent.py#L541-L560) · [memory.py L65–68](../memory.py#L65-L68) · [context_window.py L53–55](../context_window.py#L53-L55) · [context_window.py L86–89](../context_window.py#L86-L89)

### General retrieval

Tool descriptions compete by group. The same query embedding scores notes and older questions. Preference files split by line, other notes split by page fragments. Speaker-only lexical search uses BM25 candidates from the whole query and individual clues, then computes normalized log-frequency and inverse-document-frequency scores. Style notes get priority and notes receive a random gamma bonus. Eligible complete entries are packed by character cost. [agent.py L236–278](../agent.py#L236-L278) · [agent.py L288–316](../agent.py#L288-L316) · [memory.py L119–155](../memory.py#L119-L155)

Preference learning looks for explicit wording and excludes lessons, several sensitive or one-off expressions, questions and hypothetical statements. `remember` appends Markdown, rereads its ending and reports verification. Exact duplicate preference lines are skipped. Conflicting preferences can coexist. Filtering applies to this note-writing path. The full user event has already been saved. [agent.py L373–400](../agent.py#L373-L400) · [agent.py L491–500](../agent.py#L491-L500) · [agent.py L528–535](../agent.py#L528-L535)

### Deeper search

The speaker may request recall or the evidence check can dispatch it in advance. `Recall` rebuilds labeled passages of up to one fifth of a page and combines BM25 normalized by its peak with embedding similarity. Session or turn filters narrow the search. Results pack into twice the reader budget and stop at the first oversized candidate. A follow-up can merge two result sets within that same allowance. [agent.py L552–565](../agent.py#L552-L565) · [memory.py L195–255](../memory.py#L195-L255) · [memory.py L284–305](../memory.py#L284-L305)

Topic grouping subtracts the result-set mean vector, requires positive residual similarity with all members of a group and sorts each group by source turn and passage order. Ranking still determines what can be removed. Date labels depend on question wording and transcript headers. The worker can follow clues and ask a document specialist. Original reader selection is restored afterward. [memory.py L158–192](../memory.py#L158-L192) · [memory.py L257–318](../memory.py#L257-L318) · [context_window.py L56–59](../context_window.py#L56-L59)

## Audit findings

- **Cache compatibility.** The vector key contains only the text. A changed embedding deployment can leave stale or dimensionally incompatible vectors under identical keys. A dimension mismatch can affect ranking before a reply is generated. [agent.py L181–193](../agent.py#L181-L193) · [agent.py L263–266](../agent.py#L263-L266)
- **Growth cost.** The automatic path iterates older questions. The deeper path reconstructs its passage list and lexical index from the profile each time. Caching vectors reduces inference work while leaving scans and ranking dependent on corpus size. [agent.py L508–537](../agent.py#L508-L537) · [memory.py L195–239](../memory.py#L195-L239)
- **Provenance matters.** A prior assistant answer remains a statement by the assistant. The worker preserves speaker labels, but retracting a turn does not automatically remove copies in independent notes or raw events. [agent.py L112–128](../agent.py#L112-L128) · [memory.py L200–223](../memory.py#L200-L223)

**Acceptance check · pending.** Discuss two options, have the assistant introduce a name, then return to it after enough ordinary dialogue to move the pair outside recent history. Inspect the actual speaker input for one complete pair and overlapping excerpts. Reopen the window and confirm the earlier exchange is still searchable across sessions.

[Return to the audit index](README.md)
