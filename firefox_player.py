"""Open YouTube in the user's normal Firefox. Match its window to its PipeWire stream."""
import json
import subprocess
import time

from agent import setting


def search(query):
    from yt_dlp import YoutubeDL
    with YoutubeDL(dict(quiet=True,extract_flat=True,skip_download=True)) as lookup:
        results = lookup.extract_info('ytsearch1:'+query,download=False)['entries']
    if not results:
        raise ValueError('No matching YouTube videos.')
    return dict(title=results[0]['title'],url='https://www.youtube.com/watch?v='+results[0]['id'])


def windows():
    result = subprocess.run(['xdotool','search','--onlyvisible','--class','^firefox(_firefox)?$'],
                            text=True,capture_output=True)
    return set(result.stdout.split())


def title(window):
    text = subprocess.check_output(['xdotool','getwindowname',window],text=True).strip()
    return text.partition(' — Mozilla Firefox')[0]


class FirefoxPlayer:
    def __init__(self, agent):
        self.agent = agent
        self.window = None

    def wait(self, observe, problem):
        deadline = time.monotonic()+float(setting('BROWSER_WAIT_MS','30000'))/1000
        while time.monotonic()<deadline:
            self.agent.check()
            result = observe()
            if result:
                return result
            time.sleep(.2)
        raise RuntimeError(problem)

    def play(self, url, fullscreen=False):
        before = windows()
        if self.window in before and title(self.window)==self.name and self.audible():
            self.control('pause')
        subprocess.Popen(['firefox','--new-window',url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def player():
            for w in windows()-before:
                name = title(w)
                if name.endswith(' - YouTube'):
                    return w,name
        self.window,self.name = self.wait(player,'No new Firefox YouTube player appeared.')
        self.url = url
        self.pid = int(subprocess.check_output(['xdotool','getwindowpid',self.window]))
        return self.control('fullscreen' if fullscreen else 'play')

    def check_window(self):
        if not self.window or self.window not in windows() or title(self.window)!=self.name:
            raise RuntimeError('The Firefox video window changed or closed.')

    def key(self,key):
        self.check_window()
        subprocess.run(['xdotool','key','--window',self.window,key],check=True)

    def audible(self):
        self.check_window()
        for node in json.loads(subprocess.check_output(['pw-dump'])):
            info = node.get('info',{})
            props = info.get('props',{})
            if (info.get('state')=='running' and props.get('media.class')=='Stream/Output/Audio'
                    and props.get('application.process.id')==self.pid and props.get('media.name')==self.name):
                return True
        return False

    def control(self,action):
        playing = self.audible()
        if action in ('play','fullscreen'):
            if not playing:
                self.key('k')
            self.wait(self.audible,'Firefox opened the video but its audio did not start.')
            if action=='fullscreen' and not self.is_fullscreen():
                self.key('f')
                self.wait(self.is_fullscreen,'Firefox did not enter fullscreen.')
        elif action=='pause' and playing:
            self.key('k')
            self.wait(lambda: not self.audible(),'Firefox audio is still running.')
        elif action=='exit_fullscreen' and self.is_fullscreen():
            self.key('Escape')
            self.wait(lambda: not self.is_fullscreen(),'Firefox is still fullscreen.')
        elif action not in ('status','pause','exit_fullscreen'):
            raise ValueError('Use play, pause, status, fullscreen or exit_fullscreen.')
        playing = self.audible()
        return dict(browser='Firefox',title=self.name,url=self.url,playing=playing,
                    verified=playing,fullscreen=self.is_fullscreen())

    def is_fullscreen(self):
        return '_NET_WM_STATE_FULLSCREEN' in subprocess.check_output(
            ['xprop','-id',self.window,'_NET_WM_STATE'],text=True)
