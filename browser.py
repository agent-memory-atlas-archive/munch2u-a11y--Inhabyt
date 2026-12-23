"""Inhabyt's visible browser and current working tab."""
import json
import re
import subprocess
from urllib.parse import parse_qs, quote_plus, urlsplit

from agent import setting, DATA, NOTES, tool
from firefox_player import FirefoxPlayer, search


class Browser:
    def __init__(self, agent):
        self.agent = agent
        self.context = None
        self.page = None
        self.firefox = FirefoxPlayer(agent)
        self.firefox_tab = False

    def begin(self, question):
        """A browser choice is scoped to this request unless the user makes it a default."""
        preference = NOTES/'youtube-browser.md'
        self.youtube_firefox = preference.exists() and 'firefox' in preference.read_text().lower()
        self.replay = None
        self.firefox_task = False
        for sentence in re.split(r'(?<=[.!?])\s+|\n+',question.lower()):
            choice = re.search(r'\b(?:using|use|in|with|via|prefer|switch to) (?:my )?(firefox|chromium)\b',sentence)
            if not choice or re.search(r"\b(?:don.t|never|stop|avoid|not|what if)\b",sentence):
                continue
            self.youtube_firefox = choice[1]=='firefox'
            self.firefox_task = self.youtube_firefox
            if re.search(r'\byou\s*tube\b',sentence) and re.search(r'\b(from now on|by default|always|i prefer)\b',sentence):
                note = f"My preferred browser for YouTube is {choice[1].capitalize()}."
                preference.write_text(note+'\n')
                self.agent.log('preference',path=preference,note=note)
        if re.search(r'\b(same|previous|last|again|replay)\b',question,re.I) and re.search(
                r'\b(video|song|track|music|stream|playlist)\b',question,re.I):
            row = self.agent.db.execute("""SELECT json_extract(payload,'$.value') AS video FROM events
                WHERE kind='result' AND branch IN ('personal','hands-free')
                AND json_extract(payload,'$.error')=0
                AND json_extract(payload,'$.tool') IN ('play_video','play_music','media')
                AND CASE WHEN json_valid(video) THEN json_extract(video,'$.verified') END=1
                ORDER BY id DESC LIMIT 1""").fetchone()
            if row:
                self.replay = json.loads(row[0])

    def focus(self, request):
        """Carry the selected player across the speaker and the delegated task."""
        if not self.youtube_firefox or re.search(r'\b(spotify|netflix)\b',request,re.I):
            return False
        youtube = re.search(r'\byou\s*tube\b',request,re.I) or 'music-source' in self.agent.skills.active
        if self.replay and site(self.replay['url'])=='youtube':
            youtube = True
        if youtube:
            self.firefox_task = True
        return bool(youtube and re.search(r'\b(play|open|replay|start|resume|put on)\b',request,re.I))

    def tab(self):
        if not self.context:
            from playwright.sync_api import sync_playwright
            self.engine = sync_playwright().start()
            # Keep the desktop browser's normal networking, component updates
            # and keyring. Control Inhabyt's own profile over a private pipe.
            profile = DATA/'browser'
            self.context = self.engine.chromium.launch_persistent_context(
                profile, headless=False,
                no_viewport=True, chromium_sandbox=True, ignore_default_args=True,
                args=[f'--user-data-dir={profile}', '--remote-debugging-pipe',
                      '--no-first-run', '--no-default-browser-check','--hide-crash-restore-bubble',
                      '--disable-infobars','about:blank'])
            self.context.set_default_timeout(float(setting('BROWSER_WAIT_MS','30000')))
            self.context.on('close',lambda *_: setattr(self,'context',None))
        if not self.page or self.page.is_closed():
            self.page = next((p for p in self.context.pages if p.url=='about:blank'),None) or self.context.new_page()
        self.page.bring_to_front()
        return self.page

    @tool('browser')
    def browse(self, url:str=''):
        """I open URLs in the selected browser. My interactive Chromium tabs also return text, links and controls."""
        if url and urlsplit(url).scheme not in ('http','https'):
            raise ValueError('Use an http or https URL')
        if self.firefox_task or (self.youtube_firefox and site(url)=='youtube') or (not url and self.firefox_tab):
            if not url:
                raise ValueError('I can open Firefox links and use YouTube playback tools. I cannot inspect arbitrary Firefox pages.')
            self.firefox_tab = True
            if stable_url(url) and site(url)=='youtube':
                return self.play_video(url)
            subprocess.Popen(['firefox','--new-tab',url])
            return dict(browser='Firefox',status='open_requested',url=url)
        self.firefox_tab = False
        tab = self.tab()
        if url:
            tab.goto(url,wait_until='domcontentloaded')
        return tab.url+'\n'+tab.locator('body').aria_snapshot()

    @tool('browser')
    def web_search(self, query:str):
        """I search the web for current information, sites, sources and links."""
        if self.youtube_firefox and re.search(r'\byou\s*tube\b',query,re.I):
            return search(query)
        return self.browse('https://www.google.com/search?q='+quote_plus(query))

    @tool('browser')
    def interact(self, role:str, name:str, fill:str=''):
        """I navigate sites and use web apps by clicking links or controls and filling fields by accessible role and exact name."""
        if self.firefox_task or self.firefox_tab:
            raise ValueError('I use play_music to search and play on YouTube in Firefox. Page controls require Chromium.')
        tab = self.tab()
        target = tab.get_by_role(role,name=name,exact=True)
        if fill:
            if role in ('textbox','searchbox') and not target.count():
                alternate = 'searchbox' if role=='textbox' else 'textbox'
                other = tab.get_by_role(alternate,name=name,exact=True)
                if other.count()==1:
                    target = other
            target.fill(fill)
        else:
            target.click()
        return self.browse()

    @tool('music')
    def play_music(self, query:str, fullscreen:bool=False):
        """I search YouTube for music, ambience or videos, start playback and check it. I can switch to fullscreen on request."""
        if self.youtube_firefox:
            video = search(query)
            return dict(selected=video['title'],**self.play_video(video['url'],fullscreen))
        self.firefox_tab = False
        tab = self.tab()
        tab.goto('https://www.youtube.com/results?search_query='+quote_plus(query),wait_until='domcontentloaded')
        link = tab.locator('ytd-video-renderer a#video-title[href*="watch"]').first
        link.wait_for(state='visible')
        title = link.inner_text()
        target = link.evaluate('a => a.href')
        link.click()
        tab.wait_for_url('**/watch?**',wait_until='domcontentloaded')
        return dict(selected=title,**self.verify_playback(tab,fullscreen,target))

    @tool('music')
    def play_video(self, url:str, fullscreen:bool=False):
        """I play a direct HTTPS video link in my browser and verify playback and optional fullscreen. I let the user sign in there if needed."""
        if urlsplit(url).scheme!='https':
            raise ValueError('A direct HTTPS video link is required')
        if self.youtube_firefox and site(url)=='youtube':
            self.firefox_tab = True
            return self.firefox.play(url,fullscreen)
        self.firefox_tab = False
        tab = self.tab()
        tab.goto(url,wait_until='domcontentloaded')
        if urlsplit(tab.url).path.startswith(('/login','/signin')):
            raise ValueError('Sign in directly in the open browser before continuing.')
        return self.verify_playback(tab,fullscreen,url)

    def player(self,tab):
        selector = '#movie_player video:visible' if site(tab.url)=='youtube' else 'video:visible'
        return tab.locator(selector).first

    def window_mode(self,tab,mode):
        session = self.context.new_cdp_session(tab)
        try:
            window = session.send('Browser.getWindowForTarget')
            if window['bounds']['windowState']!=mode:
                session.send('Browser.setWindowBounds',dict(windowId=window['windowId'],
                                                            bounds=dict(windowState=mode)))
        finally:
            session.detach()

    def verify_playback(self,tab,fullscreen,target):
        """Wait for the selected content, not a thumbnail, pre-roll or static first frame."""
        video = self.player(tab)
        video.wait_for(state='visible')
        if site(tab.url)=='youtube' and video.evaluate('v => v.paused'):
            tab.locator('#movie_player').press('k')
        # A YouTube pre-roll can outlast the page timeout. Use the visible Skip
        # button when offered, then wait for the selected player to be ready.
        while True:
            self.agent.check()
            ready = tab.wait_for_function("""() => {
                const p = document.querySelector('#movie_player');
                const failure = p?.querySelector('.ytp-error-content-wrap');
                if (failure?.offsetWidth) return failure.innerText || 'Player error';
                if (p?.classList.contains('ad-showing')) {
                    return [...p.querySelectorAll('button')].some(b => b.offsetWidth &&
                        /^skip( ad)?$/i.test(b.innerText.trim())) && 'skip';
                }
                const v = [...(p || document).querySelectorAll('video')].find(v => v.clientWidth);
                return v?.readyState >= 2 && 'ready';
            }""").json_value()
            if ready=='ready':
                break
            if ready!='skip':
                raise RuntimeError(ready)
            tab.locator('#movie_player.ad-showing button:visible').filter(
                has_text=re.compile(r'^\s*skip( ad)?\s*$',re.I)).first.click()
        start = video.evaluate("""v => {
            v.muted=false;
            if (v.paused) v.play().catch(()=>{});
            return v.currentTime;
        }""")
        tab.wait_for_function("""([v,start]) => {
            const p = v.closest('#movie_player');
            return v.isConnected && v.clientWidth && !v.paused && !v.muted && v.volume>0 &&
                !p?.classList.contains('ad-showing') && !v.error && v.readyState>=2 &&
                v.currentTime>start+2;
        }""",arg=[video.element_handle(),start])
        if fullscreen:
            self.window_mode(tab,'fullscreen')
            tab.wait_for_function('innerWidth >= screen.width && innerHeight >= screen.height')
            if not video.evaluate('v => !!document.fullscreenElement?.contains(v)'):
                if site(tab.url)=='youtube':
                    tab.locator('#movie_player').press('f')
                else:
                    video.evaluate('v => v.requestFullscreen()')
            tab.wait_for_function('v => document.fullscreenElement?.contains(v) && !v.paused',
                                  arg=video.element_handle())
        state = self.state(tab)
        if (state['paused'] or state['advert'] or state['muted'] or not state['volume']
                or state['error'] or state['seconds']<=start or (fullscreen and not state['fullscreen'])
                or (state['content_id'] and site(target)=='youtube' and
                    stable_url(target)!='https://www.youtube.com/watch?v='+state['content_id'])
                or (stable_url(target) and stable_url(tab.url)!=stable_url(target))):
            raise RuntimeError('Requested video or playback state was not verified')
        return dict(verified=True,started_at=start,**state)

    def state(self,tab):
        return dict(url=tab.url,title=tab.title(),**self.player(tab).evaluate("""v => ({
            seconds:v.currentTime,paused:v.paused,muted:v.muted,volume:v.volume,
            fullscreen:!!document.fullscreenElement?.contains(v) && innerWidth>=screen.width && innerHeight>=screen.height
                && document.fullscreenElement.clientWidth>=innerWidth-1 && document.fullscreenElement.clientHeight>=innerHeight-1,
            viewport:[innerWidth,innerHeight],screen:[screen.width,screen.height],
            content_id:v.closest('#movie_player')?.getVideoData?.().video_id || null,
            advert:!!document.querySelector('.ad-showing'),
            error:v.error?.message || document.querySelector('.ytp-error-content-wrap')?.innerText || null
        })"""))

    @tool('music')
    def media(self, action:str='status'):
        """I check browser playback position, fullscreen and errors with status. I change playback on request with play, pause, fullscreen or exit_fullscreen."""
        if self.firefox_tab or self.firefox_task:
            return self.firefox.control(action)
        tab = self.tab()
        if action in ('play','fullscreen'):
            return self.verify_playback(tab,action=='fullscreen',tab.url)
        if action=='pause':
            self.player(tab).evaluate('v => v.pause()')
        elif action=='exit_fullscreen':
            tab.evaluate('() => document.fullscreenElement && document.exitFullscreen()')
            self.window_mode(tab,'normal')
        elif action!='status':
            raise ValueError('Use play, pause, fullscreen, exit_fullscreen or status')
        return self.state(tab)


def site(url):
    host = urlsplit(url).hostname
    if host in ('youtube.com','www.youtube.com','music.youtube.com','youtu.be'):
        return 'youtube'
    if host in ('www.netflix.com','netflix.com'):
        return 'netflix'


def stable_url(url):
    """Persist only provider content IDs. Session and tracking parameters stay out."""
    parts = urlsplit(url)
    if site(url)=='youtube':
        video = parts.path.strip('/') if parts.hostname=='youtu.be' else parse_qs(parts.query).get('v',[''])[0]
        if video and video.replace('-','').replace('_','').isalnum():
            return 'https://www.youtube.com/watch?v='+video
    if site(url)=='netflix' and parts.path.startswith('/watch/') and parts.path[7:].isdigit():
        return 'https://www.netflix.com'+parts.path
