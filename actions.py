import base64
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import documents
from agent import DATA, tool


def path(name):
    p = Path(name).expanduser()
    return p if p.is_absolute() else DATA / 'work' / p


def save(p, text):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x', encoding='utf8') as f:
        f.write(text)
    if p.read_text() != text:
        raise IOError('Read-back differs')
    return dict(created=p, bytes=p.stat().st_size, verified=True)


class Actions:
    def __init__(self, agent):
        self.agent = agent
        (DATA/'work').mkdir(exist_ok=True)

    @tool('files')
    def list_files(self, directory:str='.', pattern:str='*'):
        """I explore directories and find files by pattern, including **/*.txt. I use ~/ or absolute paths outside my work folder."""
        root = path(directory)
        if not root.is_dir():
            raise ValueError(f'No folder {root}')
        return dict(directory=root,entries=sorted(str(p.relative_to(root))+('/' if p.is_dir() else '')
                                                  for p in root.glob(pattern)))

    @tool('files')
    def read_file(self, filename:str):
        """I read a file by path. For a long document I get section notes and can inspect exact passages with consult_source."""
        return documents.extract(path(filename))

    @tool('files')
    def create_file(self, filename:str, text:str):
        """I save short text, code or Markdown. For long prose or Word documents I use compose_document."""
        return save(path(filename),text)

    @tool('files')
    def compose_document(self, filename:str, brief:str, source:str=''):
        """I write, review and save long work in sections (.md, .txt or .docx). I pass a brief with purpose, length and constraints, not a draft. Optional source is a reference file. An empty brief resumes unfinished work."""
        from writer import Writer
        return Writer(self.agent,path(filename)).compose(brief,path(source) if source else None)

    @tool('files')
    def revise_document(self, filename:str, section:int, instruction:str):
        """I revise one numbered section (starting at 1) of a document I composed, preserve the others and refresh its reader. Section 0 lists the outline."""
        from writer import Writer
        return Writer(self.agent,path(filename)).revise(section,instruction)

    @tool('files')
    def move_file(self, source:str, destination:str):
        """I organize, rename or move a file to a new destination including its filename. I create missing folders."""
        src, dst = path(source), path(destination)
        if not src.is_file() or dst.exists() or dst.is_symlink():
            raise ValueError('Need an existing source file and an unused destination')
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(src,dst)
        if src.exists() or not dst.is_file():
            raise IOError('Move not verified')
        return dict(moved=src,to=dst)

    @tool('files')
    def proofread(self, filename:str, instruction:str='Fix spelling, grammar and punctuation.'):
        """I call a proofreading subagent for each section of a DOCX, PDF, ODT, Markdown or text document. I save a corrected text copy and report edits."""
        p = path(filename)
        out = p.with_name(p.stem+'.proofread'+('.md' if p.suffix.lower()=='.md' else '.txt'))
        if out.exists():
            raise ValueError(f'{out} already exists. Move it before proofreading again.')
        text, report = documents.proofread(self.agent, documents.extract(p), instruction)
        return {**save(out,text),**report}

    @tool('desktop')
    def command(self, command:str):
        """I run Linux commands and scripts from my work folder to inspect the PC, process files, build or test code. I launch apps directly with app_open."""
        p = subprocess.run(['/bin/bash','-c',command],cwd=DATA/'work',capture_output=True,text=True)
        if p.returncode:
            raise RuntimeError(f'exit {p.returncode}\n{p.stdout}{p.stderr}')
        return p.stdout+p.stderr or 'Exit status 0'

    @tool('vision')
    def look(self, question:str, filename:str='screen', seconds:int=0):
        """I call a local vision subagent to interpret my screen, an image, or a video frame at the given time in seconds."""
        from PIL import Image, ImageGrab
        if filename=='screen':
            image = ImageGrab.grab()
        elif path(filename).suffix.lower() in ('.webm','.mp4','.mov','.mkv','.avi'):
            raw = subprocess.check_output(['ffmpeg','-loglevel','error','-ss',str(seconds),'-i',
                str(path(filename)),'-frames:v','1','-f','image2pipe','-vcodec','png','-'])
            image = Image.open(io.BytesIO(raw))
        else:
            image = Image.open(path(filename))
        out = io.BytesIO()
        image.thumbnail((1280,1280))
        image.convert('RGB').save(out,format='JPEG',quality=92)
        msg = dict(role='user',content=question,images=[base64.b64encode(out.getvalue()).decode()])
        return self.agent.generate('qwen3.5:4b',[msg])['content']

    @tool('plugins')
    def build_plugin(self, name:str, purpose:str):
        """I call a coding subagent to build or revise a Python tool for a new capability or workflow. I describe its single text input, expected result and any issue to fix. I can test it after installation."""
        if not name.isidentifier() or name.startswith('_') or name in self.agent.builtins:
            raise ValueError('Choose a Python identifier that is not a built-in tool')
        p = DATA/'plugins'/(name+'.json')
        previous = p.read_text() if p.exists() else None
        prompt = """I write a small Linux tool and return only executable Python 3 source.
I read one string from sys.argv[1], print the real result and surface failures. For files I expand the supplied path.
I use installed tools, the standard library or requests and keep credentials out of the code."""
        task = purpose
        if previous:
            task = f"I need to revise this installed tool while preserving unrelated behavior.\n{previous}\nRequested change:\n{purpose}"
        messages = [dict(role='system',content=prompt),dict(role='user',content=task)]
        issues = set()
        while True:
            source = self.agent.generate('qwen3.5:4b',messages)['content'].strip()
            code = source.removeprefix('```python').removeprefix('```').removesuffix('```').strip()
            check = subprocess.run([sys.executable,'-m','pyflakes'],input=code,text=True,capture_output=True)
            if not check.returncode:
                break
            error = (check.stdout+check.stderr).strip()
            self.agent.log('code_review',plugin=name,error=error)
            if error in issues:
                raise ValueError('Plugin unchanged. Pyflakes still reports '+error)
            issues.add(error)
            messages = messages[:2] + [dict(role='assistant',content=code),
                        dict(role='user',content='I need the full corrected Python source for these Pyflakes findings.\n'+error)]
        compile(code,name,'exec')
        if previous != (p.read_text() if p.exists() else None):
            raise RuntimeError('The plugin changed while generating code. Reload it before editing.')
        temp = p.with_suffix('.tmp')
        save(temp,json.dumps(dict(description=purpose,code=code),ensure_ascii=False,indent=2))
        temp.replace(p)
        self.agent.tools[name] = self.plugin(p)
        self.agent.pinned.add(name)
        return dict(installed=name,argument='input_text',path=p,updated=bool(previous),tested=False)

    def plugin(self, p):
        spec = json.loads(p.read_text())
        @tool('plugins')
        def invoke(input_text:str=''):
            """Installed plugin."""
            result = subprocess.run([sys.executable,'-c',spec['code'],input_text],cwd=DATA/'work',
                                    text=True,capture_output=True)
            if result.returncode:
                raise RuntimeError(result.stderr or f'Exit {result.returncode}')
            return result.stdout
        invoke.__name__,invoke.__doc__ = p.stem,'I run this installed tool. Its purpose — '+spec['description']
        return invoke
