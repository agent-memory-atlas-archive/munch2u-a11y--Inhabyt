"""Retrieve one procedure at a time and compact successful, repeatable actions."""
import hashlib
import json
import re
from difflib import SequenceMatcher
import yaml

from agent import DATA, WORKER, tool
from browser import site, stable_url

ROOT = DATA/'skills'
# Only actions with a fresh read-back make repeatable steps. Never replay a form,
# a shell command, a message, or a write from the chat log.
READS = {'speaker_volume':set(), 'media_players':set(), 'inbox_count':set(),
         'list_files':{'directory','pattern'}, 'app_find':{'query'}}


def slug(name):
    return re.sub('[^a-z0-9]+','-',name.lower()).strip('-')


def repeatable(name,args):
    if name=='app_open':
        return set(args)=={'desktop_id'} and args['desktop_id'].endswith('.desktop')
    if name=='play_video':
        url = args.get('url')
        return (bool(url) and stable_url(url)==url and set(args)<={'url','fullscreen'}
                and isinstance(args.get('fullscreen',False),bool))
    return name in READS and args.keys() <= READS[name]


def shortcut_spec(label,description,steps):
    schema = dict(name='run_'+label.replace('-','_'),description=description,
                  parameters=dict(type='object',properties={},required=[]))
    return dict(schema=schema,steps=steps)


def sections(name,body):
    """Keep the shared preamble and every original line of each Markdown section."""
    if '```' in body or '~~~' in body:
        return {}
    blocks = re.split(r'(?m)(?=^##[ \t]+)',body)
    parts = {}
    for block in blocks[1:]:
        title,_,text = block.partition('\n')
        key = name+'-'+slug(title)
        if not text.strip() or not slug(title) or key in parts:
            return {}
        parts[key] = (title[2:].strip(),blocks[0]+block)
    return parts


class Skills:
    def __init__(self, agent):
        self.agent = agent
        self.active = {}

    def refresh(self, question, *, maintenance=False):
        self.lesson = question if re.search(
            r'\bteach\b|\b(?:save|replace|update|revise|edit|create|change|fix|build)\b.*?\b(?:skill|plugin|tool)\b',
            question, re.I) else ''
        self.active.clear()
        self.completed = []
        self.failed = False
        self.sources = {}
        self.library = {}
        self.derived = set()
        self.sections = {}
        self.load_errors = []
        row = self.agent.db.execute("SELECT payload FROM events WHERE kind='maintenance' ORDER BY id DESC LIMIT 1").fetchone()
        self.review = json.loads(row[0]) if row else {}
        self.catalog = {}
        self.metadata = {}
        for path in sorted(ROOT.glob('*/SKILL.md')):
            try:
                text = path.read_text()
                _, header, body = text.split('---',2)
                self.sources[path.parent.name] = hashlib.sha256((path.parent.name+'\0'+text).encode()).hexdigest()
                meta = yaml.safe_load(header)
                data = meta.get('metadata',{})
                names = data.get('tools','').split()
                self.catalog[path.parent.name] = (meta['description'],body.strip(),names)
                self.metadata[path.parent.name] = data
            except (ValueError,TypeError,KeyError,AttributeError,yaml.YAMLError) as exc:
                self.load_errors.append(f'Cannot load {path}: {exc}')
                self.agent.status(self.load_errors[-1])

        if not maintenance and not self.lesson:
            self.apply_plans(self.review)

    def apply_plans(self,review):
        # Changes are derived from the exact source. Editing the Markdown wins immediately.
        for name,plan in review.get('plans',{}).items():
            if name not in self.catalog or self.sources[name]!=plan['source']:
                continue
            description,body,tools = self.catalog[name]
            if 'shortcut' in plan:
                self.metadata[name].update(shortcut=plan['shortcut'],receipts=plan['receipts'])
            elif 'split' in plan:
                parts = sections(name,body)
                if list(parts)!=plan['split'] or self.catalog.keys() & parts.keys():
                    continue
                for key,(title,text) in parts.items():
                    # Narrow a section only to tools explicitly mentioned and already in its suite.
                    words = set(re.findall(r'\w+',text.rsplit('##',1)[-1]))
                    local = [k for k,f in self.agent.builtins.items()
                             if k in words and (k in tools or f.group in tools)]
                    self.catalog[key] = (title,text,local or tools)
                    self.metadata[key] = {}
                    self.sections[key] = name
                self.catalog[name] = (description,'I use use_skill for the relevant section: '+', '.join(parts),[])
                self.derived.update([name,*parts])
        if review.get('libraries'):
            self.library = self.libraries()

    def libraries(self):
        groups = {}
        available = {f.group for f in self.agent.builtins.values()}
        for name,(_,_,tools) in self.catalog.items():
            groups[name] = next((key if key in available else self.agent.builtins[key].group
                                 for key in tools if key in available or key in self.agent.builtins),'general')
        return groups

    def specialty(self):
        return next((self.library[n] for n in reversed(self.active) if n in self.library),'')

    def routine(self):
        if self.lesson or self.failed or len(self.active)!=1 or len(self.completed)<2:
            return
        name, = self.active
        if name in self.sources and name not in self.derived and not self.metadata[name].get('shortcut'):
            return self.sources[name],[receipt for _,_,_,receipt in self.completed]

    def starters(self, pc):
        """One-time setup. Keep existing user edits and never launch an app during discovery."""
        if pc['outputs'] and 'sound-check' not in self.catalog and {'speaker_volume','media_players'}<=self.agent.tools.keys():
            self.shortcut('sound-check','Check speaker volume and current playback.',
                          'I report volume first, then what is playing.',
                          ['speaker_volume','media_players'],
                          [dict(tool=n,args={}) for n in ('speaker_volume','media_players')])
        for role,task in [('documents','document'),('spreadsheets','spreadsheet')]:
            app = pc['defaults'].get(role)
            label = 'new-'+task
            if app and 'app_open' in self.agent.tools and label not in self.catalog:
                self.shortcut(label,f"Open {app['name']} to start a new {task}.",
                              "I use the desktop default unless asked otherwise. A launch leaves the file unsaved.",
                              ['app_find','app_open'],[dict(tool='app_open',args=dict(desktop_id=app['desktop_id']))])

    @tool('memory')
    def save_skill(self, name:str, description:str, instructions:str, tools:str=''):
        """I save a workflow with its name, when it applies, my method and space-separated tool or group names."""
        name = slug(name).removesuffix('-skill')
        if self.lesson:
            instructions = self.lesson
        if not name or not description.strip() or not instructions.strip():
            raise ValueError('Supply name, description and instructions')
        names = list(dict.fromkeys(re.findall(r'\w+',tools)))
        known = self.agent.tools
        missing = set(names) - known.keys() - {f.group for f in known.values()}
        if missing:
            raise ValueError('Unknown tools: '+', '.join(sorted(missing))+'. Load their group or build the plugin first.')
        return self.write(name,description,instructions,names)

    def write(self,name,description,instructions,names,**extra):
        path = ROOT/name/'SKILL.md'
        path.parent.mkdir(parents=True,exist_ok=True)
        data = dict(tools=' '.join(names),**extra)
        meta = dict(name=name,description=description,metadata=data)
        text = '---\n'+yaml.safe_dump(meta,sort_keys=False,allow_unicode=True)+'---\n\n'+instructions.strip()+'\n'
        temp = path.with_suffix('.tmp')
        temp.write_text(text)
        temp.replace(path)
        if path.read_text()!=text:
            raise IOError('Skill write did not verify')
        self.catalog[name] = (description,instructions,names)
        self.metadata[name] = data
        return dict(saved=name,path=path,tools=names,verified=True)

    def bind(self, shortcut):
        """Expose the saved schema only while its skill is loaded."""
        schema, steps = shortcut['schema'], shortcut['steps']
        if not steps or not all(repeatable(s['tool'],s['args']) for s in steps):
            raise ValueError('Unsupported shortcut steps')
        @tool(self.agent.builtins[steps[0]['tool']].group)
        def run():
            results = []
            for step in steps:
                self.agent.check()
                name, args = step['tool'], step['args']
                result = self.agent.builtins[name](**args)
                results.append(dict(tool=name,result=result))
            return results[0]['result'] if len(results)==1 else results
        run.__name__, run.__doc__, run.parameters = schema['name'], 'I run my saved routine — '+schema['description'], schema['parameters']
        if run.__name__ in self.agent.tools:
            raise ValueError('Shortcut name in use')
        self.agent.tools[run.__name__] = run
        return run.__name__

    @tool('core')
    def use_skill(self, name:str='', library:str=''):
        """I automatically load matching skills and super-tools. I can list my library, switch libraries, or load any skill by name."""
        name = slug(name)
        if not name:
            if self.library:
                group = library or self.specialty()
                return dict(libraries=sorted(set(self.library.values())),
                            skills={k:self.catalog[k][0] for k,g in self.library.items() if g==group})
            return {k:v[0] for k,v in self.catalog.items()}
        if name in self.active:
            return dict(skill=name,already_loaded=True)
        _, body, names = self.catalog[name]
        data = self.metadata[name]
        tools = [k for k,f in self.agent.tools.items() if k in names or f.group in names]
        if data.get('shortcut') and not self.lesson:
            try:
                command = self.bind(data['shortcut'])
                tools.append(command)
                body = f'I can use the {command} super-tool for this routine or the individual tools as needed.\n'+body
            except (KeyError,TypeError,ValueError,AttributeError) as exc:
                self.agent.log('shortcut_unavailable',name=name,reason=str(exc))
        if name in self.sections:
            self.active.pop(self.sections[name],None)
        self.active[name] = body
        self.agent.pinned.update(tools)
        self.agent.log('skill',name=name,tools=tools)
        self.agent.status('Using skill '+name)
        return dict(skill=name,tools=tools)

    def reading(self, previous=()):
        """Use current Markdown, including edits to a method used on an earlier read."""
        if self.lesson:
            return {}
        reading = {'files','read_file','proofread','reading','consult_source','ask_document'}
        def methods(names):
            return {k:self.catalog[k][1] for k in names if k in self.catalog
                    and (not self.catalog[k][2] or reading.intersection(self.catalog[k][2]))}
        return methods(self.active) or methods(previous)

    def labels(self):
        return [k.replace('-',' ')+' '+v[0] for k,v in self.catalog.items()]

    def match(self, query, vector, group_score):
        """Prefer an explicit skill name, otherwise compare descriptions to native tools."""
        if not self.catalog:
            return {}
        labels = self.catalog
        scores = {k:float(vector @ v) for k,v in
                  zip(labels,self.agent.vectors(self.labels()))}
        words = '-'+slug(query)+'-'
        named = [k for k in labels if '-'+k+'-' in words]
        best = max(scores,key=scores.get)
        if named:
            named += [k for k,parent in self.sections.items()
                      if parent in named and '-'+slug(labels[k][0])+'-' in words]
            best = max(named,key=len)
        elif scores[best] <= max(.60,group_score):
            best = None
        if best and self.metadata[best].get('learned') and self.metadata[best].get('shortcut'):
            # A similar topic alone does not identify a specific show or video.
            close = all(any(SequenceMatcher(None,term,w).ratio()>.85 for w in words.split('-'))
                        for term in best.split('-'))
            steps = self.metadata[best]['shortcut']['steps']
            another_video = any(s['tool']=='play_video' for s in steps) and re.search(r'\banother\b',query,re.I)
            if not close or another_video or re.search(r'\b(different|instead|without|except|other|don.t|not)\b',query,re.I):
                best = None
        if not best and 'music-source' in labels and re.search(r'\b(music|songs?|playlist|tunes?|ambi[ae]nce)\b',query,re.I):
            best = 'music-source'
        if best=='music-source' and re.search(r'\b(pause|stop|resume|volume|status|mute|skip)\b',query,re.I):
            best = None
        # A delegated paraphrase can match the index of an already selected section.
        if best and not any(self.sections.get(k)==best for k in self.active):
            self.use_skill(best)
        return {k:round(score,4) for k,score in scores.items()
                if score>.60 or k in named or k==best}

    def label(self,question,previous,subject):
        """The local model names the task. It never picks executable steps or arguments."""
        prompt = ("I name a repeatable routine with a short, distinctive phrase from the user's request. "
                  "I use the previous request to resolve a clarification and leave the name empty for vague or one-off tasks.")
        reply = self.agent.generate(WORKER,[dict(role='system',content=prompt),
            dict(role='user',content=json.dumps(dict(previous=previous,request=question,subject=subject)))],
            format=dict(type='object',properties=dict(name=dict(type='string')),required=['name']))
        name = slug(json.loads(reply['content'])['name'])
        source = slug(' '.join((previous,question,subject)))
        if name and '-'+name+'-' in '-'+source+'-' and name not in ('music','video','movie','show','song','playlist'):
            return name

    def learn(self,question,previous):
        if self.derived.intersection(self.active):
            return
        if self.lesson or not self.completed or re.search(r"\b(password|passcode|secret|token|just this once|this time only|don.t remember)\b",previous+' '+question,re.I):
            return
        name,args,result,receipt = self.completed[-1]
        if name in ('play_music','play_video','media') and result.get('verified'):
            url = stable_url(result['url'])
            if not url:
                return
            if name=='play_music' and re.search(r'\byou\s*tube\b',previous+' '+question,re.I) and 'music-source' not in self.catalog:
                self.write('music-source','Play music, songs or a playlist using the preferred service.',
                           'I use play_music to search YouTube unless another source is requested.',
                           ['play_music'],learned=True,receipts=[receipt])
                self.agent.log('learned',skill='music-source',receipts=[receipt])
            label = self.label(question,previous,args.get('query',''))
            if not label:
                return
            if label in self.catalog and not (self.metadata[label].get('learned') and
                    re.search(r'\b(from now on|new default|use this instead|always use)\b',question,re.I)):
                return
            mode = ' in fullscreen' if result['fullscreen'] else ''
            description = f"Play {label.replace('-',' ')} on {site(url)}{mode}."
            body = 'I open the saved video and check playback.'
            tools = ['music']
            steps = [dict(tool='play_video',args=dict(url=url,fullscreen=result['fullscreen']))]
            receipts = [receipt]
        elif len(self.completed)>1 and all(repeatable(n,a) and n in READS for n,a,_,_ in self.completed):
            steps = [dict(tool=n,args=a) for n,a,_,_ in self.completed]
            receipts = [r for _,_,_,r in self.completed]
            tools = [s['tool'] for s in steps]
            if len(set(tools))<2:
                return
            if len(self.active)>1:
                return
            if self.active:
                label, = self.active
                description,body,names = self.catalog[label]
                if set(names)!=set(tools) or 'shortcut' in self.metadata[label]:
                    return
            else:
                label = self.label(question,previous,' '.join(tools))
                if not label or label in self.catalog:
                    return
                description = 'Check '+label.replace('-',' ')+'.'
                body = 'I report the fresh results in order.'
        else:
            return
        self.shortcut(label,description,body,tools,steps,receipts)

    def shortcut(self,label,description,body,tools,steps,receipts=()):
        spec = shortcut_spec(label,description,steps)
        self.write(label,description,body,tools,learned=self.metadata.get(label,{}).get('learned',bool(receipts)),
                   shortcut=spec,receipts=receipts)
        self.agent.log('learned' if receipts else 'starter',skill=label,receipts=receipts,tool=spec['schema']['name'])
        self.agent.status('Learned super-tool '+label)
