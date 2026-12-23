# 02 · Conversation UI, listening and speech

## One answer path

The terminal accepts a question, interactive text, an audio file or continuous listening. The GTK window runs a worker with its own Agent and polls the journal for other turns. Both use `respond`, which calls `ask`, displays the text and optionally submits it to Piper. An exception anywhere in that sequence is logged as `interrupted`. A visible reply and a later audio error can coexist. [app.py L13–54](../app.py#L13-L54) · [app.py L229–254](../app.py#L229-L254) · [app.py L334–352](../app.py#L334-L352)

The window's queue serializes requests. `enqueue` returns while busy. The listening thread posts work to GTK and waits for acknowledgement so that listening sees the busy transition. Pressing Stop clears the microphone, turns off wake mode and sets a cooperative cancellation event. Once startup succeeds, wake mode starts automatically when the inventory contains an input. [app.py L255–298](../app.py#L255-L298) · [app.py L301–327](../app.py#L301-L327) · [agent.py L177–179](../agent.py#L177-L179)

## What becomes a spoken request

| Stage | Actual decision | Source |
|---|---|---|
| Capture | Use selected or default PipeWire input, 16 kHz, signed 16-bit mono. Skip recording while busy. A short read reports a disconnect. | [voice.py L50–80](../voice.py#L50-L80) |
| Speech start | Evaluate 30 ms frames with WebRTC mode 2. Five voiced frames among up to twelve start a candidate and retain the lead-in. | [voice.py L59–60](../voice.py#L59-L60) · [voice.py L69–92](../voice.py#L69-L92) |
| Speech end | Count consecutive quiet frames. The default 780 ms requires 26 frames. Stop capture before the second voice check. | [voice.py L56–57](../voice.py#L56-L57) · [voice.py L93–104](../voice.py#L93-L104) |
| Second check | Require a detected speech span at threshold 0.6 with 96 ms minimum. Whisper runs locally on CPU in int8, in English, without conditioning on the previous transcription. | [voice.py L20–24](../voice.py#L20-L24) · [voice.py L45–47](../voice.py#L45-L47) · [voice.py L101–109](../voice.py#L101-L109) |
| Addressing | At the start of a transcript accept the configured name alone or after Hey, OK, Okay, Hi or Hello. A name-only utterance gets “Yes?”. A follow-up can omit the name. | [voice.py L110–128](../voice.py#L110-L128) |
| Playback | Strip links and several Markdown characters. Stream Piper samples to `pw-play` and count submitted frames. Check for cancellation between chunks and inspect player exit status. | [voice.py L27–42](../voice.py#L27-L42) · [app.py L15–23](../app.py#L15-L23) |

The default follow-up interval is three seconds after the request is handled or the wake acknowledgement finishes. Expiry is checked **before speech starts**. A candidate already in progress may finish after that deadline. Push-to-talk uses a timed initial listen and returns after a submitted request. [voice.py L50–59](../voice.py#L50-L59) · [voice.py L81–90](../voice.py#L81-L90) · [voice.py L117–128](../voice.py#L117-L128)

## Audit findings

- **Speech detection and addressing are separate.** Speech-like background audio can reach transcription before the name check. A nearby speaker can satisfy the same name or follow-up conditions. There is no speaker identity check along this route. Investigate unexpected actions at the transcript and submission boundaries. [voice.py L101–128](../voice.py#L101-L128) · [app.py L273–285](../app.py#L273-L285)
- **Continuous sound can delay processing.** Once speech starts, frames accumulate in memory until sufficient silence, cancellation or a busy transition. A continuously positive detector can increase latency and memory. The follow-up duration does not bound an active recording. [voice.py L75–104](../voice.py#L75-L104)
- **Visible scrollback differs from recall.** The GUI queries `conversation` and suppresses its own last displayed turn. The model-facing `memory` view can null a retracted answer. Seeing an old answer in the window alone does not show that the agent received it again. [app.py L238–247](../app.py#L238-L247) · [agent.py L112–128](../agent.py#L112-L128)
- **Stop has limited reach.** Clearing events requests cancellation. It cannot undo a completed desktop action. The short wake acknowledgement passes `busy` to the speaker, while normal answers use `agent.stop`. Audio frame counts show writes to a player, not audible output at the selected speakers. [app.py L17–20](../app.py#L17-L20) · [app.py L293–298](../app.py#L293-L298) · [voice.py L27–42](../voice.py#L27-L42) · [voice.py L117–123](../voice.py#L117-L123)

**Acceptance check · pending.** With the actual microphone, say the configured name, wait for the acknowledgement, ask a question and listen for the answer. Speak without the name after the follow-up interval, then explicitly wake the agent again. Check the transcript, speaker output and successful recovery after Stop separately.

[Return to the audit index](README.md)
