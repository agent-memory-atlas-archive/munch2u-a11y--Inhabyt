"""Measure Ollama's formatted input, including role markers and tool schemas."""
from dataclasses import dataclass, field
from functools import cache
from hashlib import sha256

from tokenizers import Regex, Tokenizer, models, pre_tokenizers


def excerpt_id(text):
    return sha256(text.encode()).hexdigest()


@cache
def tokenizer(model, post):
    # Reuse the running model's vocabulary. No separate download or model weights.
    info = post('show',model=model,verbose=True)['model_info']
    pre = info.get('tokenizer.ggml.pre')
    if pre not in ('granite-docling','qwen35'):
        return None
    tokens = info['tokenizer.ggml.tokens']
    merges = [tuple(pair.split(' ')) for pair in info['tokenizer.ggml.merges']]
    enc = Tokenizer(models.BPE({s:i for i,s in enumerate(tokens)},merges))
    enc.add_special_tokens([s for s,t in zip(tokens,info['tokenizer.ggml.token_type']) if t!=1])
    enc.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    if pre=='qwen35':
        pattern = Regex(r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?[\p{L}\p{M}]+|\p{N}| ?[^\s\p{L}\p{M}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")
        enc.pre_tokenizer = pre_tokenizers.Sequence([
            pre_tokenizers.Split(pattern,'isolated'),
            pre_tokenizers.ByteLevel(add_prefix_space=False,use_regex=False)])
    return enc


@dataclass
class SessionTurn:
    turn: int
    question: str
    answer: str
    covered: set = field(default_factory=set)

    def messages(self):
        return [dict(role='user',content='[Earlier in this session]\n'+self.question),
                dict(role='assistant',content=self.answer)]


def fit(args, post, reserve, recent=(), retrieval=(), steps=(), archived=None, session=None, presentation=None):
    """Keep the current request and newest tool exchange intact on every turn."""
    enc = tokenizer(args['model'],post)
    def count(text):
        return len(enc.encode(text).ids) if enc else len(text.encode())

    limit = args['options']['num_ctx']
    base = args['messages']
    recent = list(recent)
    ordinary = [entry for entry in retrieval if entry[0] or not steps]
    entries = [entry for entry in ordinary if not session or entry not in session.covered]
    while True:
        # Trim by retrieval rank even when the worker reads passages by topic.
        shown = sorted(entries,key=lambda item:presentation[item[1]]) if presentation else entries
        notes = ''.join(line for note,line in shown if note)
        past = ''.join(line for note,line in shown if not note)
        extra = ''
        if notes:
            extra += '\nMy reference material'+notes
        if past:
            extra += '\nEarlier requests I recall'+past
        if archived:
            extra += '\nI can reopen these results with recall(receipt=number) — '+', '.join(archived)
        messages = list(base)
        if extra:
            messages[0] = dict(base[0],content=base[0]['content']+extra)
        messages[1:1] = recent
        if session:
            messages[1:1] = session.messages()
        messages.extend(m for step in steps for m in step)
        args['messages'] = messages
        rendered = post('chat',**args,_debug_render_only=True)['_debug_info']
        used = count(rendered['rendered_template'])
        if used+reserve<=limit:
            return dict(prompt=used,rag=count(notes+past),reserve=reserve,limit=limit,
                        unit='tokens' if enc else 'bytes',images=rendered.get('image_count',0),
                        session_turn=session.turn if session else None,
                        retrieved=[excerpt_id(line) for _,line in shown],
                        recent_pairs=len(recent)//2,excerpts=len(entries),archived=len(archived or ()))
        # Always remeasure the rendered prompt. Removing a pair can also change
        # the model's template, and no tool result may outlive its call.
        if session:
            # Give the normal prompt its original retrieval back before trimming anything.
            session = None
            entries = ordinary
        elif len(recent)>2:
            del recent[:2]
        elif entries:
            entries.pop()
        elif len(steps)>1:
            for result in steps.pop(0)[1:]:
                archived.append(result['tool_name']+' '+result['content'].partition(']')[0]+']')
        elif recent:
            recent.clear()
        else:
            raise ValueError(f'Input needs {used} plus {reserve} for a reply in a {limit} context. '
                             'Nothing was cut. Send the long material as a file for section-by-section reading.')
