#!/usr/bin/env python3
"""Build the NOW SPINNING music discovery log.

Reads:   site/data/<date>/edition.json  (editorial: sources, blurbs, tags)
         site/data/<date>/tracks.json   (Spotify API fetch, incl. artist URLs)
         site/data/artists.json         (verified bandcamp/website links)
Writes:  site/out/index.html            (blog front — hero w/ themes, archive)
         site/out/explore/index.html    (EXPLORE: genre + artist database)
         site/out/<date>/index.html     (one page per edition — stable design)

Aesthetic (2026-10-07, "the listening room"): a paper page you read like a
magazine feature, with the crates as dark wooden bands you flip through.
Design spec: docs/superpowers/specs/2026-10-07-site-redesign-design.md.
Every run re-renders every edition, so a design change reaches the archive.
"""
import json, html, os, re, shutil, sys, time
from pathlib import Path

BASE = Path(__file__).resolve().parent

if "PD_SITE_DIR" in os.environ:
    STATE_DIR = Path(os.environ["PD_SITE_DIR"]).resolve()
elif "PD_HOME" in os.environ:
    STATE_DIR = Path(os.environ["PD_HOME"]).resolve() / "site"
else:
    STATE_DIR = BASE

DATA = STATE_DIR / "data"
OUT = STATE_DIR / "out"

SITE_NAME = "Now Spinning"
TAGLINE = "A weekly crate of new prog, fusion and the fringes, dug out of the week’s music writing."


def ensure_output_dir(path):
    """Replace an inaccessible root-owned edition output with a user copy."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not hasattr(os, "getuid"):  # Windows dev box: no uid semantics, nothing to repair
        path.mkdir(parents=True, exist_ok=True)
        return
    uid = os.getuid()
    needs_repair = not path.exists() or path.stat().st_uid != uid or not os.access(path, os.W_OK)
    if not needs_repair:
        for child in path.rglob("*"):
            if child.lstat().st_uid != uid or (child.is_file() and not os.access(child, os.W_OK)):
                needs_repair = True
                break
    if not path.exists():
        path.mkdir(mode=0o775)
        return
    if not needs_repair:
        return
    stamp = time.time_ns()
    staged = path.parent / f".{path.name}.repair-{stamp}"
    backup = path.parent / f".{path.name}.root-owned-backup-{stamp}"
    shutil.copytree(path, staged, copy_function=shutil.copy2)
    try:
        os.rename(path, backup)
        os.rename(staged, path)
    except Exception:
        if backup.exists() and not path.exists():
            os.rename(backup, path)
        if staged.exists():
            shutil.rmtree(staged, ignore_errors=True)
        raise
    print(f"BUILD_RECOVERY: replaced inaccessible {path}; preserved {backup}", file=sys.stderr)

# ---- taxonomy: fine tag -> shelf. Shelves are stable; tags accumulate. ----
SHELVES = [
    ("prog-metal",  "Prog Metal",          ["prog-metal", "djent", "symphonic-metal", "avant-metal",
                                            "dissonant-death", "tech-death", "prog-death", "modern-metal"]),
    ("prog-rock",   "Prog Rock",           ["modern prog", "neo-prog", "art-rock", "psych-prog", "symphonic",
                                            "symphonic-prog", "rock-opera", "crossover-prog", "chamber-prog",
                                            "avant-prog", "space-rock", "krautrock"]),
    ("post-psych",  "Post-Rock & Psych",   ["post-rock", "post-metal", "doom-psych", "psych", "stoner-rock",
                                            "atmospheric-sludge", "atmo-sludge"]),
    ("jazz-fusion", "Jazz Fusion",         ["jazz-fusion", "jazztronica", "avant-jazz", "nu-jazz", "fusion",
                                            "avant-fusion", "prog-jazz"]),
    ("jazz",        "Jazz",                ["modern jazz", "free-jazz", "jazz-punk", "ambient-jazz",
                                            "chamber-jazz", "dark-jazz", "noir-jazz", "spiritual-jazz"]),
    ("zeuhl-cant",  "Zeuhl & Canterbury",  ["zeuhl", "canterbury", "rock-in-opposition", "rio"]),
    ("fringe",      "The Fringes",         []),  # fallback: math-rock, hyperpop-prog, vgm, experiments
]
SHELF_OF = {}
for key, _label, tags in SHELVES:
    for t in tags:
        SHELF_OF[t] = key
SHELF_LABEL = {k: l for k, l, _ in SHELVES}

def esc(s): return html.escape(str(s)) if s is not None else ""

def dur(ms):
    if not ms: return ""
    s = ms // 1000
    return f"{s//60}:{s%60:02d}"

def year(rd): return (rd or "")[:4]

def shelf_for(tag):
    return SHELF_OF.get((tag or "").strip().lower(), "fringe")

# ---- design: "the listening room" (2026-10-07) --------------------------------
# A paper page you read like a magazine feature, with the crates as dark wooden
# bands you flip through. Tokens live on :root; the after-hours variant is one
# (body), Permanent Marker (divider cards and grease pencil only).
#
# RENDERED TEXT IS AN API. tools/music_tools.py:_parse_edition() and
# tools/site_extras.py:inject() read the built page's text. Keep these exact:
#   "№ NN · date" kicker · facts "· YYYY · M:SS · tag" joined "&nbsp;·&nbsp;" ·
#   "✂ source" · "▶ Play on Spotify" · "N TRACKS" on its own line after the shelf
#   label · the intro line ending "— ed." · "★ SPOTLIGHT" · "BANDS IN THIS
#   EDITION" · <title>… YYYY-MM-DD · scene — Now Spinning</title>.
# site/qa.py also needs one class="sleeve" per class="modal-back", data-tid,
# class="stats-row" between </header> and <nav>, class="hero", and the mode
# markers tree / scene-notes / moment-timeline / microgenre-essay.

CSS = """
:root{
  --paper:#161210; --paper-2:#1d1814; --paper-3:#28211b;
  --card:#f1e8d4; --card-2:#e4dac3;
  --kraft:#c9a062; --kraft-2:#a67d44;
  --wood:#6a4a2b; --wood-2:#45301b; --wood-3:#2e2014;
  --vinyl:#0e0b09; --vinyl-2:#1a1512;
  --ink:#efe6d4; --ink-2:#b9ac98; --ink-3:#8a7d6c; --rule:rgba(239,230,212,.14);
  --sticker:#ff6b1a; --sticker-2:#ff4fa3; --accent-ink:#1a0f05; --sticker-ink:#1a0f05;
  --marker:#1d3f7c; --marker-light:#8fb0ec;
  --spotify:#1db954;
  --tape:rgba(255,236,170,.38);
  --shadow:0 1px 2px rgba(0,0,0,.5), 0 18px 34px -12px rgba(0,0,0,.7);
  --display:'Bricolage Grotesque',system-ui,sans-serif;
  --body:'Newsreader',Georgia,serif;
  --hand:'Permanent Marker',cursive;
  --measure:66ch;
  color-scheme:dark;
}
*{box-sizing:border-box; margin:0}
html{scroll-behavior:smooth; -webkit-text-size-adjust:100%; overflow-x:clip}
body{overflow-x:clip}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{
  color:var(--ink);
  background:
    radial-gradient(ellipse 70% 38% at 50% -4%, color-mix(in srgb, var(--sticker) 16%, transparent), transparent 70%),
    radial-gradient(ellipse 40% 30% at 100% 60%, color-mix(in srgb, var(--sticker-2) 8%, transparent), transparent 70%),
    var(--paper);
  font-family:var(--body); font-size:1.0625rem; line-height:1.55;
  font-optical-sizing:auto; min-height:100vh; position:relative;
  transition:background .35s, color .35s;
}
body::before{ /* paper grain */
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0; opacity:.5; mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .45 0 0 0 0 .38 0 0 0 0 .28 0 0 0 .18 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  opacity:.22; mix-blend-mode:screen;
}
a{color:inherit; text-decoration:underline; text-decoration-color:var(--kraft); text-underline-offset:.14em; text-decoration-thickness:.08em}
a:hover{text-decoration-color:var(--sticker)}
img{max-width:100%}
button{font:inherit; color:inherit}
:focus-visible{outline:3px solid var(--sticker); outline-offset:3px; border-radius:2px}
.wrap{position:relative; z-index:1; max-width:76rem; margin:0 auto; padding:0 clamp(1rem,3vw,2.4rem) 5rem}
.hand{font-family:var(--hand)}
.prose{max-width:var(--measure)}
.prose p{margin:0 0 1.05em; font-size:1.125rem; line-height:1.6}
.prose p.lead{font-size:1.35rem; line-height:1.45; font-style:italic; color:var(--ink-2)}
.deck,.standfirst{color:var(--ink-2)}
.prose p.dpara.first::first-letter, .prose p.feature-lead::first-letter{
  float:left; font-family:var(--display); font-weight:800; font-size:4.6em; line-height:.78;
  padding:.08em .12em 0 0; color:var(--sticker);
}
h1,h2,h3,h4{font-family:var(--display); font-weight:700; line-height:1.02; letter-spacing:-.015em; text-wrap:balance}

/* ---- masthead ---- */
.masthead{display:grid; grid-template-columns:1fr auto; align-items:end; gap:1rem 2rem; padding:1.6rem 0 1rem}
@media(max-width:700px){.masthead{grid-template-columns:1fr}}
.logo{display:inline-flex; align-items:baseline; gap:.5rem; text-decoration:none; color:inherit}
.logo .word{
  font-family:var(--display); font-weight:800; font-stretch:80%; font-size:clamp(2.6rem,7.5vw,5.4rem);
  line-height:.85; letter-spacing:-.04em; text-transform:lowercase;
}
.logo .word b{font-weight:800; background:linear-gradient(90deg, var(--sticker), var(--sticker-2) 55%, #ffd23f); -webkit-background-clip:text; background-clip:text; color:transparent}
.logo .badge{
  width:1.1em; height:1.1em; border-radius:50%; align-self:center; flex:0 0 auto; font-size:clamp(2rem,5.6vw,4rem);
  background:radial-gradient(circle, var(--sticker-2) 0 27%, #0a0808 28% 100%); box-shadow:0 0 0 1px rgba(255,255,255,.12), 0 6px 16px rgba(0,0,0,.6);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.08);
  position:relative; animation:turn 9s linear infinite;
}
.logo .badge::after{content:""; position:absolute; inset:0; border-radius:50%;
  background:repeating-radial-gradient(circle, transparent 0 2px, rgba(255,255,255,.045) 2px 3px)}
@media(prefers-reduced-motion:reduce){.logo .badge{animation:none}}
.masthead .strap{font-family:var(--body); font-style:italic; font-size:1.05rem; color:var(--ink-2); margin-top:.5rem; max-width:34rem}
.masthead .tools{display:flex; gap:.6rem; align-items:center; justify-self:end}
.open-sign{font-family:var(--hand); font-size:1.15rem; color:var(--marker-light); transform:rotate(-2deg); display:inline-block; text-shadow:0 0 14px color-mix(in srgb, var(--marker-light) 60%, transparent)}
.stats-row{
  display:flex; flex-wrap:wrap; gap:.4rem 2.2rem; align-items:baseline; padding:.8rem 1rem .9rem; margin:.4rem 0 .2rem;
  background:var(--card); color:#5b5044; font-family:var(--display); font-size:.95rem; box-shadow:var(--shadow);
  -webkit-mask:linear-gradient(#000,#000) top/100% calc(100% - 7px) no-repeat, radial-gradient(circle at 7px 100%, transparent 0 4px, #000 4.5px) bottom/14px 7px repeat-x;
  mask:linear-gradient(#000,#000) top/100% calc(100% - 7px) no-repeat, radial-gradient(circle at 7px 100%, transparent 0 4px, #000 4.5px) bottom/14px 7px repeat-x;
}
.stats-row .stat .n{color:#1f1a15}
.stats-row .stat .n{font-weight:800; color:#1f1a15; font-size:1.15rem; margin-right:.3rem; font-variant-numeric:tabular-nums}
.stats-row .lede{flex:1 1 100%; font-family:var(--body); font-style:italic; margin-bottom:-.2rem}
@media(min-width:900px){.stats-row .lede{flex:0 1 auto; margin-right:auto}}
nav.blogstrip{
  display:flex; gap:1.4rem; align-items:center; flex-wrap:wrap; padding:.7rem 0; margin-bottom:2rem;
  border-top:1px solid var(--rule); border-bottom:3px double var(--rule);
  font-family:var(--display); font-weight:600; font-size:1rem;
}
nav.blogstrip a{text-decoration:none; padding:.2rem 0; border-bottom:2px solid transparent}
nav.blogstrip a:hover,nav.blogstrip a.nav-active{border-bottom-color:var(--sticker)}
nav.blogstrip .right{margin-left:auto; font-family:var(--body); font-style:italic; font-weight:400; color:var(--ink-2)}

/* ---- the record (hero + edition head + modal) ---- */
.record{position:relative; width:min(100%,520px); aspect-ratio:1.42; margin:0 auto}
.record .sleeve-big{position:absolute; left:0; top:0; width:70.4%; height:100%; z-index:2; overflow:hidden; border-radius:2px; background:var(--card); box-shadow:var(--shadow)}
.record .sleeve-big img{width:100%; height:100%; object-fit:cover; display:block}
.record .sleeve-big .corner{position:absolute; inset:0; border:1px solid rgba(255,245,220,.25); box-shadow:inset 0 0 40px rgba(60,35,8,.28)}
.record .sleeve-big::after{ /* a strip of tape */
  content:""; position:absolute; top:-6px; left:38%; width:24%; height:18px; background:var(--tape);
  transform:rotate(-2deg); box-shadow:0 1px 2px rgba(0,0,0,.15);
}
.disc{
  position:absolute; z-index:1; top:4%; left:3%; width:64.8%; aspect-ratio:1; border-radius:50%;
  background:
    radial-gradient(circle at 50% 50%, var(--vinyl) 0 15.5%, transparent 15.8%),
    repeating-radial-gradient(circle at 50% 50%, #121010 0 1.4px, #1d1a1a 1.4px 3.2px);
  box-shadow:0 10px 24px rgba(0,0,0,.45);
  transform:translateX(0);
  transition:transform .9s cubic-bezier(.2,.8,.2,1);
}
.disc::after{
  content:attr(data-label); position:absolute; inset:32%; border-radius:50%;
  background:radial-gradient(circle at 38% 32%, #ff9a5c, var(--sticker) 68%);
  display:grid; place-items:center; text-align:center; padding:.5rem;
  font-family:var(--display); font-weight:800; font-size:.62rem; line-height:1.2; letter-spacing:.02em; color:var(--sticker-ink);
  text-transform:uppercase; box-shadow:inset 0 0 0 1px rgba(0,0,0,.2);
}
.disc::before{content:""; position:absolute; z-index:2; left:50%; top:50%; width:9px; height:9px; transform:translate(-50%,-50%);
  border-radius:50%; background:var(--paper); box-shadow:inset 0 1px 2px #000}
.record.out .disc{transform:translateX(50%)}
.record.out .disc.spin{animation:spin 6s linear infinite; transform:translateX(50%)}
@keyframes spin{from{transform:translateX(50%) rotate(0)} to{transform:translateX(50%) rotate(360deg)}}
@keyframes turn{to{transform:rotate(360deg)}}
.record .arm{ /* tonearm */
  position:absolute; z-index:3; right:1%; top:-6%; width:5px; height:60%; transform-origin:top center;
  background:linear-gradient(180deg,#d9d2c4,#8d867a); border-radius:3px; transform:rotate(-24deg);
  transition:transform .8s .5s cubic-bezier(.3,.7,.2,1); opacity:0;
  box-shadow:0 2px 4px rgba(0,0,0,.3);
}
.record .arm::before{content:""; position:absolute; top:-10px; left:50%; width:22px; height:22px; transform:translateX(-50%); border-radius:50%; background:#6a6256; box-shadow:inset 0 0 0 4px #b9b1a2}
.record .arm::after{content:""; position:absolute; bottom:-6px; left:50%; width:14px; height:26px; transform:translateX(-50%) rotate(12deg); background:#2c2622; border-radius:2px}
.record.out .arm{opacity:1; transform:rotate(-6deg)}
@media(prefers-reduced-motion:reduce){.disc,.record .arm{transition:none}.record.out .disc.spin{animation:none}}

/* ---- colour band (hero + edition head) ---- */
[data-band]{position:relative; margin:0 calc(50% - 50vw) 0; padding:clamp(1.6rem,4vw,3.4rem) calc(50vw - 50% + clamp(1rem,3vw,2.4rem)) clamp(1.8rem,4vw,3.6rem);
  background:
    radial-gradient(ellipse 55% 70% at 88% 8%, rgba(255,255,255,.22), transparent 60%),
    radial-gradient(ellipse 60% 50% at 0% 100%, rgba(0,0,0,.22), transparent 60%),
    linear-gradient(118deg, var(--sticker) 0%, var(--sticker) 38%, var(--sticker-2) 100%);
  color:var(--accent-ink); overflow:hidden; box-shadow:0 30px 60px -30px rgba(0,0,0,.9);}
[data-band] .kick{color:var(--accent-ink); opacity:.85}
[data-band] .kick b{color:var(--accent-ink); text-decoration:underline; text-decoration-thickness:.12em; text-underline-offset:.15em}
[data-band] .deck,[data-band] .standfirst{color:var(--accent-ink); opacity:.92}
[data-band] .standfirst{border-left-color:var(--accent-ink)}
[data-band] h1,[data-band] h2{color:var(--accent-ink)}
[data-band] h2 a:hover,[data-band] h1:hover{color:var(--accent-ink); opacity:.85}
[data-band] .btn{background:var(--accent-ink); color:var(--sticker); border-color:var(--accent-ink)}
[data-band] .btn.ghost{background:transparent; color:var(--accent-ink)}
[data-band] .btn.ghost:hover{background:rgba(255,255,255,.18)}
[data-band] .record .sleeve-big{box-shadow:0 2px 3px rgba(0,0,0,.35), 0 30px 50px -18px rgba(0,0,0,.6)}
[data-band] .disc::after{background:radial-gradient(circle at 38% 32%, #fff4e0, var(--card) 68%); color:#1a0f05}
.ghost-no{position:absolute; right:-.04em; bottom:-.26em; z-index:0; pointer-events:none; user-select:none;
  font-family:var(--display); font-weight:800; font-stretch:80%; font-size:clamp(9rem,28vw,26rem); line-height:1; letter-spacing:-.06em;
  color:var(--accent-ink); opacity:.14; mix-blend-mode:multiply}
[data-band] > *{position:relative; z-index:1}
[data-band] > .ghost-no{position:absolute; z-index:0}
/* conveyor belt of this week's sleeves */
.belt{margin:0 calc(50% - 50vw); background:var(--vinyl); padding:.9rem 0 1.9rem; overflow:hidden; position:relative;
  box-shadow:inset 0 12px 20px -12px rgba(0,0,0,.8), inset 0 -12px 20px -12px rgba(0,0,0,.8)}
.belt::before,.belt::after{content:""; position:absolute; top:0; bottom:0; width:12%; z-index:2; pointer-events:none}
.belt::before{left:0; background:linear-gradient(90deg,var(--vinyl),transparent)}
.belt::after{right:0; background:linear-gradient(270deg,var(--vinyl),transparent)}
.belt-track{display:flex; gap:.7rem; width:max-content; animation:belt 60s linear infinite}
.belt:hover .belt-track{animation-play-state:paused}
@keyframes belt{to{transform:translateX(-50%)}}
@media(prefers-reduced-motion:reduce){.belt-track{animation:none}}
.belt img{width:88px; height:88px; object-fit:cover; border-radius:2px; box-shadow:0 2px 4px rgba(0,0,0,.6); transform:rotate(var(--r,0deg)); flex:0 0 auto; background:var(--card)}
.belt img:nth-child(3n){--r:1.5deg}.belt img:nth-child(3n+1){--r:-1.2deg}.belt img:nth-child(5n){--r:2.2deg}
.belt-label{position:absolute; right:calc(50vw - 50% + 1.2rem); bottom:.3rem; z-index:3; font-family:var(--hand); font-size:.95rem; color:var(--card); opacity:.8; pointer-events:none; text-shadow:0 1px 3px rgba(0,0,0,.8)}

/* ---- hero (front) ---- */
.hero{display:grid; grid-template-columns:minmax(280px,520px) 1fr; gap:clamp(1.5rem,4vw,3.5rem); align-items:center; margin:1rem calc(50% - 50vw) 0}
@media(max-width:860px){.hero{grid-template-columns:1fr}}
.hero .record{width:100%}
.kick{font-family:var(--display); font-weight:600; font-size:.95rem; color:var(--ink-2); margin-bottom:.6rem}
.kick b{color:var(--sticker-2)}
.hero h2{font-size:clamp(2.2rem,5.4vw,4.4rem); font-weight:800; margin:0 0 .7rem; font-stretch:92%}
.hero h2 a{text-decoration:none}
.hero h2 a:hover{color:var(--sticker)}
.deck{font-size:1.3rem; line-height:1.4; font-style:italic; color:var(--ink-2); max-width:40rem; margin-bottom:1.3rem}
.actions{display:flex; gap:.8rem; flex-wrap:wrap; align-items:center}
.btn{display:inline-flex; align-items:center; gap:.5rem; padding:.7rem 1.15rem; border-radius:999px; text-decoration:none;
  font-family:var(--display); font-weight:700; font-size:.98rem; border:2px solid var(--ink); background:var(--ink); color:#1a1512;
  transition:transform .15s, background .15s}
.btn:hover{transform:translateY(-1px)}
.btn .dot{width:.65em; height:.65em; border-radius:50%; background:var(--spotify)}
.btn.ghost{background:transparent; color:var(--ink)}
.btn.ghost:hover{background:rgba(255,255,255,.08)}
.spotify-btn{display:inline-flex; align-items:center; gap:.5rem; padding:.6rem 1.05rem; border-radius:999px; text-decoration:none;
  font-family:var(--display); font-weight:700; font-size:.95rem; background:var(--spotify); color:#06220f}
.spotify-btn:hover{filter:brightness(1.06)}
.ghost-btn{display:inline-flex; align-items:center; gap:.45rem; padding:.6rem 1rem; border-radius:999px; text-decoration:none;
  font-family:var(--display); font-weight:700; font-size:.9rem; border:1.5px solid currentColor}

/* ---- feature essay ---- */
.feature{margin:3rem 0 3.5rem; padding-top:0}
.feature .aside{font-size:1rem; color:var(--ink-2); margin-bottom:1.2rem; font-style:italic}
.feature .aside .rubric{font-style:normal; display:inline; margin-right:.5rem}
.feature h3{font-size:clamp(1.6rem,3.4vw,2.4rem); margin:.2rem 0 1rem}
.srcs{font-size:.95rem; color:var(--ink-2); border-top:1px solid var(--rule); padding-top:.7rem; margin-top:1.2rem; font-style:italic}
.srcs a{white-space:nowrap}
.rubric{font-family:var(--display); font-weight:700; font-size:.9rem; color:var(--sticker-2); margin-bottom:.3rem}

/* ---- edition head ---- */
.edhead{display:grid; grid-template-columns:minmax(260px,440px) 1fr; gap:clamp(1.4rem,4vw,3rem); align-items:center; margin:0 calc(50% - 50vw)}
@media(max-width:800px){.edhead{grid-template-columns:1fr}}
.edhead .record{width:100%}
.edhead h1{font-size:clamp(2.1rem,5vw,4rem); font-weight:800; margin:0 0 .8rem; font-stretch:92%}
.edhead .deck{margin-bottom:1rem}
.standfirst{font-size:1.2rem; line-height:1.5; max-width:42rem; margin:1rem 0 1.2rem; padding-left:1rem; border-left:4px solid var(--sticker)}

/* ---- divider cards + crates ---- */
.shelf-section,.spotlight{margin:3.2rem 0}
.divider{
  position:relative; display:inline-block; max-width:100%; background:var(--card); padding:.9rem 1.4rem .7rem 1.2rem;
  border-radius:3px 14px 3px 3px; transform:rotate(-1deg); box-shadow:var(--shadow); margin-left:.4rem;
  font-family:var(--hand); font-size:clamp(1.25rem,2.6vw,1.75rem); line-height:1; letter-spacing:.01em; color:#1d3f7c;
}
.divider::before{content:""; position:absolute; top:-8px; left:14%; width:30%; height:14px; background:var(--tape); transform:rotate(-1.5deg)}
.divider .count{display:block; font-family:var(--display); font-weight:700; font-size:.78rem; letter-spacing:.06em; color:var(--ink-2); margin-top:.4rem}
.shelf-head{display:flex; align-items:flex-end; gap:1.2rem; flex-wrap:wrap; margin-bottom:-.2rem; position:relative; z-index:2}
.bin-sub{font-size:.95rem; font-style:italic; color:var(--ink-2); padding-bottom:.6rem}
.shelf-note{font-family:var(--hand); font-size:1.1rem; color:var(--marker-light); transform:rotate(.6deg); padding-bottom:.7rem; max-width:34rem}
.crate{
  position:relative; background:
    linear-gradient(180deg, rgba(255,255,255,.05), transparent 30%),
    linear-gradient(180deg,#24180f,#0c0908 70%);
  border:4px solid var(--wood); border-radius:5px; outline:1px solid rgba(255,220,160,.12); outline-offset:-6px;
  box-shadow:inset 0 18px 40px rgba(0,0,0,.75), inset 0 0 140px -10px color-mix(in srgb, var(--sticker) 42%, transparent), 0 24px 50px -20px rgba(0,0,0,.9);
  padding:1.6rem 1rem 1.4rem; color:var(--ink);
}
.crate::after{content:""; position:absolute; left:0; right:0; bottom:0; height:1.1rem; background:repeating-linear-gradient(90deg, rgba(0,0,0,.08) 0 3px, transparent 3px 11px), linear-gradient(180deg,var(--wood),var(--wood-2)); border-top:1px solid var(--kraft); border-radius:0 0 2px 2px}
.crate-bar{position:absolute; top:-.9rem; right:1rem; z-index:3; display:flex; gap:.4rem}
.crate-bar button{
  display:inline-grid; place-items:center; width:2.1rem; height:2.1rem; border-radius:50%; cursor:pointer;
  border:1px solid var(--kraft); background:var(--card); color:#1f1a15; font-family:var(--display); font-weight:700; box-shadow:0 2px 6px rgba(0,0,0,.3);
}
.crate-bar button:hover{background:var(--sticker); color:var(--sticker-ink)}
.crate-bar .view{width:auto; padding:0 .8rem; border-radius:999px; font-size:.85rem}
.crate[data-view="grid"] .crate-bar .nav{display:none}
.sleeves{display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:1.3rem 1rem; padding:.4rem .2rem .6rem}
/* the flip view: records standing in a crate, in perspective */
.crate[data-view="flip"] .sleeves{
  display:flex; align-items:flex-end; gap:0; overflow-x:auto; overflow-y:hidden; overscroll-behavior-x:contain; scroll-snap-type:x mandatory;
  perspective:1100px; perspective-origin:50% 40%; padding:1.6rem calc(50% - 95px) 1.2rem; scrollbar-width:none;
}
.crate[data-view="flip"] .sleeves::-webkit-scrollbar{display:none}
.crate[data-view="flip"] .sleeve{
  flex:0 0 190px; scroll-snap-align:center; margin-right:-96px; transform-style:preserve-3d;
  transform:rotateY(calc(var(--d,0) * 58deg)) translateZ(calc(var(--a,0) * -200px)) translateY(calc(var(--a,0) * 18px));
  z-index:calc(100 - var(--zi,0)); opacity:calc(1 - var(--a,0) * .45);
  transition:transform .25s, opacity .25s;
}
.crate[data-view="flip"] .sleeve:last-child{margin-right:0}
.crate[data-view="flip"] .sleeve:hover,.crate[data-view="flip"] .sleeve:focus-visible{transform:rotateY(calc(var(--d,0) * 58deg)) translateZ(calc(var(--a,0) * -200px)) translateY(-10px); z-index:200}
.crate[data-view="flip"] .sleeve .hand-note{display:none}
.crate.few[data-view="flip"] .sleeves{justify-content:center; padding-inline:1rem}
.crate.few[data-view="flip"] .sleeve{scroll-snap-align:none}

.crate[data-view="grid"] .sleeve{transform:rotate(var(--tilt,0deg)) rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg)); transform-style:preserve-3d}
.crate[data-view="grid"] .sleeves{perspective:900px}

/* ---- sleeve ---- */
.sleeve{
  position:relative; background:var(--card); border-radius:2px; cursor:pointer; outline:none; color:#1f1a15;
  box-shadow:0 1px 2px rgba(0,0,0,.5), 0 12px 20px -8px rgba(0,0,0,.6);
  transition:transform .2s cubic-bezier(.2,.9,.3,1.3), box-shadow .2s; transform:rotate(var(--tilt,0deg));
}
.crate[data-view="grid"] .sleeve:nth-child(3n+1){--tilt:-1deg}
.crate[data-view="grid"] .sleeve:nth-child(3n+2){--tilt:.8deg}
.crate[data-view="grid"] .sleeve:hover,.crate[data-view="grid"] .sleeve:focus-visible{transform:rotate(0) translateY(-8px) scale(1.04); z-index:3; box-shadow:0 4px 6px rgba(0,0,0,.4), 0 26px 40px -10px rgba(0,0,0,.7)}
.sleeve img{display:block; width:100%; aspect-ratio:1; object-fit:cover; background:var(--card-2)}
.sleeve.vintage img{filter:sepia(.45) saturate(.75) contrast(.95)}
.sleeve .spine{padding:.5rem .55rem .55rem; border-top:1px solid rgba(0,0,0,.08)}
.sleeve .artist{font-family:var(--display); font-weight:700; font-size:.86rem; line-height:1.1; letter-spacing:-.01em}
.sleeve .title{font-size:.86rem; font-style:italic; color:#5b5044; line-height:1.2; margin-top:.1rem}
.sleeve .tag{
  position:absolute; top:-8px; right:-7px; z-index:2; transform:rotate(5deg); max-width:86%; overflow-wrap:anywhere;
  font-family:var(--display); font-weight:800; font-size:.66rem; letter-spacing:.02em; line-height:1.05; text-transform:lowercase;
  padding:.32rem .5rem; border-radius:2px; box-shadow:0 2px 5px rgba(0,0,0,.4); transition:transform .2s;
}
.sleeve:hover .tag{transform:rotate(1deg) scale(1.06)}
.sleeve .hype{position:absolute; left:-6px; bottom:2.5rem; transform:rotate(-6deg); z-index:2;
  background:var(--sticker); color:var(--sticker-ink); font-family:var(--display); font-weight:800; font-size:.72rem; padding:.16rem .45rem; border-radius:2px; box-shadow:0 2px 4px rgba(0,0,0,.35); font-variant-numeric:tabular-nums}
.sleeve.vintage .hype{background:var(--kraft); color:#1a0f05}
.sleeve.vintage::after{content:"from the vault"; position:absolute; left:.45rem; top:.45rem; z-index:2; font-family:var(--hand); font-size:.78rem; color:#fff6dc; text-shadow:0 1px 2px rgba(0,0,0,.6); transform:rotate(-4deg)}
.sleeve .hand-note{position:absolute; left:50%; bottom:2.6rem; transform:translateX(-50%) rotate(-2deg); z-index:2; pointer-events:none; white-space:nowrap; max-width:92%; overflow:hidden; text-overflow:ellipsis;
  font-family:var(--hand); font-size:.9rem; color:#fff6dc; text-shadow:0 1px 3px rgba(0,0,0,.8)}
.starburst{
  position:absolute; top:-14px; left:-12px; z-index:2; width:66px; height:66px; display:grid; place-items:center; transform:rotate(-12deg);
  color:#fff; font-family:var(--display); font-weight:800; font-size:.6rem; line-height:1.05; text-align:center; letter-spacing:.02em;
  background:var(--sticker); text-shadow:0 1px 2px rgba(0,0,0,.4);
  clip-path:polygon(50% 0,61% 12%,76% 6%,79% 22%,95% 24%,88% 38%,100% 50%,88% 62%,95% 76%,79% 78%,76% 94%,61% 88%,50% 100%,39% 88%,24% 94%,21% 78%,5% 76%,12% 62%,0 50%,12% 38%,5% 24%,21% 22%,24% 6%,39% 12%);
}

/* ---- spotlight ---- */
.spotlight .divider{color:#1f1a15; background:linear-gradient(120deg, var(--sticker), var(--sticker-2)); color:var(--accent-ink); font-family:var(--display); font-weight:800; font-size:1rem; letter-spacing:.04em; transform:rotate(-.6deg)}
.spotlight .scene-name{font-size:clamp(1.9rem,4.6vw,3.2rem); font-weight:800; margin:1.1rem 0 .4rem; font-stretch:90%}
.spotlight .angle{font-size:1.2rem; font-style:italic; color:var(--ink-2); max-width:44rem; margin-bottom:1.2rem}

/* ---- deep dive ---- */
.deepdive{margin:3rem 0 0; padding-top:2rem; border-top:3px double var(--rule)}
.deepdive.prose{max-width:none}
.deepdive h2,.deepdive p,.deepdive .scene-essay{max-width:var(--measure)}
.deepdive h2{font-size:clamp(1.7rem,3.6vw,2.6rem); margin:.2rem 0 1.2rem}
.deepdive .mode{font-family:var(--display); font-weight:700; font-size:.95rem; color:var(--sticker-2); margin-bottom:.4rem}
.deepdive .outro{border-top:1px solid var(--rule); padding-top:1.1rem; margin-top:1.4rem}
.blocks{margin:1.8rem 0}
.card,.tree{background:var(--card); color:#1f1a15; padding:1.2rem 1.3rem 1.1rem; border-radius:3px; box-shadow:var(--shadow); position:relative}
.card::before,.tree::before{content:""; position:absolute; top:-7px; right:12%; width:22%; height:14px; background:var(--tape); transform:rotate(2deg)}
.card h3,.tree h3{font-size:1.05rem; margin-bottom:.6rem; color:#1d3f7c; font-family:var(--hand); font-weight:400; letter-spacing:.01em}
.card ul,.card ol,.tree ul{margin:0; padding:0; list-style:none}
.card li,.tree li{font-size:.98rem; line-height:1.45; padding:.4rem 0; border-top:1px dotted rgba(0,0,0,.18)}
.card li:first-child,.tree li:first-child{border-top:none}
.card li b,.tree li b{font-family:var(--display); font-weight:700}
.scene-notes{display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:1.4rem; align-items:start}
.trees{display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:1.6rem}
.tree .tree-title{font-family:var(--display); font-weight:800; font-size:1.2rem; margin-bottom:.5rem}
.tree-root-row{display:flex; gap:.7rem; align-items:center; padding-bottom:.6rem; border-bottom:2px solid rgba(0,0,0,.18); margin-bottom:.4rem}
.tree-root{font-size:.95rem; color:#5b5044; line-height:1.4}
.tree-items li{display:flex; gap:.7rem; align-items:flex-start; padding-left:1rem; position:relative}
.tree-items li::before{content:"↳"; position:absolute; left:0; top:.45rem; color:var(--kraft-2)}
.tree-items img,.tree-root-row img{width:46px; height:46px; object-fit:cover; border-radius:2px; flex:0 0 auto; box-shadow:0 2px 4px rgba(0,0,0,.35); transform:rotate(-2deg)}
.node-blank{width:46px; height:46px; flex:0 0 auto; border-radius:2px; border:1px dashed rgba(0,0,0,.25)}
.here-mark{display:inline-block; margin-left:.4rem; padding:.05rem .4rem; border-radius:2px; background:var(--sticker); color:var(--sticker-ink); font-family:var(--display); font-weight:800; font-size:.62rem; vertical-align:.1em}
.tree-cap{font-family:var(--hand); color:#1d3f7c; font-size:1.05rem; margin-top:.8rem; transform:rotate(-.5deg)}
.moment-timeline{list-style:none; margin:0; padding:0; border-left:3px solid var(--kraft); max-width:var(--measure)}
.moment-timeline li{position:relative; padding:.3rem 0 1rem 1.6rem; font-size:1.05rem; line-height:1.5}
.moment-timeline li::before{content:""; position:absolute; left:-9px; top:.75rem; width:15px; height:15px; border-radius:50%; background:var(--sticker); box-shadow:0 0 0 3px var(--paper)}
.moment-stamp{display:block; font-family:var(--display); font-weight:800; font-size:.95rem; color:var(--marker-light); margin-bottom:.1rem}
.microgenre-essay{display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:1.4rem}

/* ---- sign-off ---- */
.signoff{margin:3rem 0 0; max-width:var(--measure); font-size:1.15rem; line-height:1.55}
.signoff .sig{font-family:var(--hand); color:var(--marker-light); font-size:1.4rem; display:block; margin-top:.4rem; transform:rotate(-1.5deg)}

/* ---- pull-out modal ---- */
.modal-back{position:fixed; inset:0; z-index:50; display:none; align-items:center; justify-content:center; padding:1rem;
  background:rgba(20,14,8,.78); backdrop-filter:blur(4px)}
.modal-back.open{display:flex}
.modal{position:relative; display:grid; grid-template-columns:minmax(220px,330px) minmax(280px,520px); max-width:60rem; width:100%; max-height:92vh; overflow:auto;
  background:var(--paper); color:var(--ink); border-radius:4px; box-shadow:0 40px 90px rgba(0,0,0,.6)}
@media(max-width:760px){.modal{grid-template-columns:1fr}}
.record-side{padding:2.2rem 1.6rem 2rem; display:grid; place-items:center; background:linear-gradient(180deg,var(--wood-3),var(--vinyl)); overflow:hidden}
.record-side .record{width:100%}
.record-side .disc{box-shadow:0 10px 24px rgba(0,0,0,.7)}
.liner{padding:2rem 1.9rem 1.6rem; min-width:0}
.liner .kick{margin-bottom:.4rem}
.liner h3{font-size:1.65rem; font-weight:800; margin-bottom:.2rem}
.liner h3 .t{display:block; font-family:var(--body); font-style:italic; font-weight:400; font-size:1.25rem; color:var(--ink-2); letter-spacing:0; margin-top:.15rem}
.facts{font-family:var(--display); font-size:.9rem; color:var(--ink-2); margin:.6rem 0 1rem; line-height:1.7}
.facts b{color:var(--ink); font-weight:700}
.liner p.body{font-size:1.1rem; line-height:1.6; margin-bottom:1rem}
blockquote.press{background:var(--card); color:#1f1a15; padding:.9rem 1.1rem .8rem; margin:0 0 1.1rem; font-style:italic; font-size:1.02rem; line-height:1.5;
  transform:rotate(-.6deg); box-shadow:var(--shadow); clip-path:polygon(0 3%,4% 0,98% 1%,100% 96%,95% 100%,2% 99%)}
.clipping{display:inline-block; background:var(--kraft); color:#1a0f05; padding:.6rem .9rem .55rem; margin-bottom:1.1rem; transform:rotate(.6deg);
  box-shadow:var(--shadow); clip-path:polygon(1% 0,99% 2%,100% 97%,2% 100%)}
.clipping .from{font-family:var(--display); font-weight:700; font-size:.78rem; color:#4a3010; margin-bottom:.2rem}
.clipping a{color:#1a0f05; font-weight:700; text-decoration-color:#1a0f05}
.clipping .outlet{display:block; font-size:.85rem; color:#4a3010; margin-top:.1rem; font-style:italic}
.playrow{display:flex; gap:.7rem; align-items:center; flex-wrap:wrap}
.playrow .ghost-btn{color:var(--ink)}
.modal-nav{display:flex; justify-content:space-between; gap:.6rem; margin-top:1.4rem; padding-top:.8rem; border-top:1px solid var(--rule); font-family:var(--display); font-size:.92rem}
.modal-nav button{background:none; border:0; cursor:pointer; padding:.2rem 0; color:var(--ink-2); font-weight:600}
.modal-nav button:hover{color:var(--sticker)}
.closer{position:absolute; top:.6rem; right:.8rem; z-index:2; width:2.2rem; height:2.2rem; border-radius:50%; border:0; cursor:pointer;
  background:var(--card); color:#1f1a15; font-size:1.2rem; line-height:1; box-shadow:0 2px 6px rgba(0,0,0,.3)}
.closer:hover{background:var(--sticker)}

/* ---- back issues ---- */
.archive{margin:3.5rem 0 1.5rem}
.archive-head{display:flex; justify-content:space-between; align-items:baseline; gap:1rem; flex-wrap:wrap; margin-bottom:1.4rem}
.archive h3{font-size:clamp(1.6rem,3vw,2.2rem)}
.archive .hint{font-style:italic; color:var(--ink-2)}
.ledge{position:relative; padding:1.4rem 1rem 0; margin-top:.4rem}
.ledge::after{content:""; position:absolute; left:-.4rem; right:-.4rem; bottom:-.9rem; height:1.3rem; z-index:0;
  background:repeating-linear-gradient(90deg, rgba(0,0,0,.08) 0 3px, transparent 3px 11px), linear-gradient(180deg,var(--kraft),var(--wood) 55%, var(--wood-2));
  border-radius:2px; box-shadow:0 18px 30px -12px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,235,190,.35)}
.issues{position:relative; z-index:1; display:flex; gap:1.4rem; align-items:flex-end; overflow-x:auto; overscroll-behavior-x:contain; scroll-snap-type:x proximity; padding:1.6rem .4rem 0; scrollbar-width:thin}
.issue{position:relative; flex:0 0 212px; scroll-snap-align:start; display:block; text-decoration:none; color:inherit; transform:rotate(var(--lean,0deg)); transform-origin:bottom center; transition:transform .3s cubic-bezier(.2,.9,.3,1.25)}
.issue:nth-child(3n+2){--lean:1.6deg}.issue:nth-child(3n){--lean:-1.2deg}
.issue:hover,.issue:focus-visible{transform:translateY(-14px) rotate(0); z-index:3}
.issue .cover{position:relative; background:var(--card); padding:6px 6px 0; border-radius:2px 2px 0 0; box-shadow:0 3px 4px rgba(0,0,0,.55), 0 26px 40px -16px rgba(0,0,0,.9)}
.issue .cover img{display:block; width:100%; aspect-ratio:1; object-fit:cover; border-radius:1px; transform:none; box-shadow:none}
.issue .ed{position:absolute; top:-12px; left:-10px; z-index:2; padding:.3rem .55rem; border-radius:2px; transform:rotate(-7deg);
  background:var(--sticker); color:var(--accent-ink); font-family:var(--display); font-weight:800; font-size:.78rem; letter-spacing:.03em; box-shadow:0 2px 6px rgba(0,0,0,.5)}
.issue .label{background:var(--card); color:#1f1a15; padding:.6rem .7rem .7rem; border-radius:0 0 2px 2px; border-top:1px dashed rgba(0,0,0,.18); min-height:7.4rem; box-shadow:0 3px 4px rgba(0,0,0,.55)}
.issue .when{font-family:var(--hand); font-size:.95rem; color:var(--marker); margin:0 0 .25rem}
.issue h4{font-size:1.05rem; font-weight:800; line-height:1.08; color:#1f1a15}
.issue .desc{font-size:.86rem; line-height:1.35; color:#5b5044; margin-top:.35rem; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden}
.issue:hover h4{color:#1f1a15}
.empty{font-style:italic; color:var(--ink-2)}

/* ---- explore ---- */
.explore-head h2{font-size:clamp(2rem,5vw,3.6rem); font-weight:800; margin-bottom:.4rem}
.explore-head p{max-width:46rem; font-size:1.15rem; color:var(--ink-2)}
.finder{display:flex; gap:.8rem; align-items:center; flex-wrap:wrap; margin:1.6rem 0 1rem}
.finder input{flex:1 1 18rem; font:inherit; font-size:1.05rem; padding:.7rem 1rem; border-radius:999px; border:1.5px solid var(--kraft); background:var(--card); color:#1f1a15}
.finder input::placeholder{color:#8a7d6c; font-style:italic}
.finder .hits{font-family:var(--display); color:var(--ink-2); font-size:.95rem}
.deepdive{border-top-color:color-mix(in srgb, var(--sticker) 55%, var(--rule))}
.feature{border-top:3px double color-mix(in srgb, var(--sticker-2) 55%, var(--rule)); padding-top:2rem}
footer.site{border-top-color:color-mix(in srgb, var(--sticker) 40%, var(--rule))}
.viewtoggle{display:flex; gap:.2rem; margin:0 0 1.6rem; border-bottom:2px solid var(--rule)}
.vtab{font-family:var(--hand); font-size:1.15rem; padding:.55rem 1.1rem .45rem; cursor:pointer; border:1px solid var(--rule); border-bottom:0; background:var(--paper-2); color:var(--ink-2); border-radius:8px 8px 0 0; transform:translateY(2px)}
.vtab.on{background:var(--card); color:#1d3f7c; transform:translateY(0); box-shadow:0 -3px 8px -4px rgba(0,0,0,.25)}
.viewpane{display:block}
/* sticker wall: every tag as a filter */
.sticker-wall{display:flex; flex-wrap:wrap; gap:.5rem .45rem; margin:0 0 2.2rem; padding:1rem 1rem 1.1rem; background:var(--vinyl-2); border-radius:6px; border:1px solid var(--rule)}
.sticker-wall button{font-family:var(--display); font-weight:800; font-size:.78rem; padding:.3rem .6rem; border-radius:2px; border:0; cursor:pointer; box-shadow:0 2px 4px rgba(0,0,0,.45); transform:rotate(var(--r,0deg)); transition:transform .15s, opacity .15s}
.sticker-wall button:nth-child(3n){--r:-1.5deg}.sticker-wall button:nth-child(4n){--r:1.6deg}.sticker-wall button:nth-child(7n){--r:-.8deg}
.sticker-wall button:hover{transform:rotate(0) scale(1.08)}
.sticker-wall button.off{opacity:.28}
.sticker-wall .all{background:var(--card); color:#1f1a15; font-family:var(--hand); font-weight:400; font-size:.95rem}
.gsec{margin:0 0 3rem}
.gsec-head{display:flex; align-items:baseline; gap:1rem; flex-wrap:wrap; margin-bottom:.9rem; padding-bottom:.4rem; border-bottom:2px solid color-mix(in srgb, var(--sticker) 45%, var(--rule))}
.gsec-head h3{font-size:clamp(1.5rem,3vw,2.1rem)}
.gcount{font-style:italic; color:var(--ink-2)}
.wall{display:grid; grid-template-columns:repeat(auto-fill,minmax(132px,1fr)); gap:1.1rem .9rem}
.mini{position:relative; display:block; text-decoration:none; color:#1f1a15; background:var(--card); border-radius:2px; padding:5px 5px 0;
  box-shadow:0 1px 2px rgba(0,0,0,.5), 0 12px 20px -10px rgba(0,0,0,.8); transform:rotate(var(--tilt,0deg)); transition:transform .2s cubic-bezier(.2,.9,.3,1.3)}
.mini:nth-child(4n+1){--tilt:-1.1deg}.mini:nth-child(4n+3){--tilt:.9deg}
.mini:hover,.mini:focus-visible{transform:rotate(0) translateY(-6px) scale(1.04); z-index:3}
.mini img{display:block; width:100%; aspect-ratio:1; object-fit:cover; border-radius:1px; background:var(--card-2)}
.mini .tag{position:absolute; top:-7px; right:-6px; z-index:2; transform:rotate(5deg); font-family:var(--display); font-weight:800; font-size:.62rem; padding:.26rem .45rem; border-radius:2px; box-shadow:0 2px 4px rgba(0,0,0,.4); max-width:88%; overflow-wrap:anywhere; line-height:1.05}
.mini .who{padding:.45rem .3rem .5rem; line-height:1.1}
.mini .who b{font-family:var(--display); font-weight:700; font-size:.8rem; display:block}
.mini .who i{font-size:.8rem; color:#5b5044; display:block; margin-top:.1rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis}
.mini .ed{position:absolute; left:-6px; top:-7px; z-index:2; transform:rotate(-6deg); background:var(--sticker); color:var(--accent-ink); font-family:var(--display); font-weight:800; font-size:.66rem; padding:.14rem .4rem; border-radius:2px; box-shadow:0 2px 4px rgba(0,0,0,.4)}
/* artists */
.alpha{font-family:var(--hand); font-size:1.5rem; color:var(--marker-light); margin:2.4rem 0 .8rem; padding-bottom:.2rem; border-bottom:2px solid var(--kraft); display:flex; align-items:baseline; gap:.6rem}
.alpha:first-child{margin-top:0}
.artists{display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:1rem}
.arow{display:grid; grid-template-columns:72px 1fr; gap:.8rem; align-items:start; padding:.8rem; background:var(--vinyl-2); border:1px solid var(--rule); border-radius:4px; transition:border-color .15s, transform .15s}
.arow:hover{border-color:color-mix(in srgb, var(--sticker) 60%, var(--rule)); transform:translateY(-2px)}
.arow img{width:72px; height:72px; object-fit:cover; border-radius:2px; box-shadow:0 3px 6px rgba(0,0,0,.5); transform:rotate(-2deg); grid-row:span 2}
.arow .top{display:flex; flex-direction:column; gap:.3rem; min-width:0}
.arow h4{font-size:1.1rem; font-weight:800; line-height:1.05}
.alinks{display:flex; gap:.35rem; flex-wrap:wrap}
.alinks a{font-family:var(--display); font-weight:700; font-size:.74rem; padding:.2rem .55rem; border-radius:999px; border:1.5px solid var(--rule); text-decoration:none; color:var(--ink-2)}
.alinks a:hover{border-color:var(--sticker-2); color:var(--ink)}
.arow .meta{grid-column:2; font-size:.9rem; color:var(--ink-2); line-height:1.5}
.mini-chips{display:flex; gap:.3rem; flex-wrap:wrap; margin-top:.35rem}
.chip{display:inline-block; font-family:var(--display); font-weight:700; font-size:.72rem; padding:.14rem .5rem; border-radius:999px; border:1px solid var(--rule); text-decoration:none; color:var(--ink-2)}
.chip:hover{border-color:var(--sticker); color:var(--ink)}
.hidden{display:none !important}
/* feed page */
.feedbox{display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:2rem; align-items:start; margin:1.5rem 0 3rem}
@media(max-width:800px){.feedbox{grid-template-columns:1fr}}
.feedbox .card{padding:1.4rem 1.5rem 1.3rem}
.feedbox .card h3{font-family:var(--display); color:#1f1a15; font-size:1.2rem; font-weight:800}
.feedbox .card p{font-size:1rem; line-height:1.5; margin:.4rem 0 .8rem}
.copyrow{display:flex; gap:.5rem; align-items:stretch}
.copyrow input{flex:1; font:inherit; font-size:.95rem; padding:.55rem .8rem; border-radius:999px; border:1.5px solid var(--kraft); background:#fff8ea; color:#1f1a15; min-width:0}
.copyrow button{font-family:var(--display); font-weight:800; font-size:.9rem; padding:.55rem 1rem; border-radius:999px; border:0; cursor:pointer; background:var(--sticker); color:var(--accent-ink)}
.feedlist{list-style:none; margin:0; padding:0}
.feedlist li{display:grid; grid-template-columns:auto 1fr; gap:.8rem; align-items:baseline; padding:.7rem 0; border-top:1px solid var(--rule)}
.feedlist .when{font-family:var(--display); font-weight:700; color:var(--ink-2); font-size:.9rem; white-space:nowrap}
.feedlist a{font-family:var(--display); font-weight:800; font-size:1.1rem; text-decoration:none}
.feedlist a:hover{color:var(--sticker-2)}
.feedlist i{display:block; font-size:.95rem; color:var(--ink-2); margin-top:.15rem}

/* ---- about / colophon ---- */
footer.site{margin-top:4rem; border-top:3px double var(--rule); padding-top:2rem; display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:2rem}
@media(max-width:760px){footer.site{grid-template-columns:1fr}}
.about h4{font-size:1.2rem; margin-bottom:.5rem}
.about p{font-size:1rem; line-height:1.55; color:var(--ink-2); max-width:38rem}
.colophon{font-family:var(--display); font-size:.92rem; color:var(--ink-2); align-self:end; justify-self:end; text-align:right}
@media(max-width:760px){.colophon{justify-self:start; text-align:left}}
.colophon a{text-decoration:none; border-bottom:1px solid var(--rule)}
"""


JS = """
(function(){
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var mem = function(k, v){ try{ if(v===undefined) return localStorage.getItem('ns:'+k); localStorage.setItem('ns:'+k, v);}catch(e){ return null; } };

  /* the hero record slides out once the page is ready */
  var hero = document.querySelector('.record[data-autoplay]');
  if(hero){ setTimeout(function(){ hero.classList.add('out'); var d=hero.querySelector('.disc'); if(d && !reduce) d.classList.add('spin'); }, 350); }

  /* pull-out records */
  var order = Array.prototype.map.call(document.querySelectorAll('.sleeve[data-tid]'), function(s){ return s.getAttribute('data-tid'); });
  var opener = null;
  function openRecord(id, push){
    var m = document.getElementById('modal-'+id); if(!m) return;
    var cur = document.querySelector('.modal-back.open'); if(cur && cur!==m) closeRecord(cur, false);
    m.classList.add('open'); document.body.style.overflow='hidden';
    var r = m.querySelector('.record'); if(r){ requestAnimationFrame(function(){ r.classList.add('out'); var d=r.querySelector('.disc'); if(d && !reduce) d.classList.add('spin'); }); }
    var f = m.querySelector('.liner'); if(f){ f.setAttribute('tabindex','-1'); f.focus({preventScroll:true}); }
    if(push!==false && history.replaceState){ history.replaceState(null, '', '#modal-'+id); }
  }
  function closeRecord(m, restore){
    m.classList.remove('open'); document.body.style.overflow='';
    var r = m.querySelector('.record'); if(r){ r.classList.remove('out'); var d=r.querySelector('.disc'); if(d) d.classList.remove('spin'); }
    if(history.replaceState){ history.replaceState(null, '', location.pathname + location.search); }
    if(restore!==false && opener){ opener.focus({preventScroll:true}); }
  }
  function step(m, dir){
    var id = (m.id||'').replace('modal-',''); var i = order.indexOf(id); if(i<0) return;
    var n = order[(i + dir + order.length) % order.length]; openRecord(n);
  }
  document.addEventListener('click', function(e){
    var sl = e.target.closest('.sleeve[data-tid]');
    if(sl){ opener = sl; openRecord(sl.getAttribute('data-tid')); return; }
    var nav = e.target.closest('[data-step]');
    if(nav){ step(e.target.closest('.modal-back'), parseInt(nav.getAttribute('data-step'),10)); return; }
    if(e.target.closest('[data-close]')){ closeRecord(e.target.closest('.modal-back')); return; }
    if(e.target.classList.contains('modal-back')){ closeRecord(e.target); }
  });
  document.addEventListener('keydown', function(e){
    var m = document.querySelector('.modal-back.open');
    if(m){
      if(e.key==='Escape') closeRecord(m);
      if(e.key==='ArrowRight') step(m, 1);
      if(e.key==='ArrowLeft') step(m, -1);
      return;
    }
    var sl = e.target.closest && e.target.closest('.sleeve[data-tid]');
    if(sl && (e.key==='Enter' || e.key===' ')){ e.preventDefault(); opener = sl; openRecord(sl.getAttribute('data-tid')); }
  });
  if(location.hash && location.hash.indexOf('#modal-')===0){ openRecord(location.hash.slice(7), false); }

  /* crates: flip view with perspective; grid view one click away */
  var crates = document.querySelectorAll('.crate[data-view]');
  var pref = mem('crate');
  function lean(crate){
    if(crate.getAttribute('data-view')!=='flip') return;
    var strip = crate.querySelector('.sleeves'); if(!strip) return;
    var rect = strip.getBoundingClientRect(); var mid = rect.left + rect.width/2; var half = Math.max(rect.width/2, 1);
    var sleeves = strip.querySelectorAll('.sleeve');
    for(var i=0;i<sleeves.length;i++){
      var s = sleeves[i]; var r = s.getBoundingClientRect();
      var d = ((r.left + r.width/2) - mid) / half; if(d>1.6) d=1.6; if(d<-1.6) d=-1.6;
      var a = Math.min(Math.abs(d), 1);
      s.style.setProperty('--d', d.toFixed(3)); s.style.setProperty('--a', a.toFixed(3)); s.style.setProperty('--zi', Math.round(a*90));
    }
  }
  Array.prototype.forEach.call(crates, function(crate){
    if(pref==='grid' || pref==='flip') crate.setAttribute('data-view', pref);
    var strip = crate.querySelector('.sleeves');
    var ticking = false;
    var onscroll = function(){ if(ticking) return; ticking = true; requestAnimationFrame(function(){ lean(crate); ticking=false; }); };
    if(strip){ strip.addEventListener('scroll', onscroll, {passive:true}); }
    window.addEventListener('resize', onscroll);
    var toggle = crate.querySelector('[data-crate-toggle]');
    var paintToggle = function(){ if(toggle){ toggle.textContent = crate.getAttribute('data-view')==='flip' ? 'grid' : 'flip'; toggle.setAttribute('aria-label', 'switch to '+toggle.textContent+' view'); } };
    if(toggle){ toggle.addEventListener('click', function(){
      var v = crate.getAttribute('data-view')==='flip' ? 'grid' : 'flip'; mem('crate', v);
      Array.prototype.forEach.call(crates, function(c){ c.setAttribute('data-view', v); lean(c); });
      Array.prototype.forEach.call(document.querySelectorAll('[data-crate-toggle]'), function(t){ t.textContent = v==='flip' ? 'grid' : 'flip'; });
    }); }
    paintToggle();
    var go = function(dir){ if(!strip) return; var w = 94; strip.scrollBy({left: dir*w, behavior: reduce ? 'auto' : 'smooth'}); };
    var prev = crate.querySelector('[data-crate-prev]'), next = crate.querySelector('[data-crate-next]');
    if(prev) prev.addEventListener('click', function(){ go(-1); });
    if(next) next.addEventListener('click', function(){ go(1); });
    crate.addEventListener('keydown', function(e){
      if(crate.getAttribute('data-view')!=='flip') return;
      if(e.key==='ArrowRight'){ e.preventDefault(); go(1); } if(e.key==='ArrowLeft'){ e.preventDefault(); go(-1); }
    });
    /* open on the middle of the crate, so there are records to flip both ways */
    if(strip && crate.getAttribute('data-view')==='flip' && !crate.classList.contains('few')){
      var count = strip.querySelectorAll('.sleeve').length; strip.scrollLeft = Math.floor(count/2) * 94;
    }
    lean(crate);
  });
  window.addEventListener('load', function(){ Array.prototype.forEach.call(crates, lean); });

  /* grid sleeves tilt toward the pointer */
  document.addEventListener('pointermove', function(e){
    var sl = e.target.closest && e.target.closest('.crate[data-view="grid"] .sleeve'); if(!sl || reduce) return;
    var r = sl.getBoundingClientRect(); var x = (e.clientX - r.left)/r.width - .5, y = (e.clientY - r.top)/r.height - .5;
    sl.style.setProperty('--ry', (x*16).toFixed(2)+'deg'); sl.style.setProperty('--rx', (-y*16).toFixed(2)+'deg');
  });
  document.addEventListener('pointerout', function(e){
    var sl = e.target.closest && e.target.closest('.sleeve'); if(sl){ sl.style.removeProperty('--ry'); sl.style.removeProperty('--rx'); }
  });

  /* explore: tabs + finder */
  document.querySelectorAll('.vtab').forEach(function(tab){
    tab.addEventListener('click', function(){
      document.querySelectorAll('.vtab').forEach(function(t){ t.classList.remove('on'); t.setAttribute('aria-selected','false'); });
      document.querySelectorAll('.viewpane').forEach(function(p){ p.style.display='none'; });
      tab.classList.add('on'); tab.setAttribute('aria-selected','true');
      var pane = document.getElementById(tab.getAttribute('data-pane')); if(pane){ pane.style.display='block'; }
    });
  });
  /* sticker wall: click a tag to filter the wall; click again to clear */
  var wall = document.querySelector('.sticker-wall');
  if(wall){
    var active = null;
    var applyWall = function(){
      wall.querySelectorAll('button[data-tag]').forEach(function(b){ b.classList.toggle('off', !!active && b.getAttribute('data-tag')!==active); });
      document.querySelectorAll('.mini[data-tag]').forEach(function(m){ m.classList.toggle('hidden', !!active && m.getAttribute('data-tag')!==active); });
      document.querySelectorAll('.gsec').forEach(function(g){ g.classList.toggle('hidden', !!active && !g.querySelector('.mini[data-tag="'+active+'"]')); });
    };
    wall.addEventListener('click', function(e){
      var b = e.target.closest('button'); if(!b) return;
      var tag = b.getAttribute('data-tag'); active = (tag && tag!==active) ? tag : null; applyWall();
      var first = active && document.querySelector('.mini[data-tag="'+active+'"]'); if(first){ first.closest('.gsec').scrollIntoView({behavior: reduce ? 'auto' : 'smooth', block:'start'}); }
    });
  }
  var copy = document.querySelector('[data-copy]');
  if(copy){ copy.addEventListener('click', function(){ var inp = document.getElementById(copy.getAttribute('data-copy')); if(!inp) return; inp.select();
    (navigator.clipboard ? navigator.clipboard.writeText(inp.value) : Promise.reject()).then(function(){ copy.textContent='copied'; }, function(){ document.execCommand && document.execCommand('copy'); copy.textContent='copied'; });
    setTimeout(function(){ copy.textContent='copy'; }, 1800); }); }

  var finder = document.querySelector('.finder input');
  if(finder){
    var hits = document.querySelector('.finder .hits');
    var rows = document.querySelectorAll('[data-find]');
    var run = function(){
      var q = finder.value.trim().toLowerCase(); var n = 0;
      rows.forEach(function(r){ var ok = !q || r.getAttribute('data-find').indexOf(q)>=0; r.classList.toggle('hidden', !ok); if(ok) n++; });
      document.querySelectorAll('.gsec, .alpha-group').forEach(function(h){
        var any = Array.prototype.some.call(h.querySelectorAll('[data-find]'), function(r){ return !r.classList.contains('hidden'); });
        h.classList.toggle('hidden', !any && !!q);
      });
      if(hits) hits.textContent = q ? (n + (n===1 ? ' match' : ' matches')) : '';
    };
    finder.addEventListener('input', run);
  }
})();
"""

STICKERS = [("#ff6b1a", "#1a0f05"), ("#ffd23f", "#1a0f05"), ("#ff4fa3", "#1a0f05"),
            ("#8be04e", "#1a0f05"), ("#5ec8f2", "#1a0f05"), ("#f4eddc", "#1a0f05"), ("#1d3f7c", "#fff6dc")]

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


ACCENTS = [  # (main, second, ink) — every edition gets a pair
    ("#ff6b1a", "#ff2e88", "#1a0f05"), ("#ffd23f", "#8be04e", "#1a0f05"), ("#ff4fa3", "#7a4bd6", "#fff6dc"),
    ("#5ec8f2", "#17a589", "#06202b"), ("#2d5bff", "#8a3ffc", "#fff6dc"), ("#e63b2e", "#ffa21a", "#1a0f05"),
    ("#17a589", "#c6ff4a", "#06211c"), ("#f28c28", "#ff4fa3", "#1a0f05"), ("#b7ff3c", "#17a589", "#0f2305"),
    ("#ff3d6e", "#ffb347", "#1a0f05"),
]


def accent_for(ed):
    """Every edition gets its own colour pair: band gradient, stickers, crate glow, back-issue sticker."""
    key = str(ed.get("date") or ed.get("week") or "")
    a, b, ink = ACCENTS[sum(ord(c) * (i + 3) for i, c in enumerate(key)) % len(ACCENTS)]
    return f"--sticker:{a}; --sticker-2:{b}; --accent-ink:{ink}"


def belt_html(tracks, label="this week’s crate"):
    arts = [t["album_art"] for t in tracks if t.get("album_art")][:24]
    if len(arts) < 6:
        return ""
    imgs = "".join(f'<img loading="lazy" src="{esc(a)}" alt="">' for a in arts)
    return f'<div class="belt" aria-hidden="true"><div class="belt-track">{imgs}{imgs}</div><span class="belt-label">{esc(label)}</span></div>'


def nice_date(iso, weekday=True):
    """'2026-09-28' → 'Monday 28 September 2026' (falls back to the input)."""
    try:
        import datetime as _dt
        d = _dt.date.fromisoformat(iso)
        day = f"{DAYS[d.weekday()]} " if weekday else ""
        return f"{day}{d.day} {MONTHS[d.month - 1]} {d.year}"
    except Exception:
        return iso or ""


def tag_color(tag):
    bg, fg = STICKERS[sum(ord(c) for c in tag) % len(STICKERS)]
    return f"background:{bg}; color:{fg}"


def chip(tag, count=None, href=None):
    inner = f"{esc(tag)} <b>{count}</b>" if count is not None else esc(tag)
    if href:
        return f'<a class="chip" href="{esc(href)}">{inner}</a>'
    return f'<span class="chip">{inner}</span>'


def vintage(track):
    try:
        return int(year(track.get("release_date")) or 0) < 2015
    except ValueError:
        return False


def artist_name(tr):
    return tr["artists"][0] if tr.get("artists") else tr.get("artist", "")


def headline_of(ed):
    """The article title: an explicit headline, else the theme name, else the
    playlist title's tail. Editions without a headline read as a date — the
    lint warns about that."""
    return (ed.get("headline") or (ed.get("theme") or {}).get("name")
            or ed.get("playlist_title", "").split("— ")[-1]).strip()


def intro_text(ed):
    """The '— ed.' intro: the full editor note, signed once."""
    note = (ed.get("editor_note") or "").strip()
    for tail in (" — ed.", "— ed.", " —ed.", "-- ed."):
        if note.endswith(tail):
            note = note[: -len(tail)].rstrip()
    return note


def record_html(art, label, alt="", autoplay=False, cls=""):
    auto = " data-autoplay" if autoplay else ""
    return f'''<div class="record {cls}"{auto}>
  <div class="disc" data-label="{esc(label)}"></div>
  <div class="sleeve-big"><img src="{esc(art)}" alt="{esc(alt)}"><div class="corner"></div></div>
  <div class="arm"></div>
</div>'''


def sleeve_html(tr, ed, tag, is_pick):
    b = ed["blurbs"].get(tr["uri"], {})
    uri_id = tr["uri"].rsplit(":", 1)[-1]
    art = esc(tr.get("album_art") or "")
    artist = esc(artist_name(tr))
    title = esc(tr.get("name") or tr.get("track"))
    hype = dur(tr.get("duration_ms")) or "—"
    vint = " vintage" if vintage(tr) else ""
    tag_html = ('<div class="starburst">EDITOR’S<br>PICK</div>' if is_pick
                else f'<div class="tag" style="{tag_color(tag)}">{esc(tag)}</div>')
    hand = ""
    if b.get("quote") and len(b["quote"]) < 70:
        frag = b["quote"].split("—")[0].strip().strip('"“”')[:38]
        hand = f'<div class="hand-note">“{esc(frag)}”</div>'
    return f'''<div class="sleeve{vint}" data-tid="{uri_id}" tabindex="0" role="button"
     aria-label="{artist} {title}">
  {tag_html}
  <img loading="lazy" src="{art}" alt="{artist} — {title} album art">
  <div class="hype">{hype}</div>
  {hand}
  <div class="spine">
    <div class="artist">{artist}</div>
    <div class="title">{title}</div>
  </div>
</div>'''


def modal_html(tr, ed, tag, pos, is_pick, ed_date, artist_links=None):
    b = ed["blurbs"].get(tr["uri"], {})
    src = ed["sources"].get(b.get("src", ""), {})
    uri_id = tr["uri"].rsplit(":", 1)[-1]
    art = tr.get("album_art") or ""
    artist = esc(artist_name(tr))
    title = esc(tr.get("name") or tr.get("track"))
    album = esc(tr.get("album"))
    y = year(tr.get("release_date"))
    d = dur(tr.get("duration_ms"))
    facts = []
    if is_pick: facts.append("<b>EDITOR’S PICK</b>")
    if album: facts.append(f"<b>{album}</b>" + (f" · {y}" if y else ""))
    if d: facts.append(d)
    if tag: facts.append(esc(tag))
    label = f"Now Spinning · {ed_date}"
    quote = f'<blockquote class="press">{esc(b["quote"])}</blockquote>' if b.get("quote") else ""
    clip = ""
    if src and src.get("url"):
        clip = f'''<div class="clipping">
  <div class="from">✂ source — where this was found</div>
  <a href="{esc(src['url'])}" target="_blank" rel="noopener">{esc(src.get('name','source'))}</a>
  <span class="outlet">{esc(src.get('outlet',''))}</span>
</div>'''
    elif src:
        clip = f'''<div class="clipping">
  <div class="from">✂ source</div>
  {esc(src.get('name','source'))}
  <span class="outlet">{esc(src.get('outlet',''))}</span>
</div>'''
    play = (f'<a class="spotify-btn" href="{esc(tr["url"])}" target="_blank" rel="noopener">▶ Play on Spotify</a>'
            if tr.get("url") else "")
    bc = ""
    if artist_links and artist_links.get("bandcamp"):
        bc = (f'<a class="ghost-btn" href="{esc(artist_links["bandcamp"])}" target="_blank" rel="noopener">'
              f'◆ Bandcamp</a>')
    return f'''<div class="modal-back" id="modal-{uri_id}">
  <div class="modal" role="dialog" aria-modal="true" aria-label="{artist} {title}">
    <button class="closer" data-close aria-label="close">✕</button>
    <div class="record-side">{record_html(art, label)}</div>
    <div class="liner">
      <div class="kick">№ {pos:02d} · {esc(ed_date)}</div>
      <h3>{artist}<span class="t">{title}</span></h3>
      <div class="facts">{" &nbsp;·&nbsp; ".join(facts)}</div>
      <p class="body">{esc(b.get("text", ""))}</p>
      {quote}
      {clip}
      <div class="playrow">{play}{bc}</div>
      <div class="modal-nav">
        <button type="button" data-step="-1">← previous record</button>
        <button type="button" data-step="1">next record →</button>
      </div>
    </div>
  </div>
</div>'''


def crate_html(sleeves_html, n, extra_cls=""):
    """A crate of sleeves. Flip view by default when there is something to flip
    through; the visitor's choice is remembered across pages."""
    view = "flip" if n >= 4 else "grid"
    few = " few" if n < 7 else ""
    return f'''<div class="crate{few} {extra_cls}" data-view="{view}" tabindex="0" role="group" aria-label="crate of {n} records; use the arrow keys to flip through">
  <div class="crate-bar">
    <button type="button" class="nav" data-crate-prev aria-label="previous records">‹</button>
    <button type="button" class="nav" data-crate-next aria-label="next records">›</button>
    <button type="button" class="view" data-crate-toggle>grid</button>
  </div>
  <div class="sleeves">{sleeves_html}</div>
</div>'''


def page(title, body, desc="", nav_active="", pre_nav="", accent=""):
    nav = [("Latest", "/", "log"), ("Back issues", "/#back-issues", "issues"), ("Explore", "/explore/", "explore"),
           ("Feed", "/feed/", "feed")]
    parts = []
    for label, href, key in nav:
        cls = ' class="nav-active"' if key == nav_active else ""
        parts.append(f'<a href="{href}"{cls}>{label}</a>')
    nav_html = "\n  ".join(parts)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><circle cx='50' cy='50' r='48' fill='%2315110e'/><circle cx='50' cy='50' r='15' fill='%23ff6b1a'/><circle cx='50' cy='50' r='4' fill='%2315110e'/></svg>">
<link rel="alternate" type="application/rss+xml" title="Now Spinning" href="/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800&family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700&family=Permanent+Marker&display=swap" rel="stylesheet">
<style>
{CSS}
</style>
</head>
<body style="{accent}">
<div class="wrap">
<header class="masthead">
  <div>
    <a class="logo" href="/" aria-label="Now Spinning, home"><span class="badge" aria-hidden="true"></span><span class="word">now<b>spinning</b></span></a>
    <p class="strap">{TAGLINE}</p>
  </div>
  <div class="tools"><span class="open-sign">open late · every Monday</span></div>
</header>
{pre_nav}
<nav class="blogstrip" aria-label="site">
  {nav_html}
  <span class="right">every sleeve sourced</span>
</nav>
{body}
<footer class="site">
  <div class="about">
    <h4>About this log</h4>
    <p>Every Monday: one playlist of new and lesser-known prog, fusion and fringe music,
    pulled from the week’s writing about it. Nothing over 500k monthly listeners; no artist
    twice in eight weeks; no track ever repeats. Every record credits the article that
    found it, and <a href="/explore/">Explore</a> indexes the whole growing collection
    by genre and by artist.</p>
  </div>
  <div class="colophon">Now Spinning · compiled weekly · every sleeve sourced<br>
  <a href="/status/">status</a> · <a href="/corrections/">corrections</a> · <a href="/feed.xml">rss</a></div>
</footer>
</div>
<script>{JS}</script>
</body>
</html>'''


def load_all():
    artists = {}
    ap = DATA / "artists.json"
    if ap.exists():
        artists = json.loads(ap.read_text(encoding="utf-8"))
    editions = []
    for d in sorted(DATA.iterdir(), reverse=True) if DATA.exists() else []:
        if not d.is_dir() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
            continue
        if not (d / "edition.json").exists() or not (d / "tracks.json").exists():
            continue
        ed = json.loads((d / "edition.json").read_text(encoding="utf-8"))
        tk = json.loads((d / "tracks.json").read_text(encoding="utf-8"))
        # D-4 fix (2026-09-02): lanes live IN the edition, never in the live
        # draft.json (which holds only the current week and would corrupt every
        # older edition on rebuild).
        lanes = dict(ed.get("lanes") or {})
        tracks = []
        for t in tk["tracks"]:
            t2 = dict(t)
            t2["tag"] = ed.get("tags", {}).get(t["uri"]) or "unclassified"
            t2["lane"] = lanes.get(t["uri"]) or t.get("lane") or "unlaned"
            tracks.append(t2)
        editions.append({"dir": d.name, "ed": ed, "tk": tk, "tracks": tracks})
    return editions, artists


SHELF_ORDER = {k: i for i, (k, _l, _t) in enumerate(SHELVES)}

MODE_HEAD = {
    "lineage":    "The deep dive",
    "living":     "Who is making this now",
    "moment":     "The moment",
    "microgenre": "What defines the sound",
}


def deep_dive_html(ed, tracks, headline=""):
    theme = ed.get("theme", {})
    deep = theme.get("deep", {})
    if not deep:
        return ""
    art_of = {}
    for tr in tracks:
        an = artist_name(tr)
        if an not in art_of and tr.get("album_art"):
            art_of[an] = tr["album_art"]
    mode = ed.get("scene_mode") or "lineage"  # legacy editions render as before
    plist = deep.get("paras", [])
    paras = "".join(f'<p class="dpara{" first" if i == 0 else ""}">{esc(p)}</p>' for i, p in enumerate(plist))
    if mode == "living":
        paras = f'<div class="scene-essay">{paras}</div>'
    blocks = []
    if mode == "living" and deep.get("now"):
        now = deep["now"]
        notes = []
        for key, label in (("bands", "BANDS IN THIS EDITION"), ("labels", "LABELS / COLLECTIVES"), ("cities", "CITIES / PLACES")):
            items = [i for i in now.get(key, []) if i.get("name")]
            if items:
                lis = "".join(
                    f'<li><b>{esc(i["name"])}</b>' + (f' — {esc(i["note"])}' if i.get("note") else '') + '</li>'
                    for i in items)
                notes.append(f'<section class="scene-note card"><h3>{label}</h3><ul>{lis}</ul></section>')
        if notes:
            blocks.append(f'<div class="scene-notes">{"".join(notes)}</div>')
    elif mode == "moment" and deep.get("timeline"):
        entries = []
        for item in deep["timeline"]:
            stamp = " · ".join(str(item[k]) for k in ("year", "place") if item.get(k))
            entries.append(f'<li><span class="moment-stamp">{esc(stamp)}</span><span><b>{esc(item["event"])}</b> — {esc(item["note"])}</span></li>')
        blocks.append(f'<ol class="moment-timeline">{"".join(entries)}</ol>')
    elif mode == "microgenre" and deep.get("sound_markers"):
        markers = "".join(f'<li><b>{esc(item["marker"])}</b> — {esc(item["note"])}</li>' for item in deep["sound_markers"])
        records = "".join(f'<li><b>{esc(item["title"])}</b> — {esc(item["note"])}</li>' for item in deep.get("key_records", []))
        practitioners = "".join(f'<li><b>{esc(item["name"])}</b> — {esc(item["note"])}</li>' for item in deep.get("practitioners", []))
        blocks.append(f'''<div class="microgenre-essay">
  <div class="sound-column card"><h3>Sound markers</h3><ul>{markers}</ul></div>
  <div class="sound-column card"><h3>Key records</h3><ul>{records}</ul></div>
  <div class="sound-column card"><h3>Making it now</h3><ul>{practitioners}</ul></div>
</div>''')
    else:
        for t in deep.get("trees", []):
            items = []
            root_art = t.get("root_art")
            root_img = (f'<img loading="lazy" src="{esc(root_art)}" alt="">' if root_art
                        else '<span class="node-blank"></span>')
            for it in t.get("items", []):
                mark = '<span class="here-mark">this edition</span>' if it.get("here") else ""
                art = it.get("art") or art_of.get(it["name"].split(" (")[0].split(" →")[0].strip())
                img = (f'<img loading="lazy" src="{esc(art)}" alt="">' if art else
                       '<span class="node-blank"></span>')
                items.append(f'<li>{img}<span class="node"><b>{esc(it["name"])}</b> — {esc(it["note"])}{mark}</span></li>')
            blocks.append(f'''<div class="tree">
  <div class="tree-title">{esc(t["title"])}</div>
  <div class="tree-root-row">{root_img}<div class="tree-root">{esc(t["root"])}</div></div>
  <ul class="tree-items">{"".join(items)}</ul>
  <div class="tree-cap">{esc(t.get("caption", ""))}</div>
</div>''')
    tree_mode = mode not in ("living", "moment", "microgenre")
    blocks_html = f'<div class="blocks{" trees" if tree_mode else ""}">{"".join(blocks)}</div>' if blocks else ""
    outro = f'<p class="outro">{esc(deep["outro"])}</p>' if deep.get("outro") else ""
    mode_head = MODE_HEAD.get(mode, "The deep dive")
    tname = (theme.get("name") or "").strip()
    if tname and tname != headline:
        head = f'<div class="mode">{mode_head}</div><h2>{esc(tname)}</h2>'
    else:
        head = f'<h2>{mode_head}</h2>'
    return f'''<section class="deepdive prose" data-scene-mode="{esc(mode)}">
  {head}
  <p class="lead">{esc(deep.get("intro", ""))}</p>
  {paras}
  {blocks_html}
  {outro}
</section>'''


def build_edition(e, artists):
    ed, tk, tracks = e["ed"], e["tk"], e["tracks"]
    cover = (tk.get("images") or [{}])[0].get("url", "")
    if not cover and tracks:
        cover = tracks[0].get("album_art", "")
    n = len(tracks)
    date = ed["date"]
    title_bit = ed["playlist_title"].split("— ")[-1]
    headline = headline_of(ed)
    deck = (ed.get("deck") or "").strip()
    shelf_notes = ed.get("shelf_notes") or {}
    deck_html = f'<p class="deck">{esc(deck)}</p>' if deck else ""
    parts = [f'''<header class="edhead" data-band>
  <div class="ghost-no" aria-hidden="true">{int(ed["week"]):02d}</div>
  {record_html(cover, f"Now Spinning · {date}", alt="playlist cover", autoplay=True)}
  <div>
    <div class="kick"><b>Edition {ed["week"]}</b> · {esc(nice_date(date))} · {n} tracks</div>
    <h1>{esc(headline)}</h1>
    {deck_html}
    <p class="standfirst">{esc(intro_text(ed))} — ed.</p>
    <div class="actions">
      <a class="btn" href="{esc(ed['playlist_url'])}" target="_blank" rel="noopener"><span class="dot" aria-hidden="true"></span>Listen to the whole edition on Spotify</a>
    </div>
  </div>
</header>''']
    modals = []
    i = 1
    spotlight_uris = set()
    if ed.get("scene"):
        sc = [t for t in tracks if t.get("lane") == "scene"]
        spotlight_uris = {t["uri"] for t in sc}
        sleeves = "".join(sleeve_html(t, ed, t["tag"], False) for t in sc)
        angle = (ed.get("scene_angle") or "").strip()
        angle_html = f'<p class="angle">{esc(angle)}</p>' if angle else ""
        parts.append(f'''<section class="spotlight" id="spotlight">
  <div class="divider">★ SPOTLIGHT</div>
  <h2 class="scene-name">{esc(ed["scene"])}</h2>
  {angle_html}
  {crate_html(sleeves, len(sc))}
</section>''')
        for tr in sc:
            modals.append(modal_html(tr, ed, tr["tag"], i, False, date, artists.get(artist_name(tr)))); i += 1
    parts.append(deep_dive_html(ed, tracks, headline))  # deep dive AFTER the spotlight
    shelf_map = {}
    for tr in tracks:
        shelf_map.setdefault(shelf_for(tr["tag"]), []).append(tr)
    for key in sorted(shelf_map, key=lambda k: SHELF_ORDER.get(k, 9)):
        items = [t for t in shelf_map[key] if t["uri"] not in spotlight_uris]
        if not items:
            continue  # 2026-10-05: scene-lane tracks live in the spotlight, not an empty shelf
        label = SHELF_LABEL[key]
        subs = " · ".join(sorted({t["tag"] for t in items}))
        note = (shelf_notes.get(key) or "").strip()
        note_html = f'<div class="shelf-note">{esc(note)}</div>' if note else ""
        sleeves = "".join(sleeve_html(t, ed, t["tag"], t.get("lane") == "wildcard") for t in items)
        parts.append(f'''<section class="shelf-section" id="shelf-{esc(key)}">
  <div class="shelf-head">
    <div class="divider">{esc(label)}<span class="count">{len(items)} TRACKS</span></div>
    <div>{note_html}<div class="bin-sub">{esc(subs)}</div></div>
  </div>
  {crate_html(sleeves, len(items))}
</section>''')
        for tr in items:
            modals.append(modal_html(tr, ed, tr["tag"], i, tr.get("lane") == "wildcard", date, artists.get(artist_name(tr)))); i += 1
    signoff = (ed.get("signoff") or "").strip()
    if signoff:
        parts.append(f'<footer class="signoff"><p>{esc(signoff)}</p><span class="sig">— ed.</span></footer>')
    parts.append("".join(modals))
    page_title = f'{headline} · {title_bit} — {SITE_NAME}' if headline != title_bit else f'{title_bit} — {SITE_NAME}'
    return page(page_title, "\n".join(parts),
                desc=deck or f'Liner notes for the {date} edition: {n} tracks, every source linked.', nav_active="log",
                accent=accent_for(ed))


def build_front(editions, artists):
    e = editions[0]
    ed, tk, tracks = e["ed"], e["tk"], e["tracks"]
    cover = (tk.get("images") or [{}])[0].get("url", "")
    if not cover and tracks:
        cover = tracks[0].get("album_art", "")
    total_tracks = sum(len(x["tracks"]) for x in editions)
    all_artists = {artist_name(t) for x in editions for t in x["tracks"]}
    tag_count = {}
    for x in editions:
        for t in x["tracks"]:
            tag_count[t["tag"]] = tag_count.get(t["tag"], 0) + 1
    theme = ed.get("theme", {})
    src_seen = {}
    for key, s in ed["sources"].items():
        if s.get("url"):
            src_seen.setdefault(s.get("outlet", s["name"]),
                                f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s.get("outlet", s["name"]))}</a>')
    src_str = " · ".join(src_seen.values()) or "the standing pool"
    headline = headline_of(ed)
    deck = (ed.get("deck") or "").strip() or intro_text(ed)

    hero = f'''<section class="hero" data-band>
  <div class="ghost-no" aria-hidden="true">{int(ed["week"]):02d}</div>
  <a href="{esc(e['dir'])}/" aria-label="open the latest edition">{record_html(cover, f"Now Spinning · {ed['date']}", alt="latest edition cover", autoplay=True)}</a>
  <div>
    <div class="kick"><b>Edition {ed["week"]}</b> · {esc(nice_date(ed["date"]))} · {len(tracks)} tracks</div>
    <h2><a href="{esc(e['dir'])}/">{esc(headline)}</a></h2>
    <p class="deck">{esc(deck)}</p>
    <div class="actions">
      <a class="btn" href="{esc(ed['playlist_url'])}" target="_blank" rel="noopener"><span class="dot" aria-hidden="true"></span>Listen on Spotify</a>
      <a href="{esc(e['dir'])}/" class="btn ghost">Read the liner notes</a>
    </div>
  </div>
</section>
{belt_html(tracks, f"{len(tracks)} records this week — hover to pause")}'''

    stats = f'''<div class="stats-row">
  <span class="lede">In the crate so far:</span>
  <span class="stat"><span class="n">{len(editions)}</span>{"edition" if len(editions) == 1 else "editions"}</span>
  <span class="stat"><span class="n">{total_tracks}</span>tracks</span>
  <span class="stat"><span class="n">{len(all_artists)}</span>artists</span>
  <span class="stat"><span class="n">{len(tag_count)}</span>genre tags</span>
</div>'''

    if theme and theme.get("paras"):
        plist = []
        for i, p in enumerate(theme["paras"]):
            cls = ' class="feature-lead"' if i == 0 else ""
            plist.append(f"<p{cls}>{esc(p)}</p>")
        paras = "".join(plist)
        rubric = (theme.get("kicker") or "This week’s feature").strip().lower().capitalize()
        aside = f'<div class="aside"><span class="rubric">{esc(rubric)}</span>{esc(theme.get("origin", ""))}</div>'
        fname = (theme.get("name") or "").strip()
        fhead = f"<h3>{esc(fname)}</h3>" if fname and fname != headline else ""
        theme_block = f'''<section class="feature prose">
  {aside}
  {fhead}
  {paras}
  <div class="srcs">Sourced from the week’s writing: {src_str}</div>
</section>'''
    else:
        theme_block = f'''<section class="feature prose">
  <p class="feature-lead">{esc(ed["editor_note"])}</p>
  <div class="srcs">Sourced from the week’s writing: {src_str}</div>
</section>'''

    rows = []
    for x in editions[1:]:
        cov = (x["tk"].get("images") or [{}])[0].get("url", "")
        xtheme = x["ed"].get("theme", {})
        line = (x["ed"].get("deck") or (xtheme.get("paras") or [""])[0] or x["ed"].get("editor_note", "")).strip()
        if len(line) > 150:
            line = line[:150].rsplit(" ", 1)[0] + "…"
        rows.append(f'''<a class="issue" href="{esc(x['dir'])}/" style="{accent_for(x["ed"])}">
  <div class="cover"><span class="ed">Ed. {x["ed"]["week"]}</span><img loading="lazy" src="{esc(cov)}" alt=""></div>
  <div class="label">
    <div class="when">{esc(nice_date(x["ed"]["date"], weekday=False))}</div>
    <h4>{esc(headline_of(x["ed"]))}</h4>
    <div class="desc">{esc(line)}</div>
  </div>
</a>''')
    archive = f'''<section class="archive" id="back-issues">
  <div class="archive-head">
    <h3>Back issues</h3>
    <span class="hint">Every edition stays up. <a href="/explore/">Explore the whole collection</a></span>
  </div>
  {f'<div class="ledge"><div class="issues">{"".join(rows)}</div></div>' if rows else '<p class="empty">Older editions will collect here as the Mondays go by.</p>'}
</section>'''
    return page(f'{SITE_NAME} — {TAGLINE}', hero + theme_block + archive,
                desc=f"{headline}. {deck}", nav_active="log", pre_nav=stats, accent=accent_for(ed))


def build_explore(editions, artists):
    # ---- genre pane: a wall of sleeves per shelf, tags as stickers ----
    shelf_map, tag_count = {}, {}
    for x in editions:
        for tr in x["tracks"]:
            shelf_map.setdefault(shelf_for(tr["tag"]), []).append((tr, x))
            tag_count[tr["tag"]] = tag_count.get(tr["tag"], 0) + 1
    stickers = [f'<button type="button" class="all">all {sum(tag_count.values())} records</button>']
    for tag in sorted(tag_count, key=lambda k: (-tag_count[k], k)):
        stickers.append(f'<button type="button" data-tag="{esc(tag)}" style="{tag_color(tag)}">{esc(tag)} · {tag_count[tag]}</button>')
    gsecs = []
    for key in sorted(shelf_map, key=lambda k: SHELF_ORDER.get(k, 9)):
        items = sorted(shelf_map[key], key=lambda p: (-p[1]["ed"]["week"], artist_name(p[0]).casefold()))
        tags_here = sorted({tr["tag"] for tr, _x in items})
        minis = []
        for tr, x in items:
            art = tr.get("album_art") or ""
            find = esc((tr["tag"] + " " + artist_name(tr) + " " + (tr.get("name") or "")).lower())
            minis.append(f'''<a class="mini" href="/{esc(x['dir'])}/#modal-{esc(tr["uri"].rsplit(":", 1)[-1])}" data-tag="{esc(tr["tag"])}" data-find="{find}" style="{accent_for(x["ed"])}">
  <span class="tag" style="{tag_color(tr["tag"])}">{esc(tr["tag"])}</span>
  <img loading="lazy" src="{esc(art)}" alt="">
  <span class="ed">Ed. {x["ed"]["week"]}</span>
  <span class="who"><b>{esc(artist_name(tr))}</b><i>{esc(tr.get("name") or tr.get("track"))}</i></span>
</a>''')
        gsecs.append(f'''<section class="gsec">
  <div class="gsec-head"><h3>{esc(SHELF_LABEL[key])}</h3><span class="gcount">{len(items)} records · {len(tags_here)} tags</span></div>
  <div class="wall">{"".join(minis)}</div>
</section>''')
    genre_pane = f'<div class="sticker-wall" aria-label="filter by tag">{"".join(stickers)}</div>' + "".join(gsecs)
    # ---- artist pane ----
    artist_map = {}
    for x in editions:
        for tr in x["tracks"]:
            an = artist_name(tr)
            artist_map.setdefault(an, {"tracks": [], "editions": [], "tags": set(), "srcs": []})
            artist_map[an]["tracks"].append(tr)
            if x not in artist_map[an]["editions"]:
                artist_map[an]["editions"].append(x)
            artist_map[an]["tags"].add(tr["tag"])
            b = x["ed"]["blurbs"].get(tr["uri"], {})
            s = x["ed"]["sources"].get(b.get("src", ""))
            if s and s.get("url") and not any(old.get("url") == s.get("url") for old in artist_map[an]["srcs"]):
                artist_map[an]["srcs"].append(s)
    letters = {}
    for an in sorted(artist_map, key=str.casefold):
        L = an[0].upper()
        if not L.isalpha(): L = "#"
        letters.setdefault(L, []).append(an)
    groups = []
    for L in sorted(letters):
        cards = []
        for an in letters[L]:
            info = artist_map[an]
            tr0 = info["tracks"][0]
            art = esc(tr0.get("album_art") or "")
            links = artists.get(an, {})
            la = []
            if links.get("bandcamp"):
                la.append(f'<a class="bc" href="{esc(links["bandcamp"])}" target="_blank" rel="noopener">◆ Bandcamp</a>')
            if links.get("website"):
                la.append(f'<a class="ws" href="{esc(links["website"])}" target="_blank" rel="noopener">⌂ Website</a>')
            if tr0.get("artist_spotify"):
                la.append(f'<a href="{esc(tr0["artist_spotify"])}" target="_blank" rel="noopener">▶ Spotify</a>')
            tag_chips = "".join(chip(t, href=f"/explore/#g-{t}") for t in sorted(info["tags"]))
            ed_links = " · ".join(
                f'<a href="/{esc(x["dir"])}/">Ed. {x["ed"]["week"]}</a>' for x in sorted(info["editions"], key=lambda z: z["ed"]["week"]))
            src_html = ""
            if info["srcs"]:
                src_html = ' Found via ' + " · ".join(
                    f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["name"])}</a>'
                    for s in info["srcs"][:2])
            find = esc((an + " " + " ".join(sorted(info["tags"]))).lower())
            cards.append(f'''<div class="arow" id="a-{esc(an)}" data-find="{find}">
  {f'<img loading="lazy" src="{art}" alt="">' if art else '<span></span>'}
  <div class="top"><h4>{esc(an)}</h4><div class="alinks">{"".join(la)}</div></div>
  <div class="meta">{len(info["tracks"])} record{"s" if len(info["tracks"])>1 else ""} · {ed_links}.{src_html}<div class="mini-chips">{tag_chips}</div></div>
</div>''')
        groups.append(f'<div class="alpha-group"><div class="alpha">{L}</div><div class="artists">{"".join(cards)}</div></div>')
    artist_pane = "".join(groups)
    body = f'''<div class="explore-head">
<div class="kick"><b>The whole collection</b> · grows every Monday</div>
<h2>Explore</h2>
<p>Every record ever logged, two ways in: by the fine genre tags the editor assigns, or
by artist, with their verified pages and the articles that introduced them. Click a sticker
to filter; click a sleeve to open its liner notes.</p>
</div>
<div class="finder"><input type="search" placeholder="Find an artist, a track or a tag…" aria-label="find an artist, a track or a tag"><span class="hits" aria-live="polite"></span></div>
<div class="viewtoggle" role="tablist">
  <button class="vtab on" role="tab" aria-selected="true" data-pane="pane-genres">Genres</button>
  <button class="vtab" role="tab" aria-selected="false" data-pane="pane-artists">Artists A–Z</button>
</div>
<div class="viewpane" id="pane-genres">{genre_pane}</div>
<div class="viewpane" id="pane-artists" style="display:none">{artist_pane}</div>'''
    return page(f'Explore — {SITE_NAME}', body, desc="Every track Now Spinning has logged, by genre and by artist.",
                nav_active="explore", accent=accent_for(editions[0]["ed"]))


def build_feed_page(editions):
    rows = []
    for x in editions:
        rows.append(f'''<li><span class="when">Ed. {x["ed"]["week"]} · {esc(nice_date(x["ed"]["date"], weekday=False))}</span>
  <span><a href="/{esc(x['dir'])}/">{esc(headline_of(x["ed"]))}</a><i>{esc((x["ed"].get("deck") or intro_text(x["ed"]))[:160])}</i></span></li>''')
    body = f'''<div class="explore-head">
<div class="kick"><b>Follow the log</b> · one post a week, no newsletter</div>
<h2>Feed</h2>
<p>Now Spinning publishes once, on Monday. The RSS feed carries each edition’s headline and
intro with a link to the liner notes. Paste the address into any reader.</p>
</div>
<div class="feedbox">
  <div class="card">
    <h3>RSS</h3>
    <p>Works in Feedly, Inoreader, NetNewsWire, Reeder, Miniflux and anything else that speaks RSS.</p>
    <div class="copyrow"><input id="feedurl" type="text" readonly value="https://music.hively.dev/feed.xml"><button type="button" data-copy="feedurl">copy</button></div>
  </div>
  <div class="card">
    <h3>Or just come back on Mondays</h3>
    <p>Every edition stays up forever at its own address, and the <a href="/explore/">Explore</a> page
    indexes every record ever logged. Corrections are posted at <a href="/corrections/">/corrections/</a>.</p>
    <p><a class="spotify-btn" href="{esc(editions[0]["ed"]["playlist_url"])}" target="_blank" rel="noopener">▶ This week on Spotify</a></p>
  </div>
</div>
<h3 style="font-size:1.5rem;margin-bottom:.6rem">What has gone out</h3>
<ul class="feedlist">{"".join(rows)}</ul>'''
    return page(f'Feed — {SITE_NAME}', body, desc="How to follow Now Spinning: RSS and the archive.",
                nav_active="feed", accent=accent_for(editions[0]["ed"]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    editions, artists = load_all()
    if not editions:
        print("no editions under", DATA); sys.exit(1)
    for e in editions:
        edition_out = OUT / e["dir"]
        ensure_output_dir(edition_out)
        edition_out.mkdir(parents=True, exist_ok=True)
        (edition_out / "index.html").write_text(build_edition(e, artists), encoding="utf-8")
        print(f"built edition {e['dir']}")
    (OUT / "index.html").write_text(build_front(editions, artists), encoding="utf-8")
    (OUT / "explore").mkdir(parents=True, exist_ok=True)
    (OUT / "explore" / "index.html").write_text(build_explore(editions, artists), encoding="utf-8")
    (OUT / "feed").mkdir(parents=True, exist_ok=True)
    (OUT / "feed" / "index.html").write_text(build_feed_page(editions), encoding="utf-8")
    # retire the old /genres/ page — Explore replaces it
    old = OUT / "genres"
    if old.exists():
        shutil.rmtree(old)
    print(f"built front + explore ({len(editions)} editions)")


if __name__ == "__main__":
    main()
