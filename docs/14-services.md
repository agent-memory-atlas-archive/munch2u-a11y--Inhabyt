# 14 · Downloads, Gmail and external AI

Inhabyt runs core inference locally. Its installation and connected tools have distinct network paths. The public downloader's URL checks apply to that downloader. Browser navigation, Gmail, the configured AI endpoint and generated code use other clients. [setup L14–50](../setup#L14-L50) · [downloads.py L15–44](../downloads.py#L15-L44) · [browser.py L77–101](../browser.py#L77-L101) · [services.py L23–36](../services.py#L23-L36) · [services.py L73–83](../services.py#L73-L83) · [actions.py L149–158](../actions.py#L149-L158)

## Public HTTPS files

`download_file` forwards a URL and filename to `public_download`. It requires a visible, printable basename and a separate absolute XDG Downloads directory. Existing entries and symlinks are rejected. [desktop.py L75–78](../desktop.py#L75-L78) · [downloads.py L24–34](../downloads.py#L24-L34)

For each hop the client validates the HTTPS URL, port and absence of embedded credentials, resolves the host and rejects non-global or multicast addresses. The connection uses the selected addresses with the original TLS hostname. Redirect targets are rechecked and a visited set identifies cycles. [downloads.py L15–21](../downloads.py#L15-L21) · [downloads.py L36–65](../downloads.py#L36-L65)

A 200 response streams into a temporary file. The client compares the advertised length when present, flushes, synchronizes and hard-links the completed file under its final name. It rereads the destination for its size and SHA-256. This establishes the saved bytes' identity. There is no comparison to an independently supplied publisher digest. [downloads.py L66–79](../downloads.py#L66-L79)

## Gmail

The `--connect-gmail` branch runs an installed-app OAuth flow using `google_credentials.json` from the profile. It requests read-only and send scopes, writes `gmail.json` and sets mode 0600. API requests create an authorized session for the current account, mapping missing credentials and refresh failures to a sign-in request. [app.py L343–348](../app.py#L343-L348) · [services.py L11–36](../services.py#L11-L36)

| Tool | Data and externally visible effect | Evidence |
|---|---|---|
| `inbox_count` | Requests total messages and unread message and thread counts for INBOX. | [services.py L43–46](../services.py#L43-L46) |
| `search_mail` | Queries ten messages per page, then makes a metadata request per returned message. The caller can pass the next page token. | [services.py L48–55](../services.py#L48-L55) |
| `read_mail` | Fetches raw MIME, decodes it and selects plain text preferentially, then HTML. Returns sender, subject, date and body. No attachment extraction or read-status mutation in this path. | [services.py L57–63](../services.py#L57-L63) |
| `send_mail` | Constructs an email, encodes it and immediately calls the send endpoint. The returned Gmail response is evidence of API acceptance. Recipient delivery requires separate evidence. | [services.py L65–71](../services.py#L65-L71) |

## Optional service

`ask_service` needs `INHABYT_AI_URL` and `INHABYT_AI_MODEL`. It adds a bearer credential when `INHABYT_AI_KEY` is set, sends one caller-supplied user message and takes the first returned message content. There is no automatic history upload in this function. The calling model can still include contextual material in that question. [services.py L73–83](../services.py#L73-L83) · [agent.py L17–19](../agent.py#L17-L19)

## Audit findings

- **Service content can persist locally.** Dispatcher call records contain arguments and result records contain complete values before paging. Read email, sent content and external prompts can therefore persist in the journal. Input logging can duplicate included excerpts. The automatic preference filter operates on a different path. [agent.py L328–329](../agent.py#L328-L329) · [agent.py L381–399](../agent.py#L381-L399) · [agent.py L422–458](../agent.py#L422-L458)
- **Sending is consequential at invocation.** Recipient clarification is described in the tool text. The method itself submits immediately. If a response is lost, inspect the sent mailbox before retrying to avoid duplicate delivery. [services.py L65–71](../services.py#L65-L71) · [agent.py L422–444](../agent.py#L422-L444)
- **The external endpoint is configuration-controlled.** The method uses the supplied URL directly and assumes the first choice has text. A missing model, connection failure or mismatched response format can surface as a tool failure. The downloader's HTTPS validation is not called here. [services.py L73–83](../services.py#L73-L83) · [downloads.py L15–21](../downloads.py#L15-L21)
- **Network requests can stall a turn.** The shown service calls and downloader do not set explicit request deadlines. Gmail search also performs serial per-message lookups. A slow dependency can block the synchronous dispatcher until control returns. [services.py L23–36](../services.py#L23-L36) · [services.py L49–55](../services.py#L49-L55) · [downloads.py L54–68](../downloads.py#L54-L68) · [agent.py L422–430](../agent.py#L422-L430)

**Acceptance check · pending.** On an already connected profile, compare unread counts and a known message with the mailbox UI and confirm read status is preserved. For a requested public file, compare its saved hash with a publisher-provided value when available. No outbound messages or service calls were made for this review.

[Return to the audit index](README.md)
