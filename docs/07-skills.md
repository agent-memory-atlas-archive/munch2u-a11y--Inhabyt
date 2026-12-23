# 07 · Skills, super-tools and specialization

## What gets persisted

A skill lives under the active profile at `skills/<name>/SKILL.md`. YAML holds its name, description and metadata. The body holds the method. The containing folder is the catalog key. The loader hashes that key plus the full text, reports malformed entries and reads the latest maintenance snapshot. A lesson bypasses derived plans so edits target the underlying procedure. [skills.py L53–95](../skills.py#L53-L95)

`save_skill` normalizes the name, validates declared tools or groups and writes through a temporary file with read-back. During a recognized lesson the original lesson text replaces the model's proposed instructions. Saving a name replaces that skill's complete body and metadata. [skills.py L149–177](../skills.py#L149-L177)

| Mechanism | Scope and behavior | Code |
|---|---|---|
| Ordinary method | Instructions and declared tools. A worker receives the full active method while the speaker sees its description and delegation route. | [skills.py L199–227](../skills.py#L199-L227) · [agent.py L649–660](../agent.py#L649-L660) |
| Super-tool | A fixed schema named `run_<slug>` and ordered steps. Registered dynamically during skill activation. Revalidates supported steps, invokes built-ins and returns fresh results. | [skills.py L22–35](../skills.py#L22-L35) · [skills.py L179–197](../skills.py#L179-L197) |
| Plugin | A separately installed executable with its own schema and group. Reloaded from the profile during tool refresh. | [agent.py L163–171](../agent.py#L163-L171) · [Execution report](11-execution.md) |
| Library | A grouping based on the first recognized tool or group. Sets the worker specialty label and filters listings. | [skills.py L113–125](../skills.py#L113-L125) · [skills.py L199–209](../skills.py#L199-L209) · [agent.py L649–652](../agent.py#L649-L652) |

## Selection and activation

The matcher embeds names plus descriptions. An explicit name wins, with preference for a longer matching section name. Otherwise the best skill must exceed both 0.60 and the highest tool-group score. Learned shortcuts add approximate word checks and reject a set of alternatives or negations. Music-source fallback has its own vocabulary and control exclusions. [skills.py L239–274](../skills.py#L239-L274)

`use_skill` expands declared groups into tool names, tries binding the saved shortcut, pins the tools and logs activation. A binding failure logs `shortcut_unavailable` and retains the method. The ordinary task suite remains expandable. One match per selection pass does not imply one active skill per turn. [skills.py L199–227](../skills.py#L199-L227) · [agent.py L268–282](../agent.py#L268-L282) · [agent.py L357–371](../agent.py#L357-L371)

The reader inherits the current body of active file or reading methods, or compatible prior methods when no current ones match. Unrestricted methods qualify. Lesson mode suppresses inheritance. This is how a user can develop a particular analysis method without embedding a profession in the reader. [skills.py L229–237](../skills.py#L229-L237)

## How a routine becomes reusable

- **Machine discovery** can create sound and default-application shortcuts once. [skills.py L134–147](../skills.py#L134-L147)
- **Playback learning** requires a verified last result and stable URL. A named YouTube music request can establish the source preference. The worker suggests a short routine label that must occur in the request, previous clarification or subject. A saved video step retains its fullscreen choice. [skills.py L276–314](../skills.py#L276-L314)
- **Combined checks** require multiple completed repeatable reads and at least two distinct tool names. An existing active skill must have the matching tool set and no shortcut. Otherwise the model can suggest a previously unused name. [skills.py L315–343](../skills.py#L315-L343)
- **Overnight review** can derive a shortcut from repeated identical, argument-free observations of a source-bound skill. See [maintenance](08-maintenance.md). [skills.py L127–132](../skills.py#L127-L132) · [maintenance.py L47–93](../maintenance.py#L47-L93)

## Audit findings

**Two learning paths have different evidence requirements.** `routine` rejects a failed turn. The immediate `learn` route checks the completed subset and lacks that same overall failure guard. Earlier errors may coexist with a newly learned routine. Inspect the entire call sequence and the saved receipt IDs. [agent.py L439–450](../agent.py#L439-L450) · [skills.py L127–132](../skills.py#L127-L132) · [skills.py L288–336](../skills.py#L288-L336)

**The super-tool is the receipt boundary.** Bound steps call built-in methods directly. The outer dispatcher records one aggregate return. If a later step raises, earlier effects may exist without individually logged dispatch results. A plugin's arbitrary program cannot become a repeatable built-in merely by naming it in the skill. [skills.py L11–35](../skills.py#L11-L35) · [skills.py L179–197](../skills.py#L179-L197) · [agent.py L422–450](../agent.py#L422-L450)

**Specialization remains contextual.** Library grouping changes listing and worker instructions. Matching still evaluates the catalog. The implementation does not allocate independent model processes or segregated databases per library. [skills.py L116–125](../skills.py#L116-L125) · [skills.py L242–257](../skills.py#L242-L257) · [agent.py L649–660](../agent.py#L649-L660)

**Acceptance check · pending.** Teach a method for reviewing a recurring type of document. Use it on another file without naming the method, inspect which skill reached the worker and compare the output with the requested format. Correct the procedure and verify subsequent work reflects the edited Markdown.

[Return to the audit index](README.md)
