# 11 · Local files, commands and generated plugins

## Filesystem contract

`path` expands the home directory and resolves relative input under the profile's `work` directory. Absolute paths pass through. There is no containment check for parent components or symlinks. The work folder is a default location. All these operations inherit the process user's filesystem permissions. [actions.py L13–30](../actions.py#L13-L30)

| Operation | What is checked | Limit of the result |
|---|---|---|
| List | Require a directory and return sorted relative glob matches. [actions.py L32–39](../actions.py#L32-L39) | Results are materialized before the reader or paging can reduce prompt size. |
| Read | Dispatch by suffix through the shared extractor. [actions.py L41–44](../actions.py#L41-L44) · [documents.py L10–26](../documents.py#L10-L26) | Extracted text can omit layout and embedded media. |
| Create | Create parent directories, open exclusively and compare text after writing. [actions.py L18–24](../actions.py#L18-L24) · [actions.py L46–49](../actions.py#L46-L49) | A read-back exception occurs after creation. No automatic rollback follows. |
| Move | Require a source file and unused destination, create parents, move, then check the old path and new file. [actions.py L63–73](../actions.py#L63-L73) | Existence checks do not compare file contents or update associated writing projects. |
| Command | Run Bash with `-c` in the work directory. Capture both output streams and raise on nonzero exit. [actions.py L85–91](../actions.py#L85-L91) | Exit zero says the command reported success. Check the intended effect separately. |

## Plugin lifecycle

1. `build_plugin` requires a public Python identifier that does not collide with a built-in. It loads the previous JSON if present and asks the fixed `qwen3.5:4b` model for a complete Python tool accepting a single string. [actions.py L111–127](../actions.py#L111-L127)
2. Strip fences, run Pyflakes through the active interpreter and feed distinct diagnostics back to the model. A repeated diagnostic stops the repair loop. Compile the resulting source before publication. [actions.py L127–139](../actions.py#L127-L139)
3. Compare the previous file with current contents, save a JSON specification through an exclusive temporary path, replace the target and register a pinned method. The installation result explicitly reports `tested=False`. [actions.py L140–147](../actions.py#L140-L147)
4. On invocation, execute the installed code in a separate Python process with one argument, collect stdout and report nonzero exits. Ordinary tool refresh reconstructs these methods from the profile's plugin files. [actions.py L149–160](../actions.py#L149-L160) · [agent.py L163–171](../agent.py#L163-L171)

### Where the capability boundary sits

Generated code and shell commands execute as the local user. Scope checks decide which tools a model can name. Once selected, these two tools can operate beyond the current work directory. The subprocess inherits the host environment. A separate process does not itself restrict filesystem, credentials or network access. [agent.py L422–430](../agent.py#L422-L430) · [actions.py L85–91](../actions.py#L85-L91) · [actions.py L149–158](../actions.py#L149-L158)

## Audit findings

- **Installation cannot establish functionality.** Static checks and Python compilation do not exercise runtime imports, service authentication, outputs or side effects. Treat a plugin as untested until invoked with a real request and its result checked. [actions.py L125–158](../actions.py#L125-L158)
- **A broken plugin can obstruct unrelated requests.** Refresh calls `plugin` for each installed JSON before matching skills. The loader directly decodes the file and reads its description. A malformed JSON file or missing description can raise during initialization or before a new turn reaches the model. [agent.py L142–148](../agent.py#L142-L148) · [agent.py L163–171](../agent.py#L163-L171) · [agent.py L501–506](../agent.py#L501-L506) · [actions.py L149–160](../actions.py#L149-L160)
- **Cancellation is cooperative.** Both shell and plugin invocations wait synchronously with captured output. The stop check runs before dispatch and cannot interrupt the active subprocess through these methods. Large outputs accumulate before result handling. [agent.py L177–179](../agent.py#L177-L179) · [agent.py L422–458](../agent.py#L422-L458) · [actions.py L85–91](../actions.py#L85-L91) · [actions.py L149–158](../actions.py#L149-L158)
- **Plugin edits have a race window.** Comparing previous contents and replacing the destination are separate operations. The fixed temporary filename can remain after an interrupted save, blocking a later exclusive create. [actions.py L18–24](../actions.py#L18-L24) · [actions.py L139–145](../actions.py#L139-L145)

**Acceptance check · pending.** Ask for a tool to summarize file types in a chosen folder. Invoke it on a real directory and compare with the file manager. Restart and invoke it again. Change the requested grouping and confirm both the updated result and preservation of the original files.

[Return to the audit index](README.md)
