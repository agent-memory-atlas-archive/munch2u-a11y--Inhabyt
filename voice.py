"""Local speech, with PipeWire handling the desktop's selected input and output."""
import collections
import re
import subprocess
import time
from functools import cache

import numpy as np
import webrtcvad
from agent import setting
from identity import audio_nodes, microphone, profile


@cache
def speaker(path):
    from piper import PiperVoice
    return PiperVoice.load(path)


@cache
def listener():
    from faster_whisper import WhisperModel
    return WhisperModel(setting('WHISPER','base.en'), device='cpu', compute_type='int8',
                        local_files_only=True)


def speak(text, stop):
    voice = speaker(profile['voice'])
    plain = re.sub(r'https?://\S+|[`*_#]', '', text)
    with subprocess.Popen(['pw-play','--rate',str(voice.config.sample_rate),'--channels','1',
                           '--format','s16','-'],stdin=subprocess.PIPE) as player:
        frames = 0
        for chunk in voice.synthesize(plain):
            if stop.is_set():
                player.terminate()
                break
            player.stdin.write(chunk.audio_int16_bytes)
            frames += len(chunk.audio_int16_bytes)//2
        player.stdin.close()
        if player.wait() and not stop.is_set():
            raise RuntimeError('Audio output failed')
        return frames


def transcribe(audio):
    segments, _ = listener().transcribe(audio,language='en',condition_on_previous_text=False)
    return ' '.join(s.text.strip() for s in segments).strip()


def listen(enabled, busy, submit, status, wake=True):
    """Stop recording during a reply. A follow-up can omit the wake word."""
    from faster_whisper.vad import get_speech_timestamps

    status('Loading local speech recognition')
    listener()
    followup = float(setting('FOLLOWUP','3'))
    pause_ms = int(setting('PAUSE_MS','780'))
    until = 0 if wake else time.monotonic() + followup
    vad = webrtcvad.Vad(2)
    inputs,_ = audio_nodes()
    if not inputs:
        raise RuntimeError('No microphone found. I can still chat by text.')
    target = microphone(inputs)
    while enabled.is_set():
        if busy.is_set():
            time.sleep(.1)
            continue
        status('Listening' if until else 'Waiting for '+profile['name'])
        lead = collections.deque(maxlen=12)
        speech = []
        quiet = 0
        args = ['pw-record','--rate','16000','--channels','1','--format','s16','-']
        if target:
            args[1:1] = ['--target',target]
        with subprocess.Popen(args,stdout=subprocess.PIPE) as mic:
            try:
                while enabled.is_set() and not busy.is_set():
                    frame = mic.stdout.read(960)  # 30 ms of 16 kHz PCM
                    if len(frame)!=960:
                        raise RuntimeError('Microphone disconnected')
                    talking = vad.is_speech(frame,16000)
                    if not speech:
                        if until and time.monotonic() >= until:
                            if not wake:
                                status('Ready')
                                return
                            until = 0
                            status('Waiting for '+profile['name'])
                        lead.append((frame,talking))
                        if sum(t for _,t in lead)>=5:
                            speech = [f for f,_ in lead]
                    else:
                        speech.append(frame)
                        quiet = 0 if talking else quiet+1
                        if quiet*30 >= pause_ms:
                            break
            finally:
                mic.terminate()
        if not enabled.is_set() or busy.is_set() or not speech:
            continue
        # WebRTC finds candidate sounds cheaply. Check for a human voice before
        # asking Whisper to turn a bump, fan or keyboard noise into words.
        audio = np.frombuffer(b''.join(speech),np.int16).astype(np.float32)/32768
        if not get_speech_timestamps(audio, threshold=0.6, min_speech_duration_ms=96):
            continue
        status('Transcribing locally' if until else 'Checking for '+profile['name'])
        heard = transcribe(audio)
        if not heard:
            continue
        match = re.match(r'^(?:(?:hey|ok(?:ay)?|hi|hello)[, .!]+)?'+re.escape(profile['name'])+
                         r'(?=$|[\s,.!?])[, .!?]*',heard,re.I)
        if wake and not match and not until:
            continue
        request = heard[match.end():] if match else heard
        if not enabled.is_set() or busy.is_set():
            continue
        if match and not request and wake:
            status('Speaking')
            speak('Yes?', busy)
        elif request:
            submit(request)
            while busy.is_set() and enabled.is_set():
                time.sleep(.1)
            if not wake:
                return
        else:
            continue
        until = time.monotonic()+followup
