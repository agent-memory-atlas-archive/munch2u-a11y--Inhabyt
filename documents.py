"""Extract text and apply only literal, unambiguous proofreading edits."""
import json
import subprocess
import zipfile
from xml.etree import ElementTree as ET

from agent import WORKER, pieces


def extract(p):
    match p.suffix.lower():
        case '.docx':
            from docx import Document
            from docx.text.paragraph import Paragraph
            blocks = Document(p).iter_inner_content()
            return '\n'.join(b.text if isinstance(b,Paragraph) else
                             '\n'.join('\t'.join(c.text for c in row.cells) for row in b.rows)
                             for b in blocks)
        case '.odt':
            with zipfile.ZipFile(p) as z:
                root = ET.fromstring(z.read('content.xml'))
            return '\n'.join(''.join(e.itertext()) for e in root.iter() if e.tag.endswith(('}p','}h')))
        case '.pdf':
            return subprocess.check_output(['pdftotext',str(p),'-'],text=True)
        case _:
            return p.read_text()


EDITS = {'type':'object','required':['edits'],'properties':{'edits':{'type':'array','items':{
    'type':'object','required':['original','replacement'],
    'properties':{'original':{'type':'string'},'replacement':{'type':'string'}}}}}}


def apply_edits(block, edits, section):
    """Only change unique, nonoverlapping originals in the supplied passage."""
    spans, applied, skipped = [], [], []
    for edit in edits:
        old, new = edit['original'], edit['replacement']
        if old == new:
            continue
        start = block.find(old)
        end = start + len(old)
        if not old or not new or block.count(old)!=1 or any(a<end and b>start for a,b,_ in spans):
            skipped.append(dict(section=section,**edit))
            continue
        spans.append((start,end,new))
        applied.append(dict(section=section,**edit))
    for start,end,new in sorted(spans,reverse=True):
        block = block[:start]+new+block[end:]
    return block, applied, skipped


def proofread(agent, source, instruction):
    if not source.strip():
        raise ValueError('No readable text. Scanned pages may require vision.')
    chunks = list(pieces(source))
    output, changes, skipped = [], [], []
    for i,block in enumerate(chunks,1):
        prompt = """I proofread the supplied passage, preserving meaning, names, numbers and formatting.
I give each correction as a short, exact, unique original and its replacement. I return an empty edits list if the text is correct."""
        agent.status(f'Proofreading {i} / {len(chunks)}')
        answer = agent.generate(WORKER,[dict(role='system',content=prompt),
                                dict(role='user',content=instruction+'\n\nPassage\n'+block)],
                                format=EDITS)
        edits = json.loads(answer['content'])['edits']
        block, applied, missed = apply_edits(block,edits,i)
        changes.extend(applied)
        skipped.extend(missed)
        output.append(block)
    return ''.join(output),dict(sections=len(chunks),applied=changes,skipped=skipped)
