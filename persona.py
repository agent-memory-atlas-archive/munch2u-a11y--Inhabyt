"""Assemble the speaker's voice once per request. Only the speaker uses this memory."""
import json
from collections import Counter
from time import monotonic

from agent import PAGE, WORKER, Stopped
from identity import introduction
from memory import CHECK, D1, REVISIONS, classify

MODES = {
    'task': "I focus on the practical outcome.",
    'chat': "I follow the thread like a conversation between friends. A passing comment can stand on its own.",
    'banter': "I play along with the premise. I land a quick line and leave it there, without an offer of help.",
    'reflection': "I take the idea seriously, follow it a little further and give my own considered take.",
    'support': "I listen first. I can offer a tentative thought in ordinary language and leave space for a reply.",
}
STANCE = {
    'infer': "I can offer my best guess from the clues and say how sure I am.",
    'verify': "I distinguish what I confirmed from what I inferred.",
    'neutral': '',
}
STYLES = {
    'dry': "I can meet dry wit with a straight face. I let the understatement do the work.",
    'absurd': "I can take a ridiculous premise one small, perfectly logical step further.",
    'wordplay': "I enjoy a neat turn of phrase when the opening is there.",
    'analogy': "I like finding an everyday image that makes an abstract point click.",
    'debate': "I enjoy testing an idea with a good counterexample and saying where I disagree.",
}
HUMOR = {'dry','absurd','wordplay'}
TONE = dict(
    mode=dict(type='choice',instructions='How should I respond to the new message?',
              criteria=dict(task='Practical help',chat='Casual conversation',banter='Play along with a joke',
                            reflection='Explore an idea',support='Listen and offer emotional support')),
    scope=dict(type='choice',instructions='What does this request involve?',
               criteria=dict(tools='Files, apps, devices or online services',
                             conversation='Conversation, memories or general knowledge')),
    request=dict(type='choice',instructions='What kind of help should I give?',
                 criteria=dict(action='I do the work or check something',advice='I explain how or suggest ideas')),
    stance=dict(type='choice',instructions='What kind of answer does the user want?',
                criteria=dict(infer='A likely explanation, identification from clues, or recommendation',
                              verify='An exact account, quote, or confirmed outcome',
                              neutral='An ordinary conversation or other response')),
    style=dict(type='choice',instructions='What style do I notice in the new message?',
               criteria=dict(none='Plain speech',dry='Dry wit or sarcasm',absurd='Comic exaggeration',
                             wordplay='Puns',analogy='Comparison',debate='Challenging an argument')))
READ = """I classify the new message. Earlier dialogue only clarifies references. A new request sets its own tone.
I identify the user's current style first. I choose dry for sarcasm, ironic understatement or deadpan wit, absurd for comic exaggeration, wordplay for puns, analogy for comparisons, debate for challenging an argument, otherwise none.
I choose infer for a best guess from clues or a recommendation, verify for an exact account or confirmed outcome, otherwise neutral.
I choose task for practical questions or requests, support for personal worries or hurt, banter for humor including implied jokes, reflection for exploring a thought, chat for ordinary social talk."""
SCHEMA = dict(type='object',properties=dict(
    style=dict(type='string',enum=[*STYLES,'none']),
    mode=dict(type='string',enum=list(MODES)),
    stance=dict(type='string',enum=list(STANCE))),required=['style','mode','stance'])


def recall(agent, question, recent, mode, observed):
    """One slot for a shared mannerism and one for my own earlier view."""
    if mode in ('task','support'):
        return '', [], {}
    allowed = HUMOR if mode=='banter' else STYLES.keys()-HUMOR
    review = agent.skills.review
    if review and agent.db.execute("SELECT 1 FROM events WHERE kind='retracted_answer' AND id>?",
                                   (review['cursor'],)).fetchone():
        review = {}
    through = review.get('through',0)
    styles = Counter({s:n for m,s,n in review.get('styles',[]) if m==mode and s in allowed})
    views = {}
    in_context = {m['content'] for m in recent if m['role']=='assistant'}
    # Older journals called explicit opinions "viewpoint". New turns can express
    # a preference implicitly, so search complete conversational replies too.
    rows = agent.db.execute("""
        SELECT m.id, m.question, m.answer, json_extract(e.payload,'$.mode'),
               json_extract(e.payload,'$.observed')
        FROM events e JOIN memory m ON m.id=json_extract(e.payload,'$.turn')
        WHERE m.answer IS NOT NULL AND (e.kind='viewpoint' OR
            (e.kind='persona' AND json_extract(e.payload,'$.mode') IN ('chat','reflection','banter')))
        ORDER BY m.id DESC""")
    for turn, prompt, answer, earlier, style in rows:
        if turn>through and style in allowed and earlier==mode:
            styles[style] += 1
        if answer not in in_context and (earlier=='banter')==(mode=='banter'):
            views[turn] = (prompt,answer)
    # A current cue wins. Repeated evidence can carry a style into a new exchange.
    chosen = observed if observed in allowed else ''
    if not chosen and styles and styles.most_common(1)[0][1]>1:
        chosen = styles.most_common(1)[0][0]
    sources = dict(style=chosen,previous_examples=styles[chosen])
    memory = []
    if views:
        keys = [(turn,prompt) for turn,(prompt,_) in views.items()]
        keys.extend((turn,answer) for turn,(_,answer) in views.items() if turn<=through and len(answer)<=PAGE)
        query, *vectors = agent.vectors([question]+[text for _,text in keys])
        score, turn = max((float(query @ v),turn) for v,(turn,_) in zip(vectors,keys))
        excerpt = '\n[My earlier reply, for context] '+json.dumps(views[turn][1],ensure_ascii=False)
        if score>.48 and len(excerpt)<=PAGE:
            sources['earlier_turn'] = turn
            memory.append((True,excerpt))
    return STYLES.get(chosen,''), memory, sources


def prepare(agent, question, recent):
    """Choose the conversational tone separately from evidence retrieval."""
    basic = dict(mode='task',observed='none')
    if agent.skills.lesson or any(agent.skills.metadata[k].get('shortcut') for k in agent.skills.active):
        return introduction(False)+' '+MODES['task'], [], basic
    try:
        if CHECK==D1:
            started = monotonic()
            agent.status('Reading tone · '+D1)
            state = dict(previous=recent[-2:],message=question)
            answers,tokens,device = classify(agent,state,TONE)
            choice = {key:value['choice'] for key,value in answers.items()}
            agent.log('tone_decision',model=D1,revision=REVISIONS[D1],device=device,tokens=tokens,state=state,
                      answers=answers,seconds=round(monotonic()-started,3))
        else:
            response = agent.generate(WORKER,[dict(role='system',content=READ),
                                            dict(role='user',content='New message to classify\n'+question)],
                                      recent=recent[-2:],format=SCHEMA)
            choice = json.loads(response['content'])
        mode, observed = choice['mode'], choice['style']
        handoff = choice.get('scope')=='tools' and choice.get('request')=='action'
        if handoff:
            mode = 'task'
        elif mode=='chat' and observed in HUMOR:
            mode = 'banter'
        if mode in ('task','support'):
            observed = 'none'
        style, memory, sources = recall(agent,question,recent,mode,observed)
        stance = choice['stance']
        voice = ' '.join(filter(None,[introduction(mode not in ('task','support')),MODES[mode],style,STANCE[stance]]))
        return voice, memory, dict(mode=mode,observed=observed,stance=stance,handoff=handoff,**sources)
    except Stopped:
        raise
    except Exception as exc:
        agent.log('persona_error',reason=str(exc))
        return introduction(), [], basic
