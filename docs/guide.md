# Using Inhabyt

[Inhabyt](../README.md) · [Get started](#get-started) · [Teach a routine](#teach-a-routine) · [Connect Gmail](#connect-gmail) · [Documentation](README.md)

## Get started

**Start with a Linux desktop.** You’ll need GTK 3, PipeWire, WirePlumber and system Python 3.11 or newer. A GPU is optional. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [Ollama](https://ollama.com/download/linux) first. Have Ollama running locally. Setup downloads several gigabytes of models and software and reuses compatible local files.

<details>
<summary>Ubuntu 24.04 desktop packages</summary>

```sh
sudo apt install python3-gi gir1.2-gtk-3.0 pipewire-bin wireplumber ffmpeg poppler-utils xdg-user-dirs xdotool x11-utils
```

Run `ollama list` to check the local service. A successful empty list is fine. The wizard pulls missing models. Firefox playback verification needs X11.

</details>

1. **Open the setup wizard.** Clone this repository into a folder you plan to keep. Open a terminal in that folder and run `./inhabyt`.
2. **Click Install Inhabyt.** The wizard checks the computer, prepares the browser and voice, installs the models and adds application shortcuts. Leave the desktop option checked if you want icons there too.
3. **Click Open Inhabyt.** Give your Agent a name, choose its starting personality, voice and microphone, then click **Hatch**.
4. **Wait for Ready or the wake prompt.** Your Agent discovers installed apps, default programs and available devices. It builds a local guide and a few starter shortcuts to suit the machine. Click **Try a sound check** or type “What apps can I use to write a document?”

From then on, open **Inhabyt** from Applications. **Inhabyt Setup** reopens the wizard. If you named your Agent Willow, say “Hey Willow,” “OK Willow” or simply “Willow.” You can follow up without the name for a few seconds.

> **Your desktop, your permissions.** With a microphone available, wake listening starts automatically. Anyone nearby can speak a request. The wake button pauses listening. An Agent can run commands, change files and send connected mail without a separate approval prompt. Start with a task you can easily check.

## Everyday controls

Open **Inhabyt** from Applications. Type a request, click **Talk** for one utterance or speak the Agent’s name while wake listening is on. **Speak** controls whether typed replies are read aloud. Voice requests receive spoken replies. **Stop** turns off wake listening and requests cancellation. Completed actions remain in effect.

Open **Profile** to change the Agent’s name, your preferred name, starting personality, voice or microphone. The name doubles as the wake word. The default follow-up period is three seconds. The default silence threshold for ending an utterance is 780 ms. The Agent can still mistake background speech for a request.

| From the installation folder | Action |
|---|---|
| `./inhabyt` | Start the desktop app or open the installer on first use |
| `./inhabyt --setup` | Open the graphical setup and help window |
| `./setup` | Install or refresh from a terminal |
| `./inhabyt --chat` | Continue the conversation by text in a terminal |
| `./inhabyt --listen` | Start continuous voice interaction |
| `./inhabyt "What is my speaker volume?"` | Submit a single request |
| `./inhabyt --maintain` | Review the active profile now |

To add a Piper voice, run `.venv/bin/python -m piper.download_voices --download-dir data/voices en_GB-alba-medium`, then reopen **Profile**.

## Teach a routine

Start with something you already do. When we asked June to set up background music for reading, it asked what to play and where to find it. We chose a fireplace with quiet piano on YouTube. We then asked for Firefox and fullscreen playback, and asked June to keep the exact video we liked.

| What we wanted to keep | What June saved |
|---|---|
| Use Firefox for YouTube | A **preference** that applies to other YouTube requests too |
| Play a fireplace with quiet piano in fullscreen and leave the volume alone | An editable **skill** for reading time |
| Open that particular video again | A **super-tool** that can open the saved link, enter fullscreen and check playback in one call |

[Follow the conversation in seven screenshots](fireplace.md) to see the missed step, the correction and the replay after a restart.

### Check what your agent saved

Open `data/skills/<name>/SKILL.md` in the default profile to inspect a skill’s directions, tool list and shortcut steps. To change the method, tell your agent which step to replace and try the routine again. Compare the activity feed with what actually happened in the browser, file or mailbox.

Your agent can also write Python plugins. A plugin runs with your desktop permissions. Review the source and try it on a task you can check. [Skills and super-tools](07-skills.md) · [Plugin execution](11-execution.md)

<details>
<summary>Another recorded example · Checking whether a shortcut ran again</summary>

A new Agent has general tools for files, browsers, media and more. It needs your instructions to learn which tools to combine, what matters and what to leave alone. Here’s a routine we taught a fresh Agent through chat.

**Teach the method**

> Teach yourself a skill called desk check. When I ask for a desk check, check my speaker volume and then list the files in your work folder. Report both briefly. Only save the skill now.

**Try it**

> Can I get a desk check please?

Willow saved the skill, called `speaker_volume` and `list_files` separately, and reported 78% volume and an empty folder. It then saved **`run_desk_check`**, a super-tool that runs those two checks together.

**Give it something new to find.** We added `agenda.txt` to the Agent’s work folder and restarted. “Please do another desk check” got the old answer without a new check. We asked again.

> Run my desk check now. Check both live, please.

This time the task worker called **one super-tool**. Its result contained both the current volume and `agenda.txt`. The shortcut saved the worker from choosing and calling each tool separately. Look for **Using run_desk_check** in the activity feed when freshness matters.

</details>

## Make it yours

| Try saying | What you’re teaching |
|---|---|
| “Use Firefox for YouTube from now on. Find a fireplace with quiet music and play it fullscreen.” | A browser preference and a repeatable media request. Verified playback can become a saved video shortcut. |
| “When I ask for a draft review, flag unsupported claims, quote each passage and leave my wording alone.” | A reading method. A different writer might want a conversational rewrite for a blog. |
| “For my morning inbox check, use Gmail. Summarize unread messages from today, put deadlines first and leave everything unread. Just report back.” | Which account, messages and details make up *your* inbox check. [Connect Gmail first](#connect-gmail). |

The Agent can ask for missing details, save a method and adapt when you correct it. It can also write a Python plugin for a missing capability. Try the plugin on a real task before relying on it. Installation alone tells you little about the result.

## Connect Gmail

1. Follow the [Google desktop OAuth setup](https://developers.google.com/workspace/gmail/api/quickstart/python) to enable the Gmail API and create a desktop client. You only need the Google project and credentials steps.
2. Save the downloaded client JSON as `data/google_credentials.json` in your installation, or in your custom profile directory.
3. Run `./inhabyt --connect-gmail` and complete sign-in in the browser. The connection requests read and send access and stores the account token in the profile.
4. Start with “How many unread messages are in my Gmail inbox?” Compare the answer with Gmail. Then teach the Agent your own inbox routine, including what to ignore, what to highlight and whether you want a report or a draft.

Gmail tools can count, search, read and send. Sending can happen immediately. Specify the intended action clearly. Other mail providers need their own integration. [Connected services audit](14-services.md)

## Browser and playback

General page inspection and form interaction use a dedicated Chromium profile. Sign in on the site itself. For YouTube, try “Use Firefox for YouTube from now on.” Firefox playback uses the desktop browser and requires X11, xdotool, xprop and PipeWire for verification. Keep the Agent open if you want it to control the player. [Browser audit](13-browser.md)

## Long documents

Ask for an overview of a file, then ask for the lines supporting a specific claim. An indexed document can be queried by title or filename after a restart. If someone changed the file, ask for a fresh read. Scanned PDFs may require a separate extraction step.

Try “Write a five-section guide for new volunteers, about 2,400 words. Save it as Volunteers.docx.” Your Agent can plan, draft, review and reread Markdown, plain text and Word documents. Ask for a change by section number. A word count is a target. Proofreading an existing document produces a separate text or Markdown copy. [Reader](09-reader.md) · [Writer](10-writer.md)

## Profiles and maintenance

The default profile is `data/` beside the launcher. It holds your history, browser state, credentials, learned skills and work files. Share only the Git repository. A copy of the installation directory would include this private data. Keep passwords out of chat. Back it up separately with Inhabyt closed. Journal entries can include messages, file contents, email, tool arguments and results. Do not upload this directory or run `git clean -x` on your installation.

To start a separate Agent, use the same alternate directory every time you open it.

```sh
INHABYT_DATA="$HOME/.local/share/inhabyt/second" ./inhabyt
```

Models and installed voices can be shared. Each profile has its own journal, credentials, learned skills and Chromium state. Your usual Firefox session is external to these profiles.

On a desktop with a systemd user session, setup enables `inhabyt-maintenance.timer` for 3 a.m. local time. The service runs independently of the window. It uses the default profile unless the service environment specifies another. Check `journalctl --user -u inhabyt-maintenance.service` for reports. [Maintenance audit](08-maintenance.md)

## Models and configuration

The default Agent uses Qwen3.5 9B for conversation and delegated tasks, Qwen3.5 4B for vision and plugin writing, Qwen3 Embedding 0.6B for retrieval, and D1 Omni 600M for local decisions. Ollama must be available on localhost port 11434. Ollama manages CPU and GPU use for its models. The separate PyTorch checker uses CUDA when available and falls back to CPU on machines without CUDA. Speech recognition uses local English Whisper on CPU. Piper speaks the replies.

| Environment variable | Use |
|---|---|
| `INHABYT_MODEL`, `INHABYT_WORKER` | Choose the speaker and optional worker. Set these during setup and launch. |
| `INHABYT_EVIDENCE_MODEL` | Select a supported checker or an Ollama model tag. An empty setting disables automatic evidence checks. Using another checker also changes tone and task routing. |
| `INHABYT_CONTEXT`, `INHABYT_PAGE`, `INHABYT_REPLY_RESERVE` | [Context and paging](04-context.md) |
| `INHABYT_SESSION_TOKENS`, `INHABYT_SESSION_RECALL` | [Additional same-session recall](05-memory.md) |
| `INHABYT_MIC`, `INHABYT_VOICE`, `INHABYT_WHISPER` | Select the input, default Piper voice path and transcription model. |
| `INHABYT_FOLLOWUP`, `INHABYT_PAUSE_MS` | Follow-up seconds and end-of-speech silence in milliseconds. |
| `INHABYT_AI_URL`, `INHABYT_AI_MODEL`, `INHABYT_AI_KEY` | Optional external service. Set the full chat completions endpoint, model and any required key. Questions sent to that service leave your computer. |

Earlier `CLOSEDAI_*` and `JUNE_*` settings remain compatible. Use `INHABYT_*` for new installations. Reopen setup from the destination after moving a checkout so the installed shortcuts point to the right place.
