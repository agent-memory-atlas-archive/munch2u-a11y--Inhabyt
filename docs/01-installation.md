# 01 · Installation, identity and machine discovery

**Boundary.** The shell launcher chooses the execution environment. The installer prepares binaries and models. Normal agent startup identifies hardware and creates local knowledge about this machine. “Hatching” here means discovery, profile configuration and indexing. Model weights stay unchanged. [inhabyt L1–16](../inhabyt#L1-L16) · [agent.py L139–161](../agent.py#L139-L161) · [identity.py L113–145](../identity.py#L113-L145)

## Paths into the application

| Entry | Decision and effect | Implementation |
|---|---|---|
| `./inhabyt` | Resolve the checkout via the script's real path. A missing virtual environment or ready marker opens the GTK wizard with system Python. A ready checkout runs the app with its own interpreter. | [inhabyt L3–16](../inhabyt#L3-L16) |
| `./inhabyt --setup` | Always open the wizard. It shows the checkout artwork, starts setup in a process group, consumes progress lines and handles interruption on window close. | [launcher.py L18–51](../launcher.py#L18-L51) · [launcher.py L65–125](../launcher.py#L65-L125) · [launcher.py L127–193](../launcher.py#L127-L193) |
| First terminal request | An argument bypasses the graphical first-install branch and can initiate setup before running the requested command. | [inhabyt L10–16](../inhabyt#L10-L16) |
| `./inhabyt --maintain` | Run maintenance directly using the checkout interpreter. This branch assumes installation has already succeeded. | [inhabyt L7–9](../inhabyt#L7-L9) |

### Installation order and side effects

1. `setup` checks command availability, GTK import and local Ollama access. The environment uses system Python with access to system site packages. It installs dependencies and Playwright Chromium. [setup L1–20](../setup#L1-L20) · [requirements.txt L1–18](../requirements.txt#L1-L18)
2. Setup prepares the Piper voice and Whisper model, resolves the memory checker's checkpoint or model tag, then checks the configured speaker, optional worker, checker, auxiliary model and embedding model. A local tag satisfying `ollama show` skips its pull. [setup L22–50](../setup#L22-L50)
3. Generated application entries embed the absolute checkout location. Desktop copies are optional. A supported systemd user session also receives a oneshot service and persistent 03:00 timer. The ready marker is written last. [setup L52–109](../setup#L52-L109)

The wizard and main window share the application icon, CSS and status lamp. Wizard progress depends on setup lines beginning with `==> `. The app maps status text prefixes to lamp states. Changing installer or status wording can therefore change visible feedback. [launcher.py L18–51](../launcher.py#L18-L51) · [launcher.py L127–165](../launcher.py#L127-L165) · [app.py L208–215](../app.py#L208-L215) · [inhabyt.css L29–36](../inhabyt.css#L29-L36)

## Profile and discovery

`INHABYT_*` takes priority over legacy `CLOSEDAI_*` and `JUNE_*` variables, in that order. The process sets a restrictive creation mask and resolves the profile data root before constructing the agent. Profile defaults include the assistant name, optional user's name, temperament, voice and microphone. Saving replaces the JSON file and updates the process copy. Voice assets default to the checkout's data directory even when the profile is redirected. [agent.py L17–25](../agent.py#L17-L25) · [identity.py L10–38](../identity.py#L10-L38)

The GUI opens first-run profile editing when the profile file is absent. The dialog captures the wake name, optional user name, starting temperament, voice and input device. [app.py L140–196](../app.py#L140-L196) The terminal constructs the agent directly. A different test, absence of `SELF.md`, controls whether the agent builds starter routines. These two first-run states can diverge. [app.py L28–36](../app.py#L28-L36) · [app.py L317–327](../app.py#L317-L327) · [agent.py L142–156](../agent.py#L142-L156)

PipeWire supplies input and output node names. A missing selected input falls back to the system default. Camera discovery checks device capabilities, and the inventory includes desktop entries, default handlers and GPU information. The agent removes its camera tool when it finds no cameras. A discovered camera does not establish support for motor control. [identity.py L41–99](../identity.py#L41-L99) · [agent.py L142–147](../agent.py#L142-L147) · [desktop.py L40–52](../desktop.py#L40-L52)

Starter routines depend on output devices, registered tools and default document or spreadsheet apps. They record how to launch those applications, leaving new files unsaved. The generated operating guide includes the profile, memory description, hardware and available tools. It is replaced when its generated content changes. Put durable user edits in skills or profile settings. [skills.py L134–147](../skills.py#L134-L147) · [identity.py L102–150](../identity.py#L102-L150)

## Audit findings

- **Packaging finding resolved.** The initial audit found two required modules outside the Git index. Both are now tracked. Setup imports `memory` before model preparation and the standard tool builder imports `writer`. See the [source inventory](sources.md) and [setup L39–50](../setup#L39-L50).
- **A move can break launch and scheduled work.** Both shortcut and service refer to absolute paths. Regenerate the entries from the destination after a move. A shell-only data-root override also need not reach the systemd user manager. Compare the effective profile before relying on scheduled maintenance. [setup L56–65](../setup#L56-L65) · [setup L79–104](../setup#L79-L104) · [agent.py L17–25](../agent.py#L17-L25)
- **Readiness depends on a file marker.** The installer writes the marker on success but leaves a previous marker in place during refresh. Package state and installed Ollama tags can vary across machines. A failed refresh can still enter the normal startup branch. [inhabyt L10–16](../inhabyt#L10-L16) · [setup L14–20](../setup#L14-L20) · [setup L48–50](../setup#L48-L50) · [setup L108–109](../setup#L108-L109)
- **Indexing can be deferred.** Guide creation precedes embedding. Initial indexing failures log `setup_error` and leave the guide in place. On restart, check retrieval and the event record before concluding that first-run indexing completed. [agent.py L148–161](../agent.py#L148-L161) · [identity.py L146–150](../identity.py#L146-L150)

**Acceptance check · pending.** On a fresh Linux user account, install through the wizard, choose an identity, check the generated guide against visible devices, then restart. Confirm that the desktop entry and timer resolve to the same checkout and intended data root. Check startup with no camera and with a disconnected preferred microphone.

[Return to the audit index](README.md)
