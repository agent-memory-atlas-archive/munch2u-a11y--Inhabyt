[Inhabyt](../README.md) · [Getting started](guide.md#get-started) · [How skills work](07-skills.md)

# How June learned the fireplace routine

We started with a fresh history and June’s usual **Curious** profile. These are screenshots from the desktop app running Qwen3.5 9B. The browser preference, skill and shortcut all came from this conversation.

## 1. Decide what to play

June asked about the source, volume, music and when to start. We chose a fireplace with quiet piano on YouTube and asked June to save the method without starting playback.

![June asks how the ambient player should work, then saves the Ambient Player skill.](screenshots/fireplace-lesson.png)

## 2. Change the default

We asked June to use Firefox for YouTube and play the fireplace fullscreen. June saved the browser preference and said the skill was updated. When we checked the saved skill, fullscreen was missing. We pointed that out and June rewrote it. The activity feed shows `Using save_skill` on the correction.

![June replaces the Ambient Player skill with the Firefox and fullscreen instructions.](screenshots/fireplace-change.png)

## 3. Try it and keep the one you like

“Let’s try it. Put on the fireplace ambiance for me.” June used `play_music` to find [Cozy Fireplace with Relaxing Piano Music Ambience](https://www.youtube.com/watch?v=wXk6wQB2JMQ) and started it fullscreen in Firefox.

![The first request loads Ambient Player and runs play_music.](screenshots/fireplace-play.png)

“That’s the one” gave June a specific video to keep. June checked the active player and saved the video URL and fullscreen setting as a super-tool. Look for **Learned super-tool cozy-fireplace-ambiance**.

![June checks the playing video and learns the shortcut.](screenshots/fireplace-learned.png)

## 4. Ask differently after a restart

We closed the video and restarted June. The first request below loaded the saved skill in about one second. The worker passed the same URL directly to `play_video` without searching YouTube again.

![After restart, a reworded request brings back the same video in Firefox.](screenshots/fireplace-return.png)

When we explicitly asked for the saved shortcut, the worker called `run_cozy_fireplace_ambiance`. That one playback call opened the saved video, entered fullscreen and checked playback. The activity feed also shows the memory lookups and delegation that preceded it.

![June calls run_cozy_fireplace_ambiance after a request for the saved shortcut.](screenshots/fireplace-shortcut.png)

## 5. Leave out the name entirely

> Can you put the fire back on while I read?

June had the recent conversation for context. It selected Ambient Player in about two seconds and confirmed playback after nine seconds. This turn used `play_video` again. We closed the previous player before each request.

![June’s chat window over the playing fireplace video, with the short request and tool activity visible.](screenshots/fireplace.png)

We checked the returned video ID against the saved shortcut, the Firefox fullscreen flag and the matching active PipeWire audio stream. The speaker volume stayed at 78%. Timings are from this run and will vary with hardware and network conditions.
