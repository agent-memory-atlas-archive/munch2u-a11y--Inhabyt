"""Local app discovery, camera, PipeWire volume and MPRIS media controls."""
import re
import subprocess
import uuid
from urllib.parse import quote, urlencode

from gi.repository import Gio, GLib

from agent import DATA, tool
from downloads import https, public_download


def session_call(bus, name, path, interface, method, args=None):
    return bus.call_sync(name, path, interface, method, args, None,
                         Gio.DBusCallFlags.NONE, -1, None).unpack()


PLAYER_PATH = '/org/mpris/MediaPlayer2'
PLAYER_API = 'org.mpris.MediaPlayer2.Player'


def players(bus):
    names, = session_call(bus, 'org.freedesktop.DBus', '/org/freedesktop/DBus',
                          'org.freedesktop.DBus', 'ListNames')
    return sorted(name for name in names if name.startswith('org.mpris.MediaPlayer2.'))


def now_playing(bus, name):
    properties, = session_call(bus, name, PLAYER_PATH, 'org.freedesktop.DBus.Properties',
                               'GetAll', GLib.Variant('(s)', (PLAYER_API,)))
    meta = properties.get('Metadata', {})
    return {'player': name, 'status': properties.get('PlaybackStatus'),
            'title': meta.get('xesam:title'), 'artist': meta.get('xesam:artist')}


class Desktop:
    def __init__(self, agent):
        self.agent = agent

    @tool('embodiment')
    def camera_capture(self, device:str=''):
        """I take one photo from an available webcam and return its local path for look."""
        cameras = self.agent.pc['cameras']
        device = device or next(iter(cameras))
        if device not in cameras:
            raise ValueError(f'Available cameras: {cameras}')
        folder = DATA/'captures'
        folder.mkdir(exist_ok=True)
        path = folder/(uuid.uuid4().hex+'.jpg')
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-f','v4l2','-i',device,
                        '-frames:v','1','-c:v','mjpeg','-update','1','-n',str(path)],check=True)
        return dict(path=path,bytes=path.stat().st_size)

    @tool('apps')
    def app_find(self, query:str=''):
        """I find installed applications and desktop IDs by name or list all visible apps."""
        apps = sorted(
            [dict(name=app.get_display_name(),desktop_id=app.get_id())
             for app in Gio.AppInfo.get_all() if app.get_id() and app.should_show()
             and query.casefold() in (app.get_id()+' '+app.get_display_name()).casefold()],
            key=lambda app:app['desktop_id'])
        return dict(count=len(apps),applications=apps)

    @tool('apps')
    def app_open(self, desktop_id:str):
        """I request a launch with the exact desktop ID from app_find and check acceptance."""
        app = Gio.DesktopAppInfo.new(desktop_id)
        if not app or not app.should_show() or not app.launch([],None):
            raise ValueError('Could not launch that app. Check its current ID with app_find.')
        if app.get_name().casefold().startswith('firefox'):
            self.agent.browser.firefox_task = True
            self.agent.browser.youtube_firefox = True
        return dict(desktop_id=desktop_id,status='launch_requested')

    @tool('apps')
    def download_file(self, url:str, filename:str):
        """I save a public HTTPS download under a new filename in Downloads."""
        return public_download(url, filename)

    @tool('media')
    def music_open(self, service:str, target:str):
        """I open YouTube or Spotify links or search terms. I check actual playback with media_players."""
        if service not in ('spotify', 'youtube'):
            raise ValueError('Choose youtube or spotify.')
        if service == 'youtube' and self.agent.browser.youtube_firefox:
            from browser import site
            if target.startswith('https://'):
                if site(target) != 'youtube':
                    raise ValueError('I need a YouTube link.')
                return self.agent.browser.play_video(target)
            return self.agent.browser.play_music(target)
        if target.startswith('https://'):
            parsed = https(target)
            hosts = {'youtube': {'youtube.com', 'www.youtube.com', 'music.youtube.com', 'youtu.be'},
                     'spotify': {'open.spotify.com'}}
            if parsed.hostname not in hosts[service]:
                raise ValueError('Use a link for the selected music service')
            track = re.fullmatch(r'/(track|album|playlist|episode)/([A-Za-z0-9]+)/?', parsed.path)
            if service == 'spotify' and track:
                bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
                player = 'org.mpris.MediaPlayer2.spotify'
                if player in players(bus):
                    uri = f'spotify:{track[1]}:{track[2]}'
                    session_call(bus, player, PLAYER_PATH, PLAYER_API, 'OpenUri', GLib.Variant('(s)', (uri,)))
                    return {'status': 'open_requested', 'player': player, 'uri': uri}
            url, status = target, 'browser_open_requested'
        else:
            if '://' in target or not target.strip():
                raise ValueError('Supply a direct HTTPS link or search terms')
            url = ('https://www.youtube.com/results?' + urlencode({'search_query': target})
                   if service == 'youtube' else 'https://open.spotify.com/search/' + quote(target, safe=''))
            status = 'search_requested'
        if not Gio.AppInfo.launch_default_for_uri(url, None):
            raise RuntimeError('The default browser did not accept the link')
        return dict(host=https(url).hostname, service=service, status=status)

    @tool('media')
    def media_players(self):
        """I check desktop players for playback state, artist, track and player ID."""
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        return {'players': [now_playing(bus, name) for name in players(bus)]}

    @tool('media')
    def media_control(self, action:str, player:str=None):
        """I play, pause, stop, go next or previous and check the result. I select a player by ID when several are active."""
        if action not in ('play','pause','next','previous','stop'):
            raise ValueError('Choose play, pause, next, previous or stop.')
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        names = players(bus)
        if player is None and len(names) == 1:
            player = names[0]
        if player not in names:
            raise ValueError(f'Select one active player from {names}')
        session_call(bus, player, PLAYER_PATH, PLAYER_API, action.capitalize())
        return {'requested': action, **now_playing(bus, player)}

    @tool('embodiment')
    def speaker_volume(self, percent:int=None, muted:bool=None):
        """I check speaker volume and mute state, or change either when requested."""
        sink = '@DEFAULT_AUDIO_SINK@'
        if percent is not None:
            subprocess.run(['wpctl', 'set-volume', sink, f'{percent}%'], check=True)
        if muted is not None:
            subprocess.run(['wpctl', 'set-mute', sink, '1' if muted else '0'], check=True)
        return {'current': subprocess.check_output(['wpctl','get-volume',sink],text=True).strip()}
