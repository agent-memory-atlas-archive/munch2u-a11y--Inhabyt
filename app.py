"""Both the terminal and the desktop submit to the same Agent.ask."""
import argparse
import queue
import sys
import threading
from pathlib import Path

from agent import Agent, Stopped
from identity import BASE_VOICE, PERSONAS, PROFILE, VOICES, audio_nodes, profile, save
import voice


def respond(agent, question, aloud, display):
    try:
        answer = agent.ask(question,spoken=aloud)
        display(profile['name'],answer)
        if aloud:
            agent.status('Speaking')
            frames = voice.speak(answer,agent.stop)
            agent.log('speech',frames=frames,interrupted=agent.stop.is_set())
    except Exception as exc:
        agent.log('interrupted',reason=str(exc))
        display('Stopped' if isinstance(exc,Stopped) else 'Error',str(exc))
        if isinstance(exc,Stopped) and aloud and not agent.stop.is_set():
            voice.speak(str(exc),agent.stop)


def terminal(args):
    def status(s):
        print(s,file=sys.stderr,flush=True)
    def submit(q):
        if args.listen or args.audio:
            print('You:',q,flush=True)
        respond(agent,q,args.speak or args.listen,lambda name,text: print(f'{name}: {text}',flush=True))
    agent = Agent(status)
    try:
        if args.listen:
            enabled = threading.Event()
            enabled.set()
            voice.listen(enabled,threading.Event(),submit,status)
        elif args.audio:
            q = voice.transcribe(args.audio)
            if not q:
                raise ValueError('No speech recognized')
            submit(q)
        elif args.question:
            submit(args.question)
        else:
            while True:
                q = input('You: ').strip()
                if q:
                    submit(q)
    except (EOFError,KeyboardInterrupt):
        agent.stop.set()


def desktop():
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk, GLib, Pango
    import launcher as ui
    ui.style('inhabyt')
    idle = GLib.idle_add
    window = Gtk.Window()
    window.set_default_size(720,650)
    window.set_position(Gtk.WindowPosition.CENTER)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16,margin=20)
    window.add(box)
    top = Gtk.Box(spacing=10)
    box.pack_start(top,False,False,0)
    top.add(ui.logo(52))
    heading = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,valign=Gtk.Align.CENTER)
    title = ui.label('','title')
    heading.add(title)
    heading.add(ui.label('Inhabyt','eyebrow'))
    top.pack_start(heading,True,True,0)
    settings = Gtk.Button(label='Profile',valign=Gtk.Align.CENTER)
    top.add(settings)
    aloud = Gtk.CheckButton(label='Speak')
    aloud.set_active(profile.get('speak',True))
    aloud.connect('toggled',lambda w: save(speak=w.get_active()))
    wake = Gtk.ToggleButton(valign=Gtk.Align.CENTER)
    top.pack_start(aloud,False,False,0)
    top.pack_start(wake,False,False,0)
    pages = Gtk.Stack()
    pages.get_style_context().add_class('panel')
    box.pack_start(pages,True,True,0)
    welcome = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=13,
                      halign=Gtk.Align.CENTER,valign=Gtk.Align.CENTER)
    welcome.add(ui.logo(96))
    greeting = ui.label('','title')
    greeting.set_xalign(.5)
    welcome.add(greeting)
    hint = ui.label('')
    hint.set_xalign(.5)
    welcome.add(hint)
    example = Gtk.Button(label='Try a sound check')
    example.set_halign(Gtk.Align.CENTER)
    welcome.add(example)
    pages.add(welcome)
    scroll = Gtk.ScrolledWindow(margin=6)
    pages.add(scroll)
    chat = Gtk.TextView(editable=False,cursor_visible=False,wrap_mode=Gtk.WrapMode.WORD_CHAR,
                        left_margin=16,right_margin=16,top_margin=14,bottom_margin=14,pixels_below_lines=4)
    scroll.add(chat)
    buf = chat.get_buffer()
    bold = buf.create_tag('label',weight=Pango.Weight.BOLD,foreground='#83ecd3')
    author = buf.create_tag('author',weight=Pango.Weight.BOLD,foreground='#ffdb99')
    muted = buf.create_tag('detail',scale=.9,foreground='#a4bcca',style=Pango.Style.ITALIC)
    activity = Gtk.Box(spacing=6)
    lamp = ui.light('active')
    activity.add(lamp)
    status = ui.label('Getting ready…')
    status.set_ellipsize(Pango.EllipsizeMode.END)
    activity.pack_start(status,True,True,0)
    box.add(activity)
    bottom = Gtk.Box(spacing=8)
    box.pack_start(bottom,False,False,0)
    entry = Gtk.Entry()
    bottom.pack_start(entry,True,True,0)
    talk,send,stop = [Gtk.Button(label=s) for s in ('Talk','Send','Stop')]
    send.get_style_context().add_class('primary')
    for button in (talk,send,stop):
        bottom.pack_start(button,False,False,0)
    tasks = queue.Queue()
    busy = threading.Event()
    mic = threading.Event()
    agent_ready = threading.Event()

    def update_name():
        name = profile['name']
        window.set_title(name+' · Inhabyt')
        title.set_text(name)
        greeting.set_text(f"Hi, I’m {name}.")
        hint.set_text(f'Say “Hey {name}” or type a request below.' if wake.get_active()
                      else 'Type a request below, or choose Talk to use your microphone.')
        wake.set_label('Hey '+name)
        entry.set_placeholder_text('Ask '+name+'…')

    def edit_profile(_, first_run=False):
        busy.set()
        dialog = Gtk.Dialog(title='Set up your Inhabyt Agent' if first_run else 'Profile',
                            transient_for=None if first_run else window,modal=True,border_width=18)
        dialog.set_position(Gtk.WindowPosition.CENTER_ON_PARENT if not first_run else Gtk.WindowPosition.CENTER)
        dialog.add_button('Cancel',Gtk.ResponseType.CANCEL)
        accept = dialog.add_button('Hatch' if first_run else 'Save',Gtk.ResponseType.OK)
        accept.get_style_context().add_class('primary')
        content = dialog.get_content_area()
        content.set_spacing(18)
        content.add(ui.header('Welcome to Inhabyt' if first_run else 'Your profile',
                              'Let’s introduce your new Agent to its home.'))
        grid = Gtk.Grid(row_spacing=12,column_spacing=20,margin_bottom=8)
        content.add(grid)
        name = Gtk.Entry(text='' if first_run else profile['name'],placeholder_text='Choose a name')
        name.connect('changed',lambda field: accept.set_sensitive(bool(field.get_text().strip())))
        accept.set_sensitive(bool(name.get_text().strip()))
        user = Gtk.Entry(text=profile['user'],placeholder_text='Optional')
        persona = Gtk.ComboBoxText()
        for key in PERSONAS:
            persona.append(key,key)
        persona.set_active_id(profile['persona'])
        voices = Gtk.ComboBoxText()
        for path in dict.fromkeys((BASE_VOICE,*sorted(VOICES.glob('*.onnx')),Path(profile['voice']))):
            if path.is_file() and path.with_suffix('.onnx.json').is_file():
                voices.append(str(path),path.stem)
        if not voices.set_active_id(profile['voice']):
            voices.set_active(0)
        microphones = Gtk.ComboBoxText()
        microphones.append('default','System default')
        for node,label in audio_nodes()[0].items():
            microphones.append(node,label)
        if not microphones.set_active_id(profile['mic']):
            microphones.set_active(0)
        for row,(label,field) in enumerate([('Name and wake word',name),('Your name',user),
                                             ('Starting personality',persona),('Voice',voices),
                                             ('Microphone',microphones)],start=1):
            field.set_hexpand(True)
            grid.attach(ui.label(label),0,row,1,1)
            grid.attach(field,1,row,1,1)
        if first_run:
            content.add(ui.label('I’ll learn which apps and devices are here and create my first shortcuts.\n'
                                 'If there’s a microphone, I’ll listen for my name. Use the wake button to pause listening.'))
        dialog.show_all()
        old_mic = profile['mic']
        try:
            if dialog.run()==Gtk.ResponseType.OK:
                save(name=name.get_text().strip() or profile['name'],user=user.get_text().strip(),
                     mic=microphones.get_active_id() if microphones.get_active() else '',
                     persona=persona.get_active_id(),voice=voices.get_active_id() or profile['voice'])
                update_name()
                return True
        finally:
            dialog.destroy()
            busy.clear()
            if wake.get_active() and profile['mic']!=old_mic:
                listen(True)

    def show(name,text):
        pages.set_visible_child(scroll)
        if name:
            buf.insert_with_tags(buf.get_end_iter(),name+'\n',author if name=='You' else bold)
            buf.insert(buf.get_end_iter(),text+'\n\n')
        else:
            buf.insert_with_tags(buf.get_end_iter(),text+'\n',muted)
        chat.scroll_to_mark(buf.get_insert(),0,False,0,0)
    def display(name,text):
        idle(show,name,text)
    def set_status(text):
        status.set_text(text)
        status.set_tooltip_text(text)
        if text.startswith(('Setup failed','Could not','Error')):
            ui.set_light(lamp,'error')
        elif text.startswith(('Waiting for ','Listening')):
            ui.set_light(lamp,'on')
        else:
            ui.set_light(lamp,'' if text=='Ready' else 'active')
    def progress(text):
        idle(set_status,text)
        if agent_ready.is_set() and text.startswith(('Using ','Saved ','Learned ','Edit ·')):
            display('',text)
    def controls(ready):
        for w in (send,talk,settings,example):
            w.set_sensitive(ready)
        stop.set_sensitive(not ready or mic.is_set())
        if ready:
            set_status('Ready')
            entry.grab_focus()
            busy.clear()
    def worker():
        nonlocal agent
        try:
            agent = Agent(progress)
        except Exception as exc:
            progress(f'Setup failed: {exc}')
            return
        agent_ready.set()
        idle(ready)
        cursor = 0
        while True:
            # Show terminal and voice turns in the same scrollback. Our own
            # turn is already on screen, including its live tool activity.
            for turn,user,answer in agent.db.execute(
                    'SELECT id,question,answer FROM conversation WHERE id>? ORDER BY id',(cursor,)):
                cursor = turn
                if turn != agent.last_turn:
                    display('You',user)
                    display(profile['name'],answer)
            try:
                q,say = tasks.get(timeout=1)
            except queue.Empty:
                continue
            display('You',q)
            respond(agent,q,say,display)
            idle(controls,True)
    def enqueue(q,say):
        if busy.is_set():
            return
        busy.set()
        controls(False)
        tasks.put((q,say))
    def send_text(*_):
        q = entry.get_text().strip()
        if q and not busy.is_set():
            entry.set_text('')
            enqueue(q,aloud.get_active())
    def listen(continuous):
        nonlocal mic
        mic.clear()
        mic = threading.Event()
        current = mic
        current.set()
        stop.set_sensitive(True)
        def spoken(q):
            queued = threading.Event()
            def push():
                if current.is_set():
                    enqueue(q,True)
                queued.set()
            idle(push)
            queued.wait()
        def run():
            try:
                voice.listen(current,busy,spoken,progress,continuous)
            except Exception as exc:
                display('Microphone',str(exc))
            finally:
                if current is mic:
                    current.clear()
                    idle(wake.set_active,False)
                    if not busy.is_set():
                        progress('Ready')
        threading.Thread(target=run,daemon=True).start()
    def cancel(*_):
        mic.clear()
        wake.set_active(False)
        if agent_ready.is_set():
            agent.stop.set()
        set_status('Stopping…' if busy.is_set() else 'Ready')
    agent = None
    update_name()
    settings.connect('clicked',edit_profile)
    entry.connect('activate',send_text)
    send.connect('clicked',send_text)
    example.connect('clicked',lambda *_: enqueue('Can you give me a sound check?',aloud.get_active()))
    stop.connect('clicked',cancel)
    talk.connect('clicked',lambda *_: listen(False))
    def toggle_wake(button):
        update_name()
        if button.get_active():
            listen(True)
        else:
            mic.clear()
            if not busy.is_set():
                set_status('Ready')
    wake.connect('toggled',toggle_wake)
    window.connect('destroy',lambda *_: (cancel(),Gtk.main_quit()))
    def ready():
        controls(True)
        wake.set_sensitive(True)
        wake.set_active(bool(agent.pc['inputs']))

    busy.set()
    controls(False)
    wake.set_sensitive(False)
    if not PROFILE.exists() and not edit_profile(None,first_run=True):
        return
    window.show_all()
    busy.set()
    threading.Thread(target=worker,daemon=True).start()
    entry.grab_focus()
    Gtk.main()


if __name__ == '__main__':
    p = argparse.ArgumentParser(prog='inhabyt')
    # Accept existing service launch commands without creating another chat.
    p.add_argument('--branch',help=argparse.SUPPRESS)
    p.add_argument('--speak',action='store_true')
    p.add_argument('--listen',action='store_true')
    p.add_argument('--audio',metavar='FILE')
    p.add_argument('--chat',action='store_true',help='Interactive terminal')
    p.add_argument('question',nargs='?')
    p.add_argument('--connect-gmail',action='store_true')
    args = p.parse_args()
    if args.connect_gmail:
        from services import connect_gmail
        connect_gmail()
        sys.exit()
    if args.question or args.listen or args.audio or args.chat:
        terminal(args)
    else:
        desktop()
