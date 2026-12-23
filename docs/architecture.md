# Inhabyt architecture · A request from entry to evidence

**Review date · 22 December 2026.** This is a source review of the [recorded working tree](sources.md). The numbered reports describe the code paths and their limits. A check marked pending is a proposed real-user check, with no implied execution result.

## Runtime topology

```mermaid
flowchart TD
    Shell["inhabyt"] --> Wizard["GTK setup and shell installer"]
    Shell --> UI["GTK or terminal"]
    Shell --> Night["Separate maintenance process"]
    Mic["PipeWire, VAD and Whisper"] --> UI
    UI --> Ask["Agent.ask"]
    Ask --> Evidence["Recent pairs, session, notes and skills"]
    Evidence --> Decision["Tone, routing and evidence decisions"]
    Decision --> Loop["Speaker loop"]
    Decision --> Task["Task loop"]
    Decision --> Memory["Recall worker"]
    Loop --> Task
    Loop --> Memory
    Task --> Dispatch["Tool dispatch"]
    Dispatch --> PC["Files, apps, devices and services"]
    Dispatch --> Docs["Reader and writer"]
    Memory --> Docs
    Docs --> Fit["Shared generation and prompt fitting"]
    Loop --> Fit
    Task --> Fit
    Fit --> Ollama["Local Ollama"]
    Ask --> Journal[("Profile journal and files")]
    Dispatch --> Journal
    Night --> Journal
    Journal --> Evidence
    Loop --> Reply["Final answer"]
    Reply --> UI
    UI --> Audio["Optional Piper and PipeWire"]
```

Arrows show how components exchange work and data. A direct task handoff is recorded as the speaker's opening tool exchange. Most specialists reuse the same Agent, Python process and event store. The scheduled reviewer is a separate process. Desktop commands, plugin calls and media clients can launch further processes. [inhabyt L1–16](../inhabyt#L1-L16) · [app.py L229–254](../app.py#L229-L254) · [agent.py L590–611](../agent.py#L590-L611) · [agent.py L662–706](../agent.py#L662-L706) · [maintenance.py L113–125](../maintenance.py#L113-L125)

## Execution and state ownership

| Owner | Lifetime | State and responsibility |
|---|---|---|
| Checkout and installer | Until moved or refreshed | Source, virtual environment, voice assets, shared UI assets, shortcuts and timer installation. [setup L14–23](../setup#L14-L23) · [setup L52–109](../setup#L52-L109) |
| User profile | Across launches | Identity, generated guide, notes, skills, plugin code, browser profile, captures, journal, drafts and service credentials. [identity.py L10–30](../identity.py#L10-L30) · [agent.py L95–131](../agent.py#L95-L131) · [skills.py L164–177](../skills.py#L164-L177) · [actions.py L111–117](../actions.py#L111-L117) · [browser.py L57–70](../browser.py#L57-L70) · [desktop.py L41–52](../desktop.py#L41-L52) · [writer.py L78–86](../writer.py#L78-L86) · [services.py L11–20](../services.py#L11-L20) |
| Agent instance | Window or terminal process lifetime | SQLite connection, session ID, reader indexes, browser state, built-ins and cancellation event. [agent.py L95–147](../agent.py#L95-L147) · [reader.py L119–131](../reader.py#L119-L131) · [browser.py L11–17](../browser.py#L11-L17) |
| Request | One user input through final response | User event, selected skills, focus, pending pages, browser preference override, recent and retrieved evidence. [agent.py L491–560](../agent.py#L491-L560) · [skills.py L58–74](../skills.py#L58-L74) · [browser.py L19–34](../browser.py#L19-L34) |
| Nested model loop | Until answer, interruption or failure | Current task, visible functions, complete tool exchanges and archived result labels. [agent.py L662–706](../agent.py#L662-L706) · [context_window.py L45–101](../context_window.py#L45-L101) |

## Compute paths

| Responsibility | Model or engine selected by this tree | Evidence |
|---|---|---|
| Main response | `INHABYT_MODEL`, default `qwen3.5:9b` | [agent.py L26–36](../agent.py#L26-L36) · [agent.py L685–690](../agent.py#L685-L690) |
| Task, reader, writer and review | `INHABYT_WORKER`, defaults to main model | [agent.py L26–28](../agent.py#L26-L28) · [reader.py L165–177](../reader.py#L165-L177) · [writer.py L93–97](../writer.py#L93-L97) · [maintenance.py L31–44](../maintenance.py#L31-L44) |
| Embeddings | `qwen3-embedding:0.6b` via localhost with truncation disabled | [agent.py L181–193](../agent.py#L181-L193) |
| Decisions | Default D1 through local Transformers on CUDA when available, otherwise CPU. Alternative choices change the routing path. | [memory.py L17–62](../memory.py#L17-L62) · [persona.py L90–119](../persona.py#L90-L119) |
| Vision and plugin synthesis | Explicit `qwen3.5:4b` calls | [actions.py L93–109](../actions.py#L93-L109) · [actions.py L118–139](../actions.py#L118-L139) |
| Voice | CPU Whisper, Piper and PipeWire | [voice.py L14–47](../voice.py#L14-L47) |
| Optional external assistance | Explicitly configured HTTP service | [services.py L73–83](../services.py#L73-L83) |

Changing the main model does not automatically replace all inference paths. Ollama chooses where to run each model. Inhabyt logs the loaded models after a response for diagnostics. The decision model independently selects CUDA or CPU through PyTorch. A speech failure can occur after a complete text answer. [agent.py L341–359](../agent.py#L341-L359) · [memory.py L35–43](../memory.py#L35-L43) · [app.py L13–25](../app.py#L13-L25)

## How to investigate a disputed answer

Follow evidence in this order. Event IDs and history IDs belong to separate tables. A `source` field means the user event on an answer but can mean a source receipt elsewhere. Use the emitting function to interpret it.

1. **Find the turn.** Match the visible exchange to `history.id` and the `answer` event's `turn`. Use that event's `source` and `session` to recover the original request. A failed request may have a user event and no history row. [agent.py L491–500](../agent.py#L491-L500) · [agent.py L573–587](../agent.py#L573-L587)
2. **Reconstruct input.** Compare `retrieval` candidates with the actual `input.messages`, `budget.retrieved` and `budget.session_turn`. Excerpt IDs are hashes of labeled text. A high retrieval rank alone does not prove inclusion. [agent.py L300–316](../agent.py#L300-L316) · [context_window.py L9–10](../context_window.py#L9-L10) · [context_window.py L76–83](../context_window.py#L76-L83) · [agent.py L325–329](../agent.py#L325-L329)
3. **Separate model proposal from execution.** `output` records a model message. A tool call event precedes execution. A result links back by call ID. Match the nested result with the outer task's summary. The speaker can finish without running a tool. [agent.py L344–355](../agent.py#L344-L355) · [agent.py L422–468](../agent.py#L422-L468) · [agent.py L685–705](../agent.py#L685-L705)
4. **Check the external effect.** For a file, read it back. For a player, identify the browser and inspect its current state. For an application launch, look for the window. For a document claim, reopen the supporting source lines. Each tool proves a different postcondition. [actions.py L18–24](../actions.py#L18-L24) · [browser.py L235–250](../browser.py#L235-L250) · [desktop.py L64–73](../desktop.py#L64-L73) · [reader.py L453–491](../reader.py#L453-L491)
5. **Inspect delivery and learning separately.** The final history insert precedes routine learning, GUI display and speech. A later error can coexist with earlier success. [agent.py L573–587](../agent.py#L573-L587) · [app.py L13–25](../app.py#L13-L25)

## Cross-system failure boundaries

- **No transaction spans desktop effects, history, speech and learning.** A partial failure calls for checking the last completed side effect before retrying. This is especially important for sending mail and publishing documents. [services.py L65–71](../services.py#L65-L71) · [writer.py L301–331](../writer.py#L301-L331)
- **Several components share the profile.** The maintenance lock coordinates maintenance runs. It does not serialize ordinary chat, browser actions or other profile writers. The reviewer rechecks its publication inputs separately. [maintenance.py L172–192](../maintenance.py#L172-L192) · [agent.py L106–128](../agent.py#L106-L128)
- **Prompt size and stored data grow differently.** Fitting removes complete context items, while the journal can retain raw results, model inputs and extracted manuscripts. The profile can grow even with a stable model window. [context_window.py L84–101](../context_window.py#L84-L101) · [agent.py L328–329](../agent.py#L328-L329) · [agent.py L444–458](../agent.py#L444-L458) · [writer.py L319–330](../writer.py#L319-L330)
- **Two modules are required for startup.** Keep `memory.py` and `writer.py` with the application even on systems that do not use long-form writing. See [source inventory](sources.md). [setup L39–50](../setup#L39-L50) · [agent.py L613–614](../agent.py#L613-L614)

[Return to the audit index](README.md)
