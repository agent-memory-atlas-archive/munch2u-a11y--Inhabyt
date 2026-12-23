# 12 · Installed apps, vision, devices and desktop media

## Application discovery and launch

Startup consults visible Gio desktop entries and attempts to resolve MIME handlers for documents, spreadsheets and HTTPS. `app_find` repeats discovery live and matches display names and IDs case-insensitively. `app_open` resolves an exact desktop ID, checks visibility and calls `launch` with no file arguments. Firefox also changes browser routing flags for the current request. [identity.py L82–92](../identity.py#L82-L92) · [desktop.py L54–73](../desktop.py#L54-L73)

The returned `launch_requested` establishes that Gio accepted the call. It cannot establish that a window appeared, the intended account was active or a new document was created. The starter skill itself describes a new file as unsaved. [desktop.py L64–73](../desktop.py#L64-L73) · [skills.py L141–147](../skills.py#L141-L147)

## Camera and vision path

Device discovery opens video nodes read-only, checks capture capability and lists matching pan, tilt, zoom and focus controls. Failed probes are skipped. Without a camera at startup, `camera_capture` is removed from the built-in set. Capture chooses an inventoried device and requests one V4L2 frame from FFmpeg, saved as a randomly named JPEG in the profile's captures folder. [identity.py L61–79](../identity.py#L61-L79) · [agent.py L142–147](../agent.py#L142-L147) · [desktop.py L40–52](../desktop.py#L40-L52)

`look` accepts the desktop, an image file or one timestamp from a supported video. It captures via Pillow or decodes one frame via FFmpeg, fits it inside 1,280 × 1,280, encodes RGB JPEG at quality 92 and submits it to `qwen3.5:4b`. The general generation log excludes the image field from its input message copy. Camera files remain on disk and output descriptions can still enter the journal. [actions.py L93–109](../actions.py#L93-L109) · [agent.py L325–350](../agent.py#L325-L350)

## Three different audio control surfaces

| Surface | Mechanism | Evidence |
|---|---|---|
| System volume | `wpctl` modifies or reads the default audio sink | New volume and mute text from a separate query. [desktop.py L137–145](../desktop.py#L137-L145) |
| Desktop media | D-Bus enumerates MPRIS names. The controller requires a player choice when more than one exists, sends the action and rereads properties. | Playback status, title and artist returned at observation time. [desktop.py L13–33](../desktop.py#L13-L33) · [desktop.py L117–135](../desktop.py#L117-L135) |
| Provider link or search | `music_open` routes selected YouTube work to Firefox, supported Spotify links to a running Spotify player, and other links or searches to the default browser. | Most branches acknowledge an open or search request. The dedicated [browser playback route](13-browser.md) gathers further evidence. [desktop.py L80–115](../desktop.py#L80-L115) |

## Audit findings

- **Device discovery has a lifetime.** Camera and startup audio inventory belong to the Agent instance. The microphone path separately refreshes PipeWire nodes at listen startup. A device change can affect the two paths differently. [agent.py L142–147](../agent.py#L142-L147) · [voice.py L59–64](../voice.py#L59-L64) · [desktop.py L41–51](../desktop.py#L41-L51)
- **Capture capability is narrower than the reported hardware.** Recording a frame and interpreting it are separate calls. The camera tool accepts a device name only. Driver-reported movement controls have no corresponding parameters in this method. [identity.py L71–76](../identity.py#L71-L76) · [desktop.py L40–52](../desktop.py#L40-L52) · [actions.py L93–109](../actions.py#L93-L109)
- **Visual evidence has limits.** Downsampling and single-frame sampling can miss fine text or activity between frames. The model response is an interpretation. It cannot by itself establish continuous playback or a state transition. [actions.py L97–109](../actions.py#L97-L109)
- **Player state can lag.** The desktop path immediately queries the player after issuing a command. It does not wait for a requested track or status transition. The default sink may differ from the route used by an application. [desktop.py L124–145](../desktop.py#L124-L145)

**Acceptance check · pending.** Ask for the visible app list and launch one named application. Compare the response with the actual window. With two real players open, request a pause for one and verify the other continues. Check that a volume query leaves the sink unchanged.

[Return to the audit index](README.md)
