# Inhabyt documentation

[Project overview](../README.md) · [User guide](guide.md) · [Architecture](architecture.md) · [Technical reports](#system-reports)

## Using Inhabyt

[Install and set up your agent](guide.md#get-started) on a Linux desktop, then try the [voice controls and terminal commands](guide.md#everyday-controls).

| I want to… | Start here |
|---|---|
| Teach a routine and change it later | [How June learned the fireplace routine](fireplace.md) · [Inspect a saved skill](guide.md#check-what-your-agent-saved) |
| Use my own applications | [Firefox playback](guide.md#browser-and-playback) · [Connect Gmail](guide.md#connect-gmail) |
| Work on a long draft | [Read, write and revise documents](guide.md#long-documents) |
| Change the local setup | [Choose models](guide.md#models-and-configuration) · [Manage profiles and backups](guide.md#profiles-and-maintenance) |

## Inside the agent

The [architecture diagram](architecture.md) follows a request from the microphone or keyboard through retrieval, tool use and the final reply. The [conversation memory evaluation](memory-results.md) breaks down recall across nine sessions by question type.

## System reports

| Report | Questions covered |
|---|---|
| [01 · Installation and identity](01-installation.md) | How does the wizard install dependencies, discover the PC and establish a profile? |
| [02 · Interface and voice](02-interface-voice.md) | What reaches the transcript, when is the wake word optional and what does Stop interrupt? |
| [03 · Orchestration](03-orchestration.md) | How do private tool turns, scoped workers, receipts and final replies interact? |
| [04 · Context and generation](04-context.md) | Which limits count tokens, bytes or characters? What happens under pressure? |
| [05 · Memory](05-memory.md) | How do both speakers, notes, session recall, deeper searches and retractions interact? |
| [06 · Persona and decisions](06-persona-decisions.md) | How are mannerisms, action handoff and evidence checks selected? |
| [07 · Skills and super-tools](07-skills.md) | What can be taught, selected, verified and reused? |
| [08 · Overnight maintenance](08-maintenance.md) | Which changes qualify for review, publication and invalidation? |
| [09 · Long-input reader](09-reader.md) | How do large files, messages and tool results become searchable sources? |
| [10 · Writer and proofreading](10-writer.md) | How does a writing project resume, publish, support edits and return to the reader? |
| [11 · Files, commands and plugins](11-execution.md) | What executes locally, what is validated and what can fail after execution? |
| [12 · Desktop, devices and vision](12-desktop.md) | How are applications, cameras, screenshots, audio and players observed and controlled? |
| [13 · Browser and media](13-browser.md) | How does the agent select a browser, check playback and learn replay routines? |
| [14 · Network services](14-services.md) | What leaves the PC through downloads, Gmail and optional external AI? |

## Technical audits

**22 December 2026 · Working-tree source review.** Start with the [architecture and request trace](architecture.md) for the full system or use the table below to investigate one behavior. The [source inventory](sources.md) records the Git base, local changes and file hashes. The linked source lines refer to that working tree.

### Findings from the review

| Finding | Why it matters |
|---|---|
| **Resolved · packaging**<br>[Both required modules are tracked](sources.md) | The repository includes the memory dependency used in [setup](../setup#L39-L46) and the writer imported by [ordinary tool construction](../agent.py#L613-L616). |
| **High · local access**<br>[Commands and plugins inherit desktop-user permissions](11-execution.md) | A model-visible tool list controls selection. Shell and plugin execution can access resources beyond the work folder. [Execution code](../actions.py#L149-L158) |
| **High · privacy**<br>[Full requests and results enter the journal](14-services.md) | Connected-service content can persist even when it never becomes a preference or skill. [Result recording](../agent.py#L422-L458) |
| **High · recovery**<br>[Document publication precedes indexing](10-writer.md) | A failed return can follow a successful file save. Check the destination before repeating work. [Publication order](../writer.py#L301-L331) |
| **Operational**<br>[Browser verification differs by backend](13-browser.md) | Firefox checks a matching audio stream and window. Chromium checks the player and time advance. [Firefox](../firefox_player.py#L67-L100) · [Chromium](../browser.py#L194-L222) |
| **Operational**<br>[A memory candidate can miss the final prompt](04-context.md) | Diagnosis requires the fitted model input as well as retrieval rankings. [Removal order](../context_window.py#L84-L101) |

These priorities describe potential impact from the code paths. They do not measure incident frequency. The reports identify inspection findings and label unrun acceptance checks explicitly.

[Project overview](../README.md) · [User guide](guide.md) · [Memory evaluation](memory-results.md) · [Source inventory](sources.md)
