"""The setup window runs on system GTK before Inhabyt's Python environment exists."""
import os
from pathlib import Path
import re
import signal
import subprocess
import threading

import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

ROOT = Path(__file__).resolve().parent
ICON = str(ROOT/'inhabyt.svg')


def style(program):
    GLib.set_prgname(program)
    Gdk.set_program_class(program)
    Gtk.Window.set_default_icon_from_file(ICON)
    css = Gtk.CssProvider()
    css.load_from_path(str(ROOT/'inhabyt.css'))
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def label(text, kind='detail'):
    widget = Gtk.Label(label=text,xalign=0)
    widget.get_style_context().add_class(kind)
    return widget


def logo(size):
    return Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(ICON,size,size,True))


def light(state=''):
    dot = Gtk.Box(valign=Gtk.Align.CENTER,halign=Gtk.Align.CENTER,margin=7)
    dot.get_style_context().add_class('light')
    set_light(dot,state)
    return dot


def set_light(dot,state):
    ctx = dot.get_style_context()
    for name in ('on','active','error'):
        if state==name:
            ctx.add_class(name)
        else:
            ctx.remove_class(name)


def header(title,subtitle):
    row = Gtk.Box(spacing=16)
    row.add(logo(72))
    captions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4,valign=Gtk.Align.CENTER)
    captions.add(label('INHABYT   /   LOCAL AGENT','eyebrow'))
    captions.add(label(title,'title'))
    captions.add(label(subtitle))
    row.add(captions)
    return row


def wizard():
    style('inhabyt-setup')
    window = Gtk.Window(title='Inhabyt Setup',border_width=26)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_default_size(540,-1)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=18)
    window.add(layout)
    installed = (ROOT/'.venv/ready').exists() and (ROOT/'.venv/bin/python').exists()
    layout.add(header('Welcome back' if installed else 'Set up Inhabyt',
                      'Refresh the installation or open your Agent.' if installed else
                      'Lives locally. Learns naturally.'))
    panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    panel.get_style_context().add_class('panel')
    layout.add(panel)
    dots = []
    for title,detail in [
        ('This computer','Check the desktop, audio tools and Ollama'),
        ('App and browser','Python environment and Chromium'),
        ('Voice and hearing','Piper speech and Whisper recognition'),
        ('Local models','Conversation, vision and memory'),
        ('Shortcuts','Inhabyt and Inhabyt Setup in Applications')]:
        if dots:
            panel.add(Gtk.Separator())
        row = Gtk.Box(spacing=10,margin=12)
        dot = light()
        dots.append(dot)
        row.add(dot)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
        words.add(label(title,'section'))
        words.add(label(detail))
        row.add(words)
        panel.add(row)
    desktop = Gtk.CheckButton(label='Add Inhabyt and Inhabyt Setup to my desktop')
    desktop.set_active(True)
    layout.add(desktop)
    status = label('Your profile and learned skills will stay in place.' if installed else
                   'Setup downloads the local models, voice and browser. Existing models are reused.')
    status.set_line_wrap(True)
    status.set_max_width_chars(60)
    status.set_selectable(True)
    layout.add(status)
    help_box = Gtk.Expander(label='Setup help')
    help_text = label('Ubuntu needs GTK 3, PipeWire and WirePlumber. Install uv and\n'
                      'Ollama, then start Ollama. A GPU is optional and can speed up replies.\n'
                      'If setup stops, fix the item shown above and try again.')
    help_text.set_margin_top(10)
    help_box.add(help_text)
    layout.add(help_box)
    buttons = Gtk.Box(spacing=10)
    layout.add(buttons)
    guide = Gtk.Button(label='Open guide')
    guide.connect('clicked',lambda *_: Gtk.show_uri_on_window(window,(ROOT/'README.md').as_uri(),0))
    buttons.add(guide)
    action = Gtk.Button(label='Refresh installation' if installed else 'Install Inhabyt')
    launch = Gtk.Button(label='Open Inhabyt')
    launch.connect('clicked',lambda *_: os.execl(str(ROOT/'inhabyt'),'inhabyt'))
    (launch if installed else action).get_style_context().add_class('primary')
    buttons.pack_end(launch,False,False,0)
    buttons.pack_end(action,False,False,0)
    process = None
    stage = -1

    def update(line):
        nonlocal stage
        if line.startswith('==> '):
            stage += 1
            for i,dot in enumerate(dots):
                set_light(dot,'on' if i<stage else 'active' if i==stage else '')
            status.set_text(line[4:]+'…')
        elif '%' in line and stage==3:
            status.set_text(line)

    def finished(error):
        nonlocal process
        process = None
        if error:
            set_light(dots[max(0,stage)],'error')
            status.set_text(error)
            help_box.set_expanded(True)
            desktop.set_sensitive(True)
            action.set_label('Try again')
            action.set_sensitive(True)
            launch.set_visible(installed)
        else:
            for dot in dots:
                set_light(dot,'on')
            status.set_text('Everything is installed. Open Inhabyt when you’re ready.')
            action.hide()
            desktop.hide()
            launch.get_style_context().add_class('primary')
            launch.show()
            launch.grab_focus()

    def watch(child):
        last = ''
        for raw in child.stdout:
            line = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',raw).strip()
            if line:
                last = line
                GLib.idle_add(update,line)
        GLib.idle_add(finished,(last or 'Setup stopped.') if child.wait() else '')

    def install(*_):
        nonlocal process,stage
        stage = -1
        args = [str(ROOT/'setup')]
        if desktop.get_active():
            args.append('--desktop')
        try:
            process = subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                       text=True,errors='replace',start_new_session=True)
        except OSError as exc:
            finished(str(exc))
            return
        launch.hide()
        action.set_label('Installing…')
        action.set_sensitive(False)
        desktop.set_sensitive(False)
        threading.Thread(target=watch,args=(process,),daemon=True).start()

    def close(*_):
        if process and process.poll() is None:
            os.killpg(process.pid,signal.SIGTERM)
        Gtk.main_quit()

    action.connect('clicked',install)
    window.connect('destroy',close)
    window.show_all()
    launch.set_visible(installed)
    (launch if installed else action).grab_focus()
    Gtk.main()


if __name__=='__main__':
    wizard()
