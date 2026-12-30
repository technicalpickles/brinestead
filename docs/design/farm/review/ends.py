#!/usr/bin/env python3
"""Welcome and ending, three versions each, on stills of the real farm. Writes ../11-welcome-ending.html.
Takes its own stills from 09-farm.html, so run farm/build.py first."""
import base64, glob, html, io, os, pathlib, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

D = pathlib.Path(__file__).resolve().parent.parent
shell = sorted(glob.glob(os.path.expanduser('~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell')))[-1]
tmp = pathlib.Path(tempfile.mkdtemp())
farm = (D / '09-farm.html').read_text()


def sub(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


# The farm with nothing built on it but the forge.
lots = sub(farm, "run:['almanac','brent','github',...st.run]", "run:['github']")
lots = sub(lots, "if(b.trip.who!='code'||st.trip==null)parked(c,P,t);", '')
lots = sub(lots, "if(st.run.includes('farmhand')&&!(T.who=='timer'&&st.trip!=null))jarRide(c,...P.cart,t,1);", '')
lots = lots.replace('</style>', '#tags{display:none}</style>', 1)
(tmp / 'lots.html').write_text(lots)
SHOTS = {'today': (D / '09-farm.html', '8', '7.1'), 'night': (D / '09-farm.html', '4', '6.6'), 'lots': (tmp / 'lots.html', '8', '0')}


def still(name):
    page, beat, at = SHOTS[name]
    out = tmp / f'{name}.png'
    subprocess.run([shell, '--headless', '--no-sandbox', '--hide-scrollbars', '--virtual-time-budget=2500', '--window-size=500,900',
                    f'--screenshot={out}', f'file://{page}?b={beat}&s={at}'], check=True, capture_output=True)
    buf = io.BytesIO()
    Image.open(out).convert('RGB').crop((0, 41, 500, 575)).quantize(128).save(buf, 'PNG', optimize=True)
    return name, 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()


with ThreadPoolExecutor() as pool:
    PIC = dict(pool.map(still, SHOTS))

ISSUE = 'Tell me your idea'
# where, title, words, main button, other buttons, signs on the picture (left %, top %, text), lit place (left, top, width, height %)
WELCOME = [
    ('w-start', 'Straight in', 'One idea, one button. Nothing to work out first.', [
        ('today', 'Welcome to brinestead', "This is how I keep my projects moving when I'm not at my desk. Here's one real bug going through it.", 'Start the story', [], [], None)]),
    ('w-problem', 'The problem first', "You see the thing I'm trying to fix before you see the fix. Pressing Start brings the sun up.", [
        ('night', "I work in bursts. Then I'm gone.", "Things break while I'm away, and I used to find out late. So I built a place that notices, and gets started without me.", 'See one real bug', [], [], None)]),
    ('w-open', 'The farm is already open', 'Claude\'s pick. Tapping around does the job of "Show me around", so we never have to build that. Start rewinds to Nov 10.', [
        ('today', 'Welcome to brinestead', "I work in bursts, and this keeps things moving in between. It's my real setup, as it is today. Tap anything to see what it is.", 'See one real bug go through it', [], [], None),
        ('today', 'almanac', 'Watches things I care about, like errors and security alerts, and writes down what needs attention. Plain code. It never calls a model.', 'See one real bug go through it', ['Close'], [], (0, 16, 34, 31))]),
]
ENDING = [
    ('e-yours', 'Now picture yours', 'The farm empties out, and each lot asks you something. Nothing to fill in.', [
        ('lots', 'What would yours look like?', "I'd start with one thing that notices. That's almanac's whole job here.", ISSUE, ['How it works', 'Watch again'],
         [(24, 29, 'What breaks before you notice?'), (73, 29, 'Where would you write it down?'), (27, 54, "What's worth an agent's time?"), (74, 54, 'What do you keep for yourself?')], None)]),
    ('e-mine', "What I haven't figured out", 'Back on my farm, with two signs up. Both are real, and still open.', [
        ('today', 'Got ideas for mine?', "These two are still open. If you've solved one, I want to hear about it.", ISSUE, ['How it works', 'Watch again'],
         [(35, 34, "How can Claude prove a fix works, so I don't have to check?"), (66, 78, 'How do I tell which projects are still in use?')], None)]),
    ('e-both', 'One of each', 'Claude\'s pick. One question for you, one from me, and the farm stays open behind it.', [
        ('today', "That's one bug, start to finish", "What breaks at your place that you only find out about later? That's where I'd start.\n\nAnd one I'm stuck on: how can Claude prove a fix works, so I don't have to check every one?", ISSUE, ['How it works', 'Watch again'], [], None)]),
]
PLACES = [
    ('almanac', 'Watches things I care about, like errors and security alerts, and writes down what needs attention. Plain code. It never calls a model.'),
    ('the forge', 'GitHub. Issues and pull requests sit here, and it\'s where almanac and farmhand meet. One leaves an issue, the other finds it.'),
    ('farmhand', "Claude on a timer. It looks into issues while I'm away, and it only leaves comments. It's packing to move in with mill, but it's still open."),
    ('mill', "The new one. It takes a task through set steps and opens a pull request. Merging is still up to me."),
    ('skift', 'My backlog. Tasks wait here until I pick one up, or an agent does.'),
    ('Brent', "My bot. It's the one that broke."),
    ('my house', "Where my own Claude sessions run. Lit means I'm working in them, at my desk or from my phone. Dark means I'm away."),
]
esc = html.escape


def frame(f):
    pic, title, words, go, more, signs, lit = f
    s = ''.join(f'<span class="sign" style="left:{x}%;top:{y}%">{esc(t)}</span>' for x, y, t in signs)
    if lit:
        s += '<span class="lit" style="left:{}%;top:{}%;width:{}%;height:{}%"></span>'.format(*lit)
    body = ''.join(f'<p>{esc(p)}</p>' for p in words.split('\n\n'))
    small = f'<div class="more">{"".join(f"<span>{esc(m)}</span>" for m in more)}</div>' if more else ''
    return f'<div class="phone"><div class="pic"><img src="{PIC[pic]}" alt="The farm">{s}</div><div class="box"><b>{esc(title)}</b>{body}<span class="go">{esc(go)}</span>{small}</div></div>'


def options(name, group):
    out = ''
    for key, title, why, frames in group:
        out += (f'<article class="{"two" if len(frames) > 1 else ""}"><h3>{esc(title)}</h3><p class="why">{esc(why)}</p><div class="frames">{"".join(map(frame, frames))}</div>'
                f'<button class="pick" id="{key}" data-g="{name}" data-t="{esc(title)}" aria-pressed="false">Pick this one</button>'
                f'<input type="text" id="n-{key}" data-t="{esc(title)}" aria-label="Anything to change in {esc(title)}?" placeholder="Anything to change?"></article>')
    return out


CSS = '''*{box-sizing:border-box;min-width:0}body{margin:0;background:#14111f;color:#dfe3e6;font:17px/1.45 system-ui,sans-serif;color-scheme:dark}
main{max-width:1240px;margin:0 auto;padding:16px 16px 60px}h1,h2,h3,b,button,.go,.more span,.sign{font-family:VT323,monospace;font-weight:400}
h1{font-size:36px;line-height:1;color:#00e0a4;margin:0 0 6px}h2{font-size:30px;line-height:1;color:#ffcf4d;margin:40px 0 4px}h3{font-size:25px;line-height:1.1;margin:0}p{margin:4px 0;max-width:68ch}.why{color:#c9b8ff}
.note{background:#ffcf4d;color:#14111f;padding:10px 14px}.set{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:26px 20px;margin-top:14px}
article{display:flex;flex-direction:column;gap:8px}.why{flex:0 0 auto}.frames{display:flex;gap:12px;align-items:flex-start;margin-top:auto}.phone{flex:1 1 0;border:2px solid #5a4a8c;background:#1b1730}
.pic{position:relative;overflow:hidden}.pic img{display:block;width:100%;image-rendering:pixelated}.box{padding:10px 12px 12px;border-top:2px solid #2f2848}.box b{font-size:26px;line-height:1;color:#ffcf4d}.box p{font-size:16px;margin:6px 0}
.go{display:block;background:#00e0a4;color:#14111f;text-align:center;font-size:25px;line-height:1.05;padding:13px 8px;margin-top:10px}.more{display:flex;gap:8px;margin-top:8px}.more span{flex:1;text-align:center;border:2px solid #5a4a8c;background:#241d3c;font-size:20px;line-height:1.05;padding:8px 4px}
.sign{position:absolute;transform:translate(-50%,-50%);width:44%;background:#fff;color:#14111f;border:2px solid #14111f;font-size:clamp(15px,1.5vw,18px);line-height:1;padding:5px 6px;text-align:center}.lit{position:absolute;border:3px solid #ffcf4d;box-shadow:0 0 0 999px #14111f99}
button{min-height:48px;font-size:22px;color:#dfe3e6;background:#241d3c;border:2px solid #5a4a8c;cursor:pointer;width:100%}button[aria-pressed=true]{background:#ffcf4d;border-color:#ffcf4d;color:#14111f}button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #fff}
input,textarea{width:100%;font:16px/1.4 system-ui,sans-serif;color:#dfe3e6;background:#1b1730;border:2px solid #5a4a8c;padding:10px}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:14px 24px;margin:14px 0}dt{font:25px/1 VT323,monospace;color:#00e0a4}dd{margin:3px 0 0}#copy{background:#00e0a4;border-color:#00e0a4;color:#14111f;margin-top:10px}
@media(min-width:900px){.two{grid-column:1/-1;order:3}.two .frames{max-width:640px}.two .pick,.two input{max-width:640px}}
@media(max-width:899px){.sign{font-size:15px}.two .frames{flex-direction:column}}'''
JS = '''{const $=q=>[...document.querySelectorAll(q)],K='farm-ends-1',out=document.getElementById('out');let v={};try{v=JSON.parse(localStorage.getItem(K))||{}}catch{}
const show=()=>{$('.pick').forEach(b=>{const on=v[b.dataset.g]==b.id;b.setAttribute('aria-pressed',on);b.textContent=on?'Picked':'Pick this one'});
 const l=['Welcome','Ending'].filter(g=>v[g]).map(g=>g+': '+document.getElementById(v[g]).dataset.t);$('input').forEach(n=>{if(n.value.trim())l.push('Note on '+n.dataset.t+': '+n.value.trim())});out.value=l.length?'Farm welcome and ending:\\n'+l.join('\\n'):'';try{localStorage.setItem(K,JSON.stringify(v))}catch{}};
$('input').forEach(n=>{n.value=v[n.id]||'';n.oninput=()=>{v[n.id]=n.value;show()}});$('.pick').forEach(b=>b.onclick=()=>{const g=b.dataset.g;v[g]=v[g]==b.id?'':b.id;show()});
document.getElementById('copy').onclick=async e=>{const b=e.target;try{await navigator.clipboard.writeText(out.value);b.textContent='Copied'}catch{out.focus();out.select();b.textContent='Selected, copy it from the box'}setTimeout(()=>b.textContent='Copy my picks',2000)};show()}'''
places = ''.join(f'<div><dt>{esc(n)}</dt><dd>{esc(t)}</dd></div>' for n, t in PLACES)
(D / '11-welcome-ending.html').write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Farm welcome and ending</title>
<meta name="claude:search" content="Three ways to open and three ways to close a pixel-art farm story, shown as phone screens side by side, plus the words that appear when a building is tapped. Pick one of each, add notes, and copy the picks out as text.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=VT323&display=swap">
<style>{CSS}</style></head><body><main>
<h1>Welcome and ending</h1>
<p class="note"><strong>Look at:</strong> which welcome, which ending, and the words. The art and the story in the middle are settled on Cast and Story. These are stills, so the buttons inside the pictures don't do anything yet.</p>
<h2>Welcome</h2><p>What someone sees before they press anything.</p><div class="set">{options('Welcome', WELCOME)}</div>
<h2>Ending</h2><p>What they see after "Today".</p><div class="set">{options('Ending', ENDING)}</div>
<h2>When you tap a place</h2><p>Works any time: before, during and after the story. Do these sound like you?</p><dl>{places}</dl>
<h2>Your picks</h2><textarea id="out" rows="6" readonly aria-label="Your picks as text"></textarea><button id="copy">Copy my picks</button>
</main><script>{JS}</script></body></html>
''')
print('wrote 11-welcome-ending.html')
