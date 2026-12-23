# 13 · Browser routing and playback verification

## Selecting the browser

`Browser.begin` resets the request-level flags and reads the YouTube preference from `notes/youtube-browser.md`. Recognized browser wording can override that choice. The preference file changes only when the sentence also mentions YouTube and contains persistent-default wording. Replay looks for the latest successful verified playback result under a defined set of tool names. [browser.py L19–44](../browser.py#L19-L44)

`focus` considers explicit YouTube wording, the selected music-source skill or a verified YouTube replay, and excludes Spotify and Netflix wording. It can prioritize the music suite. The task prompt carries the Firefox instruction into delegation. Launching Firefox through Gio also sets flags. [browser.py L46–55](../browser.py#L46-L55) · [agent.py L276–282](../agent.py#L276-L282) · [agent.py L617–623](../agent.py#L617-L623) · [desktop.py L64–73](../desktop.py#L64-L73)

| Requested operation | Chromium | Firefox path |
|---|---|---|
| Open a URL | Persistent visible Playwright context under the profile, foreground working tab and accessibility snapshot. | Open a new tab, or route a stable YouTube link through playback. Arbitrary page inspection is unavailable. [browser.py L57–94](../browser.py#L57-L94) |
| Search | Google through `browse`, or the first visible YouTube watch result in `play_music`. | YouTube lookup uses yt-dlp's first flat result. Other URLs can open without a readable snapshot. [browser.py L96–101](../browser.py#L96-L101) · [browser.py L121–136](../browser.py#L121-L136) · [firefox_player.py L9–15](../firefox_player.py#L9-L15) |
| Act on a web page | Exact accessible role and name. Nonempty text fills a field, with a textbox/searchbox fallback. Otherwise click and reread the working tab. | `interact` rejects this route. [browser.py L103–119](../browser.py#L103-L119) |
| Direct video | Navigate by HTTPS, recognize login path prefixes and inspect a visible video element. | Selected YouTube links use a dedicated Firefox window. Other direct video links take the Chromium branch. [browser.py L138–155](../browser.py#L138-L155) |

## What “verified” establishes

**Chromium.** The player waits for visible video, handles an offered skip button, checks for player errors and waits for readiness. It attempts to unmute and play, then requires over two seconds of playback advance with a connected, visible, unpaused, unmuted, non-ad video. Optional fullscreen checks both window and player state. Final checks inspect errors, content ID and normalized URL where available. [browser.py L157–222](../browser.py#L157-L222) · [browser.py L224–233](../browser.py#L224-L233)

**Firefox.** Before opening a new window, the controller can pause its previous matching player. It identifies a new X11 window ending in the YouTube title suffix, gets its PID and looks for a running PipeWire output stream matching both PID and media title. Playback keys target the checked window. Fullscreen is derived from X11 window properties. The configured wait defaults to 30 seconds. [firefox_player.py L18–57](../firefox_player.py#L18-L57) · [firefox_player.py L59–100](../firefox_player.py#L59-L100)

A learner can store a normalized YouTube watch ID or numeric Netflix watch path after a verified result. Normalization drops tracking parameters. A saved shortcut calls the current playback implementation when used again. [browser.py L253–269](../browser.py#L253-L269) · [skills.py L288–314](../skills.py#L288-L314) · [skills.py L179–192](../skills.py#L179-L192)

## Audit findings

- **Different evidence under one flag.** Firefox returns the requested URL alongside matched window and audio state. It has no equivalent check of current DOM video ID, ad state or time advance. A running stream can satisfy the test during different content. A silent video or title change can give a negative result. [firefox_player.py L44–75](../firefox_player.py#L44-L75) · [firefox_player.py L94–100](../firefox_player.py#L94-L100) · [browser.py L199–222](../browser.py#L199-L222)
- **Verification is a point observation.** Neither path monitors for later stalls after returning. A later Chromium status error causes dispatch to stop with the player message. A successful start and a subsequent refresh error are compatible outcomes. [browser.py L235–250](../browser.py#L235-L250) · [agent.py L444–448](../agent.py#L444-L448)
- **Request flags and player state differ.** `begin` resets `firefox_task` but retains `firefox_tab`. A later status request can still target the last player. A regular Chromium navigation resets the tab flag. Check both the chosen tool and the current player when investigating switches. [browser.py L11–30](../browser.py#L11-L30) · [browser.py L78–94](../browser.py#L78-L94) · [browser.py L235–240](../browser.py#L235-L240)
- **Replay has a narrower history than the skill catalog.** The SQL filter names `play_video`, `play_music` and `media`. A bound `run_*` shortcut executes steps directly and can leave only its aggregate result. The latest playback and the latest replay candidate can therefore differ. [browser.py L35–44](../browser.py#L35-L44) · [skills.py L179–197](../skills.py#L179-L197)

**Acceptance check · pending.** Establish a YouTube browser preference in ordinary chat, play a named video, ask for status later and replay through a learned shortcut. Compare the visible browser, actual title, audible output, fullscreen and selected receipt. Repeat with a one-time browser override and inspect the next ordinary request.

[Return to the audit index](README.md)
