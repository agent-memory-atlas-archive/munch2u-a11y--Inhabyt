# 10 · Writing projects, revision and proofreading

## Choosing an output path

Short text uses exclusive creation and text read-back. Long composition accepts a brief and optional reference. The speaker sees `compose_document` when `long_request` matches an authoring verb plus a size or format cue. Its estimate uses two tokens per word, 600 per page or chapter, or the supplied token count. Certain terms and a DOCX filename can trigger it directly. The delegated files suite also exposes composition. [actions.py L18–24](../actions.py#L18-L24) · [actions.py L46–61](../actions.py#L46-L61) · [writer.py L26–36](../writer.py#L26-L36) · [agent.py L624–648](../agent.py#L624-L648)

## Project lifecycle

| Stage | State and decisions | Implementation |
|---|---|---|
| Identify | Resolve the destination and hash its path into a profile-specific writing directory. Accept Markdown, plain text or DOCX. Store `draft.json` and `AGENT.md` there. | [writer.py L78–97](../writer.py#L78-L97) |
| Open or resume | Reject existing output files. Load compatible unfinished state. A different brief or a completed digest prevents reuse. | [writer.py L114–124](../writer.py#L114-L124) |
| Gather | Use the current long request or tool brief, plus active non-shortcut methods. An optional reference becomes a reader snapshot. Select verbatim source sentences by numbered ID. | [writer.py L99–112](../writer.py#L99-L112) · [writer.py L125–138](../writer.py#L125-L138) |
| Plan | Request a title, editorial rules and ordered headings, goals and word allocations. Persist the guide and draft. | [writer.py L14–23](../writer.py#L14-L23) · [writer.py L139–149](../writer.py#L139-L149) |
| Draft and review | For each section, fill missing prose and checkpoint it. Review that prose and checkpoint again before continuing. | [writer.py L150–160](../writer.py#L150-L160) · [writer.py L228–280](../writer.py#L228-L280) |
| Assemble | Inspect paragraph openings across section groups, consider whole-paragraph cuts, retain at least one paragraph in each changed section and regenerate continuity notes. | [writer.py L162–203](../writer.py#L162-L203) |
| Publish | Render to a same-directory temporary file. Compare extraction, link a new file or replace a checked revision, reread the destination and persist the final digest. Register an outline with the reader. | [writer.py L301–338](../writer.py#L301-L338) |

### Context and continuity

`Writer.context` supplies the project brief, cited source evidence, goal-specific reader context, neighboring prose and other sections' goals or continuity notes. If the notes exceed a reader budget, BM25 ranks them against the current goal. These items use ordinary retrieval fitting, so the lowest-priority material may be released. A missing original reference receipt in the current document catalog blocks continuation. [writer.py L205–226](../writer.py#L205-L226) · [writer.py L93–97](../writer.py#L93-L97) · [context_window.py L84–101](../context_window.py#L84-L101)

The writer asks for approximately 80 words per paragraph. It removes empty paragraphs and paragraphs equal to the heading, then rejects an empty body. The review returns a summary and exact replacement suggestions. An overlap check rejects proposed insertions that reproduce an existing surrounding sentence. Continuity is re-extracted from the edited body. [writer.py L233–280](../writer.py#L233-L280)

### Revision and proofreading have separate contracts

`revise_document` requires the path-linked project. Section zero lists its outline. A nonzero section requires an unchanged file digest and a nonempty instruction. The revision must apply at least one edit with none skipped. The digest is checked again before replacement. The writer renders the whole project and refreshes the reader snapshot. [writer.py L282–330](../writer.py#L282-L330)

`proofread` extracts an existing document, splits by ordinary character pages and requests corrections for each block independently. `apply_edits` ignores unchanged pairs, skips empty, ambiguous or overlapping edits and applies remaining spans in reverse offset order. The output is a new Markdown or plain-text copy, including for Word, ODT and PDF input. [actions.py L75–83](../actions.py#L75-L83) · [documents.py L29–70](../documents.py#L29-L70)

## Audit findings

- **Publication can succeed before indexing fails.** The final destination and checkpoint exist before the manuscript event, outline lookup and reader processing complete. A late tool error can leave a valid file. Inspect the target and its digest before retrying. [writer.py L301–331](../writer.py#L301-L331)
- **Verification covers serialization.** DOCX rendering uses defined title, heading and paragraph styles. Read-back compares extracted text. It does not evaluate pagination, factual support, requested word-count tolerance or literary quality. The returned count uses whitespace splitting on the entire rendered text, including headings. [writer.py L39–75](../writer.py#L39-L75) · [writer.py L307–338](../writer.py#L307-L338)
- **Structural cuts use partial evidence.** A paragraph opening represents the entire paragraph during structural review. A unique later fact can disappear with a redundant opening. The cut record preserves removed prose. Continuity is refreshed, while the returned section summary can still describe the pre-cut version. [writer.py L167–203](../writer.py#L167-L203) · [writer.py L278–280](../writer.py#L278-L280) · [writer.py L331–338](../writer.py#L331-L338)
- **Project identity follows the path.** Moving an authored document does not migrate its hashed project directory. External modifications block the next section revision. The pre-replace digest check and replacement are separate filesystem operations. [writer.py L78–86](../writer.py#L78-L86) · [writer.py L282–314](../writer.py#L282-L314) · [actions.py L63–73](../actions.py#L63-L73)
- **General methods are learned through skills.** The planning pass includes all active non-shortcut methods. The independent proofreading loop supplies the instruction and text directly. An unrelated active method can influence a plan, and a proofreading preference must reach the proofreading instruction to matter there. [writer.py L125–131](../writer.py#L125-L131) · [documents.py L53–66](../documents.py#L53-L66)

**Acceptance check · pending.** Request a multi-section document using a real reference and a taught method. Open the output in its normal editor, check a factual qualification, ask about a specific authored section and request one precise change. Compare the unaffected sections and reread the changed passage through the reader.

[Return to the audit index](README.md)
