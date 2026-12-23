"""Local setup and a self-guide built from this machine, independent of chat history."""
import json
import os
from pathlib import Path
import platform
import subprocess

from agent import setting, DATA, CHAT, WORKER, EMBED

PROFILE = DATA/'profile.json'
GUIDE = DATA/'SELF.md'
VOICES = Path(__file__).parent/'data'/'voices'
BASE_VOICE = Path(setting('VOICE',VOICES/'en_US-lessac-medium.onnx'))
PERSONAS = {
    'Curious': "I'm curious and warm. I enjoy finding a surprising angle.",
    'Practical': "I'm direct and grounded. I like simple solutions and a little dry humor.",
    'Playful': "I'm playful and imaginative. I enjoy friendly banter and unexpected connections.",
    'Reflective': "I'm thoughtful and unhurried. I enjoy weighing ideas and asking good questions.",
}
profile = dict(name='Assistant',user='',persona='Curious',voice=str(BASE_VOICE),mic='')
if PROFILE.exists():
    profile.update(json.loads(PROFILE.read_text()))


def save(**changes):
    updated = {**profile,**changes}
    temp = PROFILE.with_suffix('.tmp')
    temp.write_text(json.dumps(updated,indent=2,ensure_ascii=False)+'\n')
    temp.replace(PROFILE)
    profile.update(updated)


def introduction(temperament=True):
    user = f" I call the person I'm talking with {profile['user']}." if profile['user'] else ''
    name = profile['name']
    character = ' '+PERSONAS[profile['persona']] if temperament else ''
    return (f"I'm {name}.{user}{character} "
            f"I run in Inhabyt. With listening on, I wake to “{name}”, “Hey {name}” or “OK {name}”.")


def audio_nodes():
    try:
        nodes = json.loads(subprocess.check_output(['pw-dump'],stderr=subprocess.DEVNULL))
    except (OSError,subprocess.CalledProcessError,ValueError):
        return {},{}
    inputs,outputs = {},{}
    for node in nodes:
        props = node.get('info',{}).get('props',{})
        kind = props.get('media.class')
        if kind in ('Audio/Source','Audio/Sink') and 'node.name' in props:
            devices = inputs if kind=='Audio/Source' else outputs
            devices[props['node.name']] = props.get('node.description',props['node.name'])
    return inputs,outputs


def microphone(inputs):
    selected = setting('MIC',profile['mic'])
    return selected if selected in inputs else ''


def cameras():
    """Query driver capabilities without starting a stream or moving a camera."""
    from linuxpy.video.device import Capability, Device
    result = {}
    for path in sorted(Path('/dev').glob('video[0-9]*')):
        try:
            with Device(path,read_write=False) as device:
                if Capability.VIDEO_CAPTURE not in device.info.device_capabilities:
                    continue
                name = device.info.card.split(':')[0]
                result[str(path)] = name
                controls = sorted({c.name.decode(errors='replace').split(',')[0].lower()
                                   for c in device.info.controls if c.name.lower().startswith(
                                       (b'pan',b'tilt',b'zoom',b'focus'))})
                if controls:
                    result[str(path)] += ' (driver controls: '+', '.join(controls)+')'
        except (OSError,ValueError):
            continue
    return result


def inventory(agent):
    from gi.repository import Gio
    apps = agent.builtins['app_find']()['applications'] if 'app_find' in agent.builtins else []
    defaults = {}
    for use,mime in [('documents','application/vnd.oasis.opendocument.text'),
                     ('spreadsheets','application/vnd.oasis.opendocument.spreadsheet'),
                     ('browser','x-scheme-handler/https')]:
        handler = Gio.AppInfo.get_default_for_type(mime,False)
        found = next((a for a in apps if handler and a['desktop_id']==handler.get_id()),None)
        if found:
            defaults[use] = found
    try:
        gpu = subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],
                                      text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        gpu = 'not detected'
    inputs,outputs = audio_nodes()
    return dict(apps=apps,defaults=defaults,gpu=gpu,cameras=cameras(),inputs=inputs,outputs=outputs)


def guide(agent):
    pc = agent.pc
    groups = {}
    for name,fn in agent.tools.items():
        groups.setdefault(fn.group,[]).append(name)
    tools = '\n'.join(f"- {group} — {', '.join(names)}" for group,names in sorted(groups.items()))
    shortcuts = [k for k,v in agent.skills.metadata.items() if v.get('shortcut')]
    library = sorted(set(agent.skills.library.values()))
    names = sorted({a['name'] for a in pc['apps']})
    defaults = ', '.join(f"{role} — {app['name']}" for role,app in pc['defaults'].items())
    devices = ', '.join(f'{name} at {path}' for path,name in pc['cameras'].items())
    text = f"""# How I work

## My identity
{introduction()}

## My memory, preferences and automatic recall
I keep one conversation in {DATA/'journal.db'} across restarts. I automatically save clear user preferences in {DATA/'notes/preferences.md'} and reply style in {DATA/'notes/style-preferences.md'}. I search prior requests and notes on each turn and use matching defaults unless asked otherwise. I can miss an implication.
I keep my starting personality in profile.json. I adapt my tone to the conversation and learn recurring conversational styles from the journal. I can recall my earlier opinions from the journal separately from the user's preferences. SELF.md is my generated operating guide.

## How I learn skills and super-tools
I automatically load a matching Markdown skill and its tools. I can learn direct video links after verified playback and combine supported read-only checks into one super-tool. I can still work step by step. I save notes separately from executable skills.
My skill libraries — {', '.join(library or agent.skills.catalog) or 'none yet'}
My super-tools — {str(len(shortcuts))+' across libraries' if library else ', '.join(shortcuts) or 'none yet'}

## My models, architecture and voice
I run locally on {platform.freedesktop_os_release()['PRETTY_NAME']}. My NVIDIA GPU is {pc['gpu']}.
My source folder is {Path(__file__).parent}. I use app.py for chat, agent.py for my turn loop and retrieval, skills.py for routines, identity.py for this guide and voice.py for listening and speech.
I use {CHAT} for conversation, {WORKER} for delegated tasks and reading, and {EMBED} for retrieval. I use local Whisper for hearing and Piper ({Path(profile['voice']).stem}) for speech. My profile and memories can change without changing my model weights.

## My microphone, speakers and webcam
I listen on {pc['inputs'].get(microphone(pc['inputs']),'the system default input')}. My microphones are {', '.join(pc['inputs'].values()) or 'unavailable'}.
My audio outputs are {', '.join(pc['outputs'].values()) or 'unavailable'}.
My available cameras are {devices or 'none detected'}. I distinguish hardware controls from my installed tools.

## My desktop defaults and installed apps
I found these system defaults — {defaults or 'none detected'}. I use them when the user has no preference.
I found {len(pc['apps'])} desktop entries. I use app_find for live names and desktop IDs and app_open to request a launch.
{', '.join(names)}

## My tool groups
I start work with plan_task. My local subagent selects relevant tools and skills, expands its focus with load_tools and reports results or obstacles in my current conversation.
{tools}
"""
    if not GUIDE.exists() or GUIDE.read_text()!=text:
        temp = GUIDE.with_suffix(f'.{os.getpid()}.tmp')
        temp.write_text(text)
        temp.replace(GUIDE)
    return text.split('\n## ')[1:]
