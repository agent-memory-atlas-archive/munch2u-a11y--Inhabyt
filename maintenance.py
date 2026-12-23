"""Review completed turns and compile optional, source-bound skill improvements."""
from collections import Counter
import fcntl
import hashlib
import json

from agent import Agent, CTX, DATA, EMBED, NOTES, PAGE, RESERVE, WORKER, pieces, post, setting
from context_window import tokenizer
from persona import STYLES
from skills import READS, ROOT, repeatable, sections, shortcut_spec

BUDGET = int(setting('SKILL_TOKENS',str((CTX-RESERVE)//3)))


def inventory():
    files = [*ROOT.glob('*/SKILL.md'), *NOTES.glob('*.md')]
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(str(path.relative_to(DATA)).encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return [digest.hexdigest(),WORKER,EMBED,BUDGET,PAGE]


def progress(db):
    return db.execute("""SELECT coalesce(max(id),0) FROM events
        WHERE kind IN ('answer','persona','viewpoint','retracted_answer','interrupted',
                       'learning_error','persona_error','shortcut_unavailable')
        AND branch IN ('personal','hands-free')""").fetchone()[0]


def independent(agent, body):
    """Only decide whether named sections stand alone. Never generate the replacement steps."""
    prompt = """I review the following Markdown as a document. Can each ## section be
requested and used on its own, with the introduction included every time?
I mark independent true for separate routines, false for steps of one procedure,
dependencies between sections, or uncertainty. I only assess the text."""
    try:
        reply = agent.generate(WORKER,[dict(role='system',content=prompt),
            dict(role='user',content=body)],
            format=dict(type='object',properties=dict(independent=dict(type='boolean')),required=['independent']))
    except ValueError:
        # The whole procedure must fit the reviewer for a lossless decision.
        return False
    return json.loads(reply['content'])['independent'] is True


def routines(db):
    """Group only completed, error-free uses of an unchanged, named skill."""
    runs = {}
    for payload, in db.execute("""SELECT e.payload FROM events e
            JOIN memory m ON m.id=json_extract(e.payload,'$.turn')
            WHERE e.kind='answer' AND m.answer IS NOT NULL
            AND json_extract(e.payload,'$.routine') IS NOT NULL ORDER BY e.id"""):
        item = json.loads(payload)
        signature, receipts = item['routine']
        steps = []
        for receipt in receipts:
            row = db.execute("""SELECT json_extract(c.payload,'$.tool'),json_extract(c.payload,'$.arguments')
                FROM events r JOIN events c ON c.id=json_extract(r.payload,'$.call')
                WHERE r.id=? AND r.kind='result' AND c.kind='call'
                AND json_extract(r.payload,'$.error')=0""",(receipt,)).fetchone()
            if not row or row[0] not in READS or not repeatable(row[0],json.loads(row[1])):
                break
            steps.append(dict(tool=row[0],args=json.loads(row[1])))
        else:
            if len({s['tool'] for s in steps})>1:
                runs.setdefault(signature,[]).append((steps,receipts))
    return runs


def review_skills(agent, previous, changed, count):
    skills = agent.skills
    runs = routines(agent.db)
    plans, issues = {}, list(skills.load_errors)
    for name,(description,body,tools) in skills.catalog.items():
        source = skills.sources[name]
        meta = skills.metadata[name]
        plan = dict(source=source)
        if 'shortcut' in meta:
            try:
                agent.tools = agent.builtins.copy()
                skills.bind(meta['shortcut'])
            except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
                issues.append(f'{name}: {exc}')
        else:
            uses = runs.get(source,[])
            if len(uses)>1 and all(steps==uses[0][0] for steps,_ in uses):
                steps = uses[0][0]
                # A changing query or folder belongs to the user, not a fixed shortcut.
                if all(not s['args'] and (s['tool'] in tools or agent.builtins[s['tool']].group in tools)
                       for s in steps):
                    plan.update(shortcut=shortcut_spec(name,description,steps),
                                receipts=[r for _,ids in uses for r in ids])
        size = count(body)
        if size>BUDGET:
            parts = sections(name,body)
            old = previous.get('plans',{}).get(name,{})
            plan['tokens'] = size
            if (len(parts)>1 and not skills.catalog.keys() & parts.keys()
                    and 'shortcut' not in meta and 'shortcut' not in plan
                    and all(count(text)<=BUDGET for _,text in parts.values())):
                cached = old.get('source')==source and 'independent' in old and not changed
                plan['independent'] = old['independent'] if cached else independent(agent,body)
                if plan['independent']:
                    plan['split'] = list(parts)
            if 'split' not in plan:
                issues.append(f'{name}: {size} tokens, no lossless independent split')
        if len(plan)>1:
            plans[name] = plan
    return plans,issues


def maintain():
    if not (DATA/'journal.db').is_file():
        return dict(status='No initialized agent')
    agent = Agent(lambda _:None,maintenance=True)
    db,skills = agent.db,agent.skills
    last = skills.review
    cursor, files = progress(db), inventory()
    if cursor==last.get('cursor') and files==last.get('inventory'):
        return dict(status='No new interactions or library changes',through=last['through'])
    if BUDGET<=0:
        raise ValueError('INHABYT_SKILL_TOKENS must be positive')
    prior = last.get('through',0)
    through = db.execute('SELECT coalesce(max(id),0) FROM conversation').fetchone()[0]
    before = db.execute('SELECT count(*) FROM vectors').fetchone()[0]
    turns = 0
    for question, in db.execute('SELECT question FROM memory WHERE id>? AND id<=? AND answer IS NOT NULL',
                                (prior,through)):
        agent.vectors(list(pieces(question,PAGE//2)))
        turns += 1
    # Rebuild counts from actual observations, never from the speaker's inferred style.
    styles = Counter()
    for turn,answer,mode,style in db.execute("""SELECT m.id,m.answer,json_extract(e.payload,'$.mode'),
            json_extract(e.payload,'$.observed') FROM events e JOIN memory m
            ON m.id=json_extract(e.payload,'$.turn') WHERE e.kind IN ('persona','viewpoint')
            AND m.answer IS NOT NULL AND m.id<=?""",(through,)):
        if mode in ('support','task'):
            continue
        if style in STYLES:
            styles[(mode,style)] += 1
        if turn>prior and len(answer)<=PAGE:
            agent.vectors([answer])
    for note in NOTES.glob('*.md'):
        items = note.read_text().splitlines() if note.stem in ('preferences','style-preferences') else [note.read_text()]
        for text in items:
            agent.vectors(list(pieces(text,PAGE//2)))
    enc = tokenizer(WORKER,post)
    if enc is None:
        raise ValueError(f'Cannot measure skill tokens for {WORKER}')
    def count(text):
        return len(enc.encode(text).ids)
    plans,issues = review_skills(agent,last,files[1:]!=last.get('inventory',[])[1:],count)
    failures = Counter()
    for kind,tool in db.execute("""SELECT kind,json_extract(payload,'$.tool') FROM events
            WHERE id>? AND id<=? AND branch IN ('personal','hands-free') AND
            (kind IN ('interrupted','learning_error','persona_error','shortcut_unavailable')
             OR (kind='result' AND json_extract(payload,'$.error')=1))""",(last.get('cursor',0),cursor)):
        failures[tool or kind] += 1
    review = dict(cursor=cursor,through=through,inventory=files,turns=turns,plans=plans,failures=failures,
                  styles=[[mode,style,n] for (mode,style),n in sorted(styles.items())],issues=issues)
    skills.apply_plans(review)
    labels = skills.labels()
    for label in labels:
        agent.vectors([label])
    review['indexed'] = db.execute('SELECT count(*) FROM vectors').fetchone()[0]-before
    review['library_tokens'] = count('\n'.join(labels))
    if review['library_tokens']>BUDGET:
        groups = skills.libraries()
        if len(set(groups.values()))>1:
            review['libraries'] = groups
    # Publish one snapshot. A concurrent chat can keep using the previous one.
    db.execute('BEGIN IMMEDIATE')
    try:
        if progress(db)!=cursor or inventory()!=files:
            raise RuntimeError('Conversation or files changed during review. No plan published.')
        agent.log('maintenance',**review)
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return dict(status='Reviewed',through=through,turns=turns,indexed=review['indexed'],
                failures=failures,budget=BUDGET,library_tokens=review['library_tokens'],styles=review['styles'],
                splits=[k for k,v in plans.items() if 'split' in v],
                shortcuts=[k for k,v in plans.items() if 'shortcut' in v],
                libraries=sorted(set(review.get('libraries',{}).values())),issues=issues)


if __name__=='__main__':
    with (DATA/'.maintenance.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(maintain(),ensure_ascii=False,indent=2))
