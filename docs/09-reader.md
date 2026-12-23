# 09 · Long inputs, document indexing and source specialists

## Intake paths

| Input | Handling | Source |
|---|---|---|
| Long message | Journal the entire message. Classify the opening and closing paragraph fragments as directions, then read the whole message as source material. | [agent.py L491–504](../agent.py#L491-L504) · [agent.py L545–548](../agent.py#L545-L548) · [reader.py L133–146](../reader.py#L133-L146) |
| File | Extract text from Word paragraphs and tables, ODT paragraphs and headings, `pdftotext` output or ordinary text. Dispatch uses the reader for a large result or a file exceeding one character page. | [actions.py L41–44](../actions.py#L41-L44) · [documents.py L10–26](../documents.py#L10-L26) · [agent.py L451–466](../agent.py#L451-L466) |
| Other tool output | Save the original serialized result before processing. Oversized values enter the reader. Explicit source and memory lookups take the paging route to avoid recursively summarizing earlier results. | [agent.py L436–468](../agent.py#L436-L468) |
| Authored manuscript | Publish a manuscript receipt and pass the extracted text with authored section offsets to the same reader. | [writer.py L317–330](../writer.py#L317-L330) |

`large` uses a fast character threshold above four times the reader budget or a byte precheck followed by measured worker size. This differs from the file-specific page rule. The default reading budget is 2,275 tokens for a recognized worker tokenizer. [reader.py L15–26](../reader.py#L15-L26) · [Context report](04-context.md)

## From input to evidence

1. **Partition.** `spans` maps worker token starts back to character offsets, or builds byte offsets in fallback mode. It balances the remaining text across the required number of blocks. Candidate boundaries score by structural strength, from whitespace up to headings, with penalties in roughly 10% distance bands. Ties favor lower vocabulary overlap across the boundary, then proximity. A hard boundary is possible when there is no suitable marker. [reader.py L48–92](../reader.py#L48-L92)
2. **Extract.** The reader numbers statements under headings while preserving wrapped prose. A worker chooses a main statement, optional detail and qualification. Selected IDs are validated, deduplicated and rendered from source text. Topics and the reported requests field for pastes are generated. Relevant reading lessons enter the selection prompt. [reader.py L95–104](../reader.py#L95-L104) · [reader.py L148–187](../reader.py#L148-L187) · [skills.py L229–237](../skills.py#L229-L237)
3. **Check coverage.** Each block contributes to a rolling SHA-256 digest. The final value must equal the digest of the original event text. Section events preserve offsets, topics and notes. If the overview is still large, another extraction pass attempts to reduce it and stops when measured size fails to decrease. [reader.py L189–192](../reader.py#L189-L192) · [reader.py L226–254](../reader.py#L226-L254)
4. **Index.** Build one BM25 index over passage fragments and another over titles and generated topics. Keep numeric line positions, block IDs and headings. A file becomes a named document when it has an outline, uses the composed path or spans multiple blocks. File labels resolve to absolute paths. [reader.py L194–220](../reader.py#L194-L220) · [reader.py L255–279](../reader.py#L255-L279)
5. **Query.** An exact phrase returns nearby fragments. Otherwise rank using heading matches, normalized passage BM25, embedding similarity and a quarter-weight normalized topic score. Automatic mode can abstain. Category labels guide selection, while the reported lines come from the source. [reader.py L29–45](../reader.py#L29-L45) · [reader.py L376–414](../reader.py#L376-L414)

The boundary algorithm uses structural markers and term overlap. BM25 operates later during retrieval. These are distinct places to investigate poor segmentation and poor evidence selection.

## Reopening and citation semantics

On startup the latest document event for each label wins. A named request matches the longest normalized path, filename, stem or title. Ties require a path. A fresh-read request can expose `read_file` again. Reopening a cold snapshot checks the stored source digest and rebuilds section indexes from journal events. The live disk file is not consulted by that check. [reader.py L119–131](../reader.py#L119-L131) · [reader.py L281–353](../reader.py#L281-L353)

`ask_document` creates a scoped worker with current compatible skill bodies, selected passages and sometimes an overview. Its `consult_source` calls are bound to the designated receipt. Exact line ranges split extracted text on newlines. PDF page lookup uses form feeds. Authored sections use saved offsets. Without an outline, a numeric tool section addresses a reading block. Printed section headings can be matched separately in conversational context. [reader.py L355–374](../reader.py#L355-L374) · [reader.py L416–491](../reader.py#L416-L491) · [agent.py L671–705](../agent.py#L671-L705)

## Audit findings

- **Coverage is mechanical.** Matching digests establish that partitioning covered the recorded extracted text in order. They cannot establish whether extraction omitted a diagram, whether selected statements cover every exception or whether a generated answer is correct. A scanned PDF has no OCR fallback in this extraction path. [documents.py L10–26](../documents.py#L10-L26) · [reader.py L165–187](../reader.py#L165-L187) · [reader.py L234–246](../reader.py#L234-L246)
- **A snapshot can become stale.** Editing a file outside Inhabyt leaves its historical copy queryable. A small reread can clear the open source without replacing a prior named document entry. Check the receipt and path when freshness matters. [agent.py L456–466](../agent.py#L456-L466) · [reader.py L255–265](../reader.py#L255-L265) · [reader.py L338–353](../reader.py#L338-L353)
- **Middle-only directions can be missed.** Framing considers the two edges of a paste. Material in the middle still reaches the reader, but a direction there may never become the active task. [reader.py L133–146](../reader.py#L133-L146) · [agent.py L495–502](../agent.py#L495-L502)
- **Open sources and saved documents have different lifetimes.** A large web return can remain open in a running process. Only qualifying file sources get the named-document event used for automatic reconstruction after restart. The original tool receipt can still be reopened separately. [reader.py L119–131](../reader.py#L119-L131) · [reader.py L257–265](../reader.py#L257-L265) · [agent.py L470–478](../agent.py#L470-L478)

**Acceptance check · pending.** Read a real multi-section document, ask for the main point and an exception near the end, then request the exact supporting lines. Compare them with the extracted file. After an external update, compare a historical question with an explicit fresh read and check source receipts.

[Return to the audit index](README.md)
