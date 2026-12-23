# ![Inhabyt](docs/inhabyt.webp)

**Inhabyt is a local voice and text agent for the Linux desktop.** You can talk it through a task, correct a step, then ask for the same result in different words after a restart.

[Get started](docs/guide.md#get-started) · [Walkthrough](#how-an-agent-learns-a-routine) · [Results](#conversation-recall-results) · [Docs](docs/README.md)

A correction like “use Firefox for YouTube from now on” needs to reach the worker that opens the browser, even if your next request is just “put on some music.” The same instruction would waste space in the prompt for proofreading a draft.

Inhabyt keeps a local journal and a library of editable skills. Each task draws on the parts of that history it needs. That let us teach new routines to an agent running a 9B model on a 12 GB graphics card without adding every lesson to its system prompt.

## Run it locally

After [installing the prerequisites](docs/guide.md#get-started) and starting Ollama, clone the repository and launch the setup wizard.

```sh
git clone https://github.com/munch2u-a11y/Inhabyt.git
cd Inhabyt
./inhabyt
```

The wizard downloads the models and asks you to choose a name, voice and microphone. Your agent then checks which applications and devices are available and builds a guide to your machine. You can type or speak to it by name.

Speech and model inference run locally. The agent works with your desktop permissions, including the ability to edit files, run commands and send email through a connected account. [Profile storage](docs/guide.md#profiles-and-maintenance) · [Network access](docs/14-services.md) · [Model options](docs/guide.md#models-and-configuration)

## Working within 10,240 tokens

Our test machine ran Qwen3.5 9B on a GeForce RTX 3060. The 10,240-token window had to hold the conversation, tool descriptions, search results and the answer. Inhabyt trades extra model calls for a smaller prompt at each step.

### What the agent needs for one task

The model talking to you sees a short description of a matching [skill](docs/07-skills.md). When it delegates the task, a worker loads the procedure and its tools in a separate context. The same model can play both roles. A browser worker can inspect several pages, for example, and return the answer without copying every page into the conversation.

A [document reader](docs/09-reader.md) divides a large file near headings and paragraph breaks, builds an overview from source passages and indexes the original text. Ask about a sentence in chapter six and the reader can go back to those lines even if the sentence never made it into the overview. Oversized browser results and pasted text go through the same reader.

### How recall works across conversations

If you accept a suggestion by saying “Let’s use that one,” the name you’ll need later may appear only in the agent’s reply. Inhabyt keeps both sides of the exchange. Within a session, a match on either side can bring back the whole pair.

For older requests and notes, Inhabyt searches the full question and each significant word separately with BM25. A distinctive name can surface even when the rest of the question matches dozens of conversations. TF-IDF reranks the matches, giving more weight to terms that are rare in your history. A parallel search by meaning can find passages that use different words. The two rankings feed a single set of excerpts.

A small decision model, D1 Omni 600M, can check whether those excerpts cover the question. If a detail is missing, a memory worker can follow a clue into another session, search either speaker’s words or consult a saved document. It groups related passages by topic and puts each group in source order so the model can distinguish an initial suggestion from a later correction.

### Conversation recall results

Inhabyt answered **70 of 100 questions** correctly across seven LoCoMo conversations held out of development. Each question drew on nine sessions of history. The combined results below include the 50 development questions.

| Across both sets | Fully correct |
|---|---:|
| Direct factual recall | 35/39 (89.7%) |
| Multi-hop reasoning | 26/39 (66.7%) |
| All categories | 108/150 (72%) |

[Full results and scoring](docs/memory-results.md) · [Retrieval and ranking](docs/05-memory.md) · [Context allocation](docs/04-context.md)

## How an agent learns a routine

We started with a fresh Inhabyt profile named June and asked for background music while reading. June asked what to play, where to find it and how to handle the volume. We chose a YouTube fireplace video with quiet piano and asked June to leave the volume alone. June saved those instructions as an editable **skill** called Ambient Player.

We then asked June to use Firefox and go fullscreen. June saved the browser preference but missed fullscreen on the first try. We pointed that out in chat and June corrected the skill.

Once we liked the video June found, we asked to keep that exact one. June saved a **super-tool**, a shortcut that opens the same video in Firefox, switches to fullscreen and checks that it’s playing. After restarting June, we tried both the shortcut and a more casual request.

> Can you put the fire back on while I read?

The screenshot shows that casual request. In the activity feed, June loads Ambient Player and uses `play_video` with the saved link. The same fireplace is playing behind the chat window, without another YouTube search.

[![June’s chat and activity feed over the fireplace video playing in Firefox.](docs/screenshots/fireplace.png)](docs/fireplace.md)

[See the full conversation in seven screenshots](docs/fireplace.md) · [See June run the saved super-tool](docs/fireplace.md#4-ask-differently-after-a-restart)

[Apache License 2.0](LICENSE)
