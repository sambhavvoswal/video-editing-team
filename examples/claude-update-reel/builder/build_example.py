"""Reference builder from a real episode (EP02, "/advisor"). Copy it into <episode>/hf/build.py and change
the copy, the word anchors (A = ...), the layout timeline (SEG) and the scene compositions.

Generates index.html + compositions/*.html for the reel.

Everything is anchored to spoken words in ../project/acut_words.json (A-cut time).
Same structure as ship/hf/build.py (EP01): camera layouts (full / split / pip),
one scene composition per beat, one captions composition, SFX + music bed.
Run: python build.py   (then npx hyperframes lint / snapshot / render)
"""
import html
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "..", "project", "acut_words.json")))["files"][0]["words"]

VIDEO_END = 47.967  # a_cut length (frames)
DUR = 50.4
LEAD = 0.1  # captions lead the voice by 3 frames

# ---------- word fixes (Whisper spellings / casing), by A-cut word index ----------
FIX = {2: "Opus", 71: "Opus", 95: "tasks,", 101: "advisor.", 109: "tasks.", 114: "ADVISOR", 18: "opus."}
words = [{"i": i, "text": FIX.get(i, w["word"]), "start": w["start"], "end": w["end"]} for i, w in enumerate(W)]
words[16]["text"] = "/advisor"; words[17]["text"] = None  # "Slash advisor" -> one token
words[16]["end"] = W[17]["end"]
words = [w for w in words if w["text"]]


def at(i):
    return W[i]["start"]


A = dict(stop=at(0), opus=at(2), every=at(4), task=at(6), claude=at(7), mode=at(11), its=at(12), one=at(14),
         slash=at(16), opus2=at(18), now=at(19), sonnet=at(20), writes=at(26), runs=at(28), opus3=at(31),
         hard=at(37), planning=at(39), error=at(43), final=at(49), opus4=at(55), plan=at(60), and_=at(61),
         keeps=at(63), that=at(65), less=at(68), whole=at(73), now2=at(75), catch=at(77), sonnet2=at(78),
         ask=at(82), never=at(85), nothing=at(88), so=at(92), tell=at(97), consult=at(99), its2=at(102),
         experimental=at(103), long=at(108), quick=at(111), comment=at(113), send=at(117))

# Take cuts measured on the A-cut itself (frame-exact), so layout cuts and snapped punches land on
# the same frame as the take change. Expected count = clips - 1; extra hits are big gestures.
import sys as _sys
_sys.path.insert(0, os.environ.get("VET_SCRIPTS", os.path.join(HERE, "..", "..", "..", "video-editing-team", "scripts")))  # set VET_SCRIPTS to this repo's scripts/
from scene_stats import frame_cuts  # noqa: E402
EDL = json.load(open(os.path.join(HERE, "..", "project", "edl.json")))
_planned, _o = [], 0.0
for _c in EDL["clips"][:-1]:
    _o += round((_c["end"] - _c["start"]) * 30) / 30; _planned.append(_o)
_measured = [round(t * 30) / 30 for t in frame_cuts(os.path.join(HERE, "assets", "footage", "face.mp4"))]
CUTS = [min(_measured, key=lambda m: abs(m - p)) if _measured and min(abs(m - p) for m in _measured) < 0.12 else p
        for p in _planned]

def snap(t):  # a layout cut within 2 frames of a take cut moves onto it: one change, not two
    c = min(CUTS, key=lambda c: abs(c - t))
    # 1.5 ms early: times print at 3 decimals, and 39.467 > frame 1184 (39.4667) would land a frame late
    return c - 0.0015 if abs(c - t) <= 0.07 else t



# ---------- layout timeline (face in A-cut is 1080x1920, centre ~ (617, 892)) ----------
FACE_CX, FACE_CY = 617.0, 892.0
LAY = {
    "full": dict(s=1.0, x=0, y=0, clip="inset(0px 0px 0px 0px round 0px)"),
    "split": dict(s=1.08, x=-77, y=487, clip="inset(1056px 0px 0px 0px round 0px)"),
    "pip": dict(s=0.45, x=-80, y=918, clip="inset(1126px 728px 406px 44px round 36px)"),
}
SEG = [
    (0.0, A["claude"] - 0.12, "full"),            # hook
    (A["claude"] - 0.12, A["now"] - 0.1, "split"),  # advisor mode + /advisor opus
    (A["now"] - 0.1, A["that"] - 0.12, "pip"),      # explainer + checklist + plan
    (A["that"] - 0.12, A["so"] - 0.1, "full"),      # cost, catch, never asks
    (A["so"] - 0.1, A["its2"] - 0.12, "split"),     # consult the advisor
    (A["its2"] - 0.12, DUR, "full"),                # experimental + CTA
]


def layout_at(t):
    for s, e, l in SEG:
        if s <= t < e:
            return l
    return "full"


# ---------- captions ----------
HIDE = [(0.0, A["claude"] - 0.05), (A["now2"] - 0.05, A["sonnet2"] - 0.05), (A["comment"] - 0.1, DUR)]


def hidden(t):
    return any(a <= t < b for a, b in HIDE)


groups, cur = [], []
for w in words:
    if hidden(w["start"]):
        if cur:
            groups.append(cur); cur = []
        continue
    if cur:
        gap = w["start"] - cur[-1]["end"]
        if (len(cur) >= 3 or re.search(r"[.,?!]$", cur[-1]["text"]) or gap > 0.3
                or layout_at(w["start"] - LEAD + 0.05) != layout_at(cur[0]["start"] - LEAD + 0.05)):
            groups.append(cur); cur = []
    cur.append(w)
if cur:
    groups.append(cur)

cap_html, cap_js = [], []
for gi, g in enumerate(groups):
    s = max(0.0, g[0]["start"] - LEAD)
    nxt = groups[gi + 1][0]["start"] - LEAD if gi + 1 < len(groups) else g[-1]["end"] + 0.4
    e = min(g[-1]["end"] + 0.35, nxt)
    for a, b in HIDE:
        if s < a < e:
            e = a
    lay = layout_at((s + e) / 2)
    cls = {"full": "cfull", "split": "csplit", "pip": "cpip"}[lay]
    spans = " ".join(f'<span class="w" id="c{gi}w{j}">{html.escape(w["text"])}</span>' for j, w in enumerate(g))
    cap_html.append(f'<div id="cg{gi}" class="clip cg {cls}" data-start="{s:.3f}" data-duration="{e - s:.3f}"><div class="box">{spans}</div></div>')
    cap_js.append(f'tl.fromTo("#cg{gi} .box",{{scale:.92,opacity:0}},{{scale:1,opacity:1,duration:.12,ease:"power2.out"}},{s:.3f});')
    for j, w in enumerate(g):
        ws = max(s, w["start"] - LEAD)
        cap_js.append(f'tl.set("#c{gi}w{j}",{{color:"#C6F432",scale:1.07}},{ws:.3f});')
        if j + 1 < len(g):
            cap_js.append(f'tl.set("#c{gi}w{j}",{{color:"#F5F4EF",scale:1}},{max(ws + 0.05, g[j + 1]["start"] - LEAD):.3f});')

FONTS = """
@font-face{font-family:"SegoeBlack";src:local("Segoe UI Black"),url("assets/fonts/seguibl.ttf"),url("assets/fonts/Inter-Black.ttf");}
@font-face{font-family:"SegoeBold";src:local("Segoe UI Bold"),url("assets/fonts/segoeuib.ttf"),url("assets/fonts/Inter-Bold.ttf");}
@font-face{font-family:"Cascadia";src:url("assets/fonts/CascadiaMono.ttf");}
@font-face{font-family:"Archivo Black";src:url("assets/fonts/ArchivoBlack-Regular.ttf");}
"""

CAPTIONS = f"""<template>
<style>
#root{{position:absolute;inset:0;}}
{FONTS}
.cg{{position:absolute;left:0;width:1080px;text-align:center;}}
.cg .box{{display:inline-block;background:rgba(10,11,15,.86);border-radius:18px;padding:10px 26px 14px;font-family:"SegoeBlack";font-size:62px;line-height:1.1;color:#F5F4EF;}}
.cg .w{{display:inline-block;margin:0 .08em;}}
.cfull{{top:1420px;}}
.csplit{{top:990px;}}
.cpip{{top:1250px;left:370px;width:680px;}}
.cpip .box{{font-size:54px;}}
</style>
<div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(cap_html)}
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(cap_js)}
window.__timelines["captions"]=tl;
</script>
</template>"""

BASE_CSS = FONTS + """
#root{position:absolute;inset:0;}
.dark{position:absolute;background:#16171C;border:1px solid rgba(245,244,239,.12);border-radius:28px;box-shadow:0 24px 60px rgba(0,0,0,.55);color:#F5F4EF;font-family:"Cascadia";overflow:hidden;}
.card{position:absolute;background:rgba(17,17,19,.86);border:2px solid rgba(245,244,239,.15);border-radius:32px;box-shadow:0 18px 40px rgba(0,0,0,.45);color:#F5F4EF;}
.pill{position:absolute;font-family:"SegoeBlack";font-size:40px;letter-spacing:.02em;padding:10px 24px 14px;border-radius:999px;background:#C6F432;color:#111113;}
.tag{position:absolute;font-family:"SegoeBold";font-size:28px;color:rgba(245,244,239,.55);letter-spacing:.04em;}
.bar{height:56px;background:#202128;padding:18px 24px;}
.dot{display:inline-block;width:18px;height:18px;border-radius:50%;margin-right:10px;}
.mono{font-family:"Cascadia";}
.disp{font-family:"Archivo Black";}
.node{position:absolute;border-radius:30px;text-align:center;font-family:"Archivo Black";}
"""


def scene(cid, body, js):
    return f"""<template>
<style>{BASE_CSS}</style>
<div id="root" data-composition-id="{cid}" data-width="1080" data-height="1920">
{body}
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{js}
window.__timelines["{cid}"]=tl;
</script>
</template>"""


TERM_BAR = '<div class="bar"><span class="dot" style="background:#FF5F57"></span><span class="dot" style="background:#FEBC2E"></span><span class="dot" style="background:#28C840"></span><span style="font-family:SegoeBold;font-size:22px;color:rgba(245,244,239,.45);margin-left:14px;vertical-align:4px;">claude code</span></div>'
scenes = []

# 1. HOOK (full face): "STOP RUNNING" / "OPUS" + "ON EVERYTHING" struck
s0, s1 = 0.0, A["claude"] - 0.12
scenes.append(("hook", s0, s1, scene("hook", f"""
<div id="hk-a" class="disp" style="position:absolute;left:0;width:1080px;top:196px;text-align:center;font-size:62px;color:#F5F4EF;letter-spacing:.02em;">STOP RUNNING</div>
<div id="hk-b" class="disp" style="position:absolute;left:0;width:1080px;top:262px;text-align:center;font-size:170px;line-height:1;color:#C6F432;">OPUS</div>
<div id="hk-c" style="position:absolute;left:0;width:1080px;top:1360px;text-align:center;">
  <span style="position:relative;display:inline-block;font-family:'Archivo Black';font-size:84px;color:#111113;background:#F5F4EF;padding:6px 34px 14px;border-radius:22px;">ON EVERY TASK<span id="hk-x" style="position:absolute;left:24px;right:24px;top:52px;height:12px;background:#FF5A4E;border-radius:6px;transform-origin:0 50%;"></span></span></div>
""", f"""

tl.fromTo("#hk-b",{{scale:1}},{{scale:1.12,duration:.14,yoyo:true,repeat:1,ease:"power2.out"}},{A['opus'] - 0.08:.2f});
tl.fromTo("#hk-c",{{y:40,opacity:0}},{{y:0,opacity:1,duration:.25,ease:"power3.out"}},{A['every'] - 0.15:.2f});
tl.fromTo("#hk-x",{{scaleX:0}},{{scaleX:1,duration:.3,ease:"power2.inOut"}},{A['task'] - 0.05:.2f});
""")))

# 2. ADVISOR MODE + /advisor opus (split): terminal types the command, confirms, shows the notice
s0, s1 = A["claude"] - 0.12, A["now"] - 0.1
scenes.append(("command", s0, s1, scene("command", f"""
<div class="pill" id="cm-p" style="left:60px;top:186px;">ADVISOR MODE</div>
<div class="tag" id="cm-t" style="left:470px;top:204px;font-size:32px;color:#F5F4EF;">in Claude Code</div>
<div class="dark" id="cm-term" style="left:40px;top:280px;width:1000px;height:600px;">
  {TERM_BAR}
  <div style="padding:34px 38px;">
    <div style="font-size:30px;color:rgba(245,244,239,.45);">model: Sonnet</div>
    <div style="font-size:64px;margin-top:22px;"><span style="color:rgba(245,244,239,.5)">❯ </span><span id="cm-cmd" style="color:#C6F432;display:inline-block;white-space:nowrap;">/advisor opus</span></div>
    <div id="cm-ok" style="font-size:36px;margin-top:30px;color:#3DDC97;">✓ Advisor set to Opus</div>
    <div id="cm-note" style="font-family:SegoeBold;font-size:29px;line-height:1.35;margin-top:30px;color:#111113;background:#F5F4EF;border-radius:16px;padding:14px 22px 18px;">Advisor Tool (experimental) is on and may use more tokens · /advisor</div>
  </div>
</div>
<div class="tag" style="left:44px;top:894px;font-size:24px;">ILLUSTRATION · messages as in code.claude.com/docs/en/advisor</div>
""", f"""
tl.fromTo("#cm-p",{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:.25,ease:"back.out(2)"}},{A['claude'] - s0 + 0.2:.2f});
tl.fromTo("#cm-t",{{opacity:0}},{{opacity:1,duration:.25}},{A['mode'] - s0:.2f});
tl.fromTo("#cm-term",{{y:60,opacity:0}},{{y:0,opacity:1,duration:.35,ease:"power3.out"}},0.05);
tl.fromTo("#cm-cmd",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{A['opus2'] + 0.35 - A['slash'] + 0.15:.2f},ease:"steps(13)"}},{A['slash'] - s0 - 0.15:.2f});
tl.fromTo("#cm-ok",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.2,ease:"power2.out"}},{A['opus2'] - s0 + 0.15:.2f});
tl.fromTo("#cm-note",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.25,ease:"power3.out"}},{A['opus2'] - s0 + 0.35:.2f});
tl.fromTo("#cm-term",{{scale:1}},{{scale:1.04,duration:{A['opus2'] - A['slash'] + 0.4:.2f},ease:"power2.out"}},{A['slash'] - s0:.2f});
""")))

# 3. EXPLAINER (pip): Sonnet runs the loop; Opus lights up for hard parts; checklist; plan flies down
s0, s1 = A["now"] - 0.1, A["that"] - 0.12
checks = [("PLAN THE APPROACH", A["planning"]), ("AN ERROR THAT KEEPS COMING BACK", A["error"]), ("FINAL CHECK BEFORE DONE", A["final"])]
rows = "".join(
    f'<div id="ex-r{k}" style="position:absolute;left:0;top:{k * 96}px;width:900px;height:86px;border-radius:20px;background:#1B1C22;border:2px solid rgba(245,244,239,.1);">'
    f'<div id="ex-c{k}" style="position:absolute;left:18px;top:14px;width:60px;height:60px;border-radius:50%;background:#3DDC97;color:#0E2A1C;font-family:SegoeBlack;font-size:40px;line-height:58px;text-align:center;">✓</div>'
    f'<div style="position:absolute;left:100px;top:20px;font-family:SegoeBlack;font-size:{38 if len(t) < 24 else 33}px;color:#F5F4EF;">{t}</div></div>'
    for k, (t, _) in enumerate(checks))
js = [
    'tl.fromTo("#ex-son",{y:60,opacity:0},{y:0,opacity:1,duration:.35,ease:"power3.out"},0);',
    f'tl.fromTo("#ex-loop",{{opacity:0}},{{opacity:1,duration:.3}},{A["writes"] - s0 - 0.1:.2f});',
    f'tl.fromTo("#ex-spin",{{rotation:0}},{{rotation:720,duration:{s1 - s0:.2f},ease:"none"}},0);',
    f'tl.fromTo("#ex-w1",{{color:"rgba(245,244,239,.4)"}},{{color:"#C6F432",duration:.1}},{A["writes"] - s0:.2f});',
    f'tl.fromTo("#ex-w2",{{color:"rgba(245,244,239,.4)"}},{{color:"#C6F432",duration:.1}},{A["runs"] - s0:.2f});',
    f'tl.fromTo("#ex-opus",{{y:-40,opacity:0}},{{y:0,opacity:1,duration:.35,ease:"back.out(1.6)"}},{A["opus3"] - s0 - 0.1:.2f});',
    f'tl.fromTo("#ex-link",{{scaleY:0}},{{scaleY:1,duration:.3,ease:"power2.out"}},{A["opus3"] - s0 + 0.2:.2f});',
    f'tl.fromTo("#ex-hard",{{scale:.5,opacity:0}},{{scale:1,opacity:1,duration:.25,ease:"back.out(2)"}},{A["hard"] - s0 - 0.05:.2f});',
    # checklist replaces the 'hard parts' tag
    f'tl.to("#ex-hard",{{opacity:0,duration:.15}},{A["planning"] - s0 - 0.2:.2f});',
    f'tl.fromTo("#ex-list",{{opacity:0}},{{opacity:1,duration:.15}},{A["planning"] - s0 - 0.2:.2f});',
    f'tl.fromTo("#ex-adv",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:.2}},{A["planning"] - s0 - 0.15:.2f});',
    f'tl.fromTo("#ex-advdot",{{opacity:1}},{{opacity:.2,duration:.4,repeat:{int((A["opus4"] - A["planning"]) / 0.8)},yoyo:true}},{A["planning"] - s0:.2f});',
]
for k, (_, t) in enumerate(checks):
    r = t - s0
    js.append(f'tl.fromTo("#ex-r{k}",{{x:-80,opacity:0}},{{x:0,opacity:1,duration:.25,ease:"power3.out"}},{r - 0.12:.2f});')
    js.append(f'tl.fromTo("#ex-c{k}",{{scale:0}},{{scale:1,duration:.25,ease:"back.out(3)"}},{r + 0.4:.2f});')
js += [
    f'tl.to("#ex-list, #ex-adv",{{opacity:0,duration:.2}},{A["opus4"] - s0 - 0.25:.2f});',
    f'tl.fromTo("#ex-note",{{y:0,opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.25,ease:"back.out(2)"}},{A["opus4"] - s0:.2f});',
    f'tl.to("#ex-note",{{y:230,duration:.55,ease:"power2.inOut"}},{A["plan"] - s0 - 0.2:.2f});',
    f'tl.to("#ex-note",{{opacity:0,scale:.7,duration:.2}},{A["plan"] - s0 + 0.4:.2f});',
    f'tl.fromTo("#ex-son",{{boxShadow:"0 0 0 0 rgba(198,244,50,.7)"}},{{boxShadow:"0 0 0 36px rgba(198,244,50,0)",duration:.8,ease:"power1.out"}},{A["plan"] - s0 + 0.35:.2f});',
    f'tl.fromTo("#ex-go",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:.25,ease:"power3.out"}},{A["keeps"] - s0 - 0.1:.2f});',
]
scenes.append(("explain", s0, s1, scene("explain", f"""
<div id="ex-opus" class="node" style="left:200px;top:170px;width:680px;height:160px;background:#F5F4EF;color:#111113;">
  <div style="font-size:80px;line-height:110px;">OPUS</div><div style="font-family:SegoeBlack;font-size:28px;margin-top:-14px;color:#55544F;">ADVISOR · NO TOOLS</div></div>
<div id="ex-link" style="position:absolute;left:536px;top:330px;width:8px;height:130px;background:repeating-linear-gradient(#C6F432 0 18px,transparent 18px 32px);transform-origin:50% 0;"></div>
<div id="ex-hard" class="pill" style="left:600px;top:362px;background:#FFC531;">HARD PARTS ONLY</div>
<div id="ex-son" class="node" style="left:140px;top:460px;width:800px;height:250px;background:#1B1C22;border:3px solid #C6F432;color:#F5F4EF;">
  <div style="font-size:92px;line-height:150px;">SONNET</div>
  <div style="font-family:SegoeBlack;font-size:34px;margin-top:-22px;"><span style="color:rgba(245,244,239,.6)">DOES THE WORK:</span> <span id="ex-w1">WRITES</span> · <span id="ex-w2">RUNS</span></div>
  <div id="ex-loop" style="position:absolute;right:26px;top:26px;width:70px;height:70px;"><div id="ex-spin" style="width:70px;height:70px;border-radius:50%;border:7px solid #C6F432;border-right-color:transparent;"></div></div>
</div>
<div id="ex-adv" class="dark" style="left:140px;top:735px;width:800px;height:70px;border-radius:18px;"><div style="padding:16px 24px;font-size:30px;"><span id="ex-advdot" style="color:#C6F432">●</span> Advising · Opus</div></div>
<div id="ex-list" style="position:absolute;left:90px;top:825px;width:900px;height:300px;">{rows}</div>
<div id="ex-note" style="position:absolute;left:330px;top:300px;width:420px;height:120px;background:#C6F432;border-radius:18px;text-align:center;font-family:SegoeBlack;color:#111113;box-shadow:0 18px 40px rgba(0,0,0,.45);">
  <div style="font-size:44px;line-height:70px;">SHORT PLAN</div><div style="font-size:24px;margin-top:-10px;">plan · correction · stop</div></div>
<div id="ex-go" class="pill" style="left:140px;top:735px;background:#3DDC97;">SONNET KEEPS GOING →</div>
""", "\n".join(js))))

# 4. COST (full face): two bars above the head, no numbers
s0, s1 = A["that"] - 0.12, A["now2"] - 0.1
scenes.append(("cost", s0, s1, scene("cost", f"""
<div class="card" id="co-card" style="left:60px;top:180px;width:960px;height:330px;">
  <div style="position:absolute;left:36px;top:30px;font-family:SegoeBlack;font-size:32px;color:rgba(245,244,239,.65);">COST PER TASK <span style="font-size:24px;">(usually)</span></div>
  <div style="position:absolute;left:36px;top:96px;font-family:SegoeBlack;font-size:30px;">Opus the whole time</div>
  <div id="co-b1" style="position:absolute;left:36px;top:140px;width:880px;height:46px;border-radius:12px;background:#FF5A4E;transform-origin:0 50%;"></div>
  <div style="position:absolute;left:36px;top:210px;font-family:SegoeBlack;font-size:30px;">Sonnet + Opus advisor</div>
  <div id="co-b2" style="position:absolute;left:36px;top:254px;width:880px;height:46px;border-radius:12px;background:#C6F432;transform-origin:0 50%;"></div>
</div>
""", f"""
tl.fromTo("#co-card",{{y:-30,opacity:0}},{{y:0,opacity:1,duration:.3,ease:"power3.out"}},0.05);
tl.fromTo("#co-b1",{{scaleX:0}},{{scaleX:1,duration:.5,ease:"power2.out"}},{A['less'] - s0 - 0.2:.2f});
tl.fromTo("#co-b2",{{scaleX:0}},{{scaleX:.48,duration:.5,ease:"power2.out"}},{A['less'] - s0 + 0.2:.2f});
tl.to("#co-b1",{{scaleX:1.0,backgroundColor:"#FF5A4E",duration:.1}},{A['whole'] - s0:.2f});
tl.fromTo("#co-card",{{scale:1}},{{scale:1.03,duration:.12,yoyo:true,repeat:1}},{A['whole'] - s0:.2f});
""")))

# 5. CATCH (full face): slam, then "NO ASK = NO BOOST"
s0, s1 = A["now2"] - 0.1, A["so"] - 0.1
scenes.append(("catch", s0, s1, scene("catch", f"""
<div id="ca-slam" style="position:absolute;left:0;width:1080px;top:230px;text-align:center;">
  <span id="ca-sw" style="display:inline-block;font-family:'Archivo Black';font-size:150px;color:#111113;background:#FFC531;padding:0 40px 10px;border-radius:24px;">THE CATCH</span></div>
<div class="card" id="ca-card" style="left:90px;top:180px;width:900px;height:320px;">
  <div style="position:absolute;left:44px;top:34px;font-family:SegoeBlack;font-size:40px;color:#F5F4EF;">SONNET DECIDES WHEN TO ASK</div>
  <div id="ca-q" style="position:absolute;left:44px;top:110px;font-family:'Archivo Black';font-size:64px;color:rgba(245,244,239,.55);">NO ASK</div>
  <div id="ca-eq" style="position:absolute;left:345px;top:110px;font-family:'Archivo Black';font-size:64px;color:#F5F4EF;">=</div>
  <div id="ca-nb" style="position:absolute;left:420px;top:110px;font-family:'Archivo Black';font-size:64px;white-space:nowrap;color:#FF5A4E;">NO BOOST</div>
  <div style="position:absolute;left:44px;top:236px;font-family:SegoeBold;font-size:28px;color:rgba(245,244,239,.6);">It only helps when the executor consults it (Anthropic docs)</div>
</div>
""", f"""
tl.fromTo("#ca-sw",{{scale:1.8,opacity:0,rotation:-6}},{{scale:1,opacity:1,rotation:-3,duration:.28,ease:"back.out(2)"}},{A['catch'] - s0 - 0.2:.2f});
tl.set("#ca-slam",{{opacity:0}},{snap(A['sonnet2']) - s0:.3f});
tl.fromTo("#ca-card",{{y:-30,opacity:0}},{{y:0,opacity:1,duration:.3,ease:"power3.out"}},{A['sonnet2'] - s0 - 0.1:.2f});
tl.fromTo("#ca-q,#ca-eq",{{opacity:0}},{{opacity:1,duration:.2}},{A['never'] - s0 - 0.1:.2f});
tl.fromTo("#ca-nb",{{scale:.5,opacity:0}},{{scale:1,opacity:1,duration:.25,ease:"back.out(2)"}},{A['nothing'] - s0:.2f});
""")))

# 6. CONSULT (split): typing the instruction into the prompt
s0, s1 = A["so"] - 0.1, A["its2"] - 0.12
txt = "consult the advisor before you start"
scenes.append(("consult", s0, s1, scene("consult", f"""
<div class="pill" id="cs-p" style="left:60px;top:186px;">ON BIG TASKS</div>
<div class="dark" id="cs-term" style="left:40px;top:280px;width:1000px;height:560px;">
  {TERM_BAR}
  <div style="padding:34px 38px;">
    <div style="font-size:30px;color:rgba(245,244,239,.45);">model: Sonnet · advisor: Opus</div>
    <div style="font-size:30px;color:rgba(245,244,239,.75);margin-top:18px;">❯ refactor the payments module…</div>
    <div style="font-size:54px;line-height:1.25;margin-top:26px;"><span style="color:rgba(245,244,239,.5)">❯ </span><span id="cs-cmd" style="color:#C6F432;display:inline;">{txt}</span></div>
    <div id="cs-adv" style="font-size:34px;margin-top:34px;color:#C6F432;">● Advising · Opus</div>
  </div>
</div>
<div class="tag" style="left:44px;top:854px;font-size:24px;">ILLUSTRATION</div>
""", f"""
tl.fromTo("#cs-p",{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:.25,ease:"back.out(2)"}},{A['so'] - s0 + 0.3:.2f});
tl.fromTo("#cs-term",{{y:60,opacity:0}},{{y:0,opacity:1,duration:.35,ease:"power3.out"}},0.05);
tl.fromTo("#cs-cmd",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{A['its2'] - A['tell'] - 0.4:.2f},ease:"steps({len(txt)})"}},{A['tell'] - s0 - 0.05:.2f});
tl.fromTo("#cs-adv",{{opacity:0}},{{opacity:1,duration:.15}},{A['its2'] - s0 - 0.45:.2f});
""")))

# 7. EXPERIMENTAL (full face): status card + long vs quick
s0, s1 = A["its2"] - 0.12, A["comment"] - 0.1
scenes.append(("status", s0, s1, scene("status", f"""
<div class="card" id="st-card" style="left:60px;top:180px;width:960px;height:330px;">
  <div id="st-exp" style="position:absolute;left:36px;top:30px;font-family:SegoeBlack;font-size:34px;color:#111113;background:#FFC531;border-radius:12px;padding:4px 18px 8px;">EXPERIMENTAL · as of Nov 2026</div>
  <div id="st-l" style="position:absolute;left:36px;top:120px;width:430px;height:170px;border-radius:24px;background:#1E3326;border:3px solid #3DDC97;text-align:center;">
    <div style="font-family:'Archivo Black';font-size:52px;line-height:100px;color:#3DDC97;">LONG TASKS</div><div style="font-family:SegoeBlack;font-size:44px;color:#3DDC97;margin-top:-14px;">✓ shines</div></div>
  <div id="st-q" style="position:absolute;left:494px;top:120px;width:430px;height:170px;border-radius:24px;background:#3A1E1D;border:3px solid #FF5A4E;text-align:center;">
    <div style="font-family:'Archivo Black';font-size:52px;line-height:100px;color:#FF5A4E;">QUICK Qs</div><div style="font-family:SegoeBlack;font-size:44px;color:#FF5A4E;margin-top:-14px;">✗ little gain</div></div>
</div>
""", f"""
tl.fromTo("#st-card",{{y:-30,opacity:0}},{{y:0,opacity:1,duration:.3,ease:"power3.out"}},0.05);
tl.fromTo("#st-exp",{{scale:1.4,opacity:0}},{{scale:1,opacity:1,duration:.25,ease:"back.out(2)"}},{A['experimental'] - s0:.2f});
tl.fromTo("#st-l",{{x:-60,opacity:0}},{{x:0,opacity:1,duration:.25,ease:"power3.out"}},{A['long'] - s0 - 0.1:.2f});
tl.fromTo("#st-q",{{x:60,opacity:0}},{{x:0,opacity:1,duration:.25,ease:"power3.out"}},{A['quick'] - s0 - 0.1:.2f});
""")))

# 8. CTA (full face) + follow card on the hold
s0, s1 = A["comment"] - 0.1, DUR
scenes.append(("cta", s0, s1, scene("cta", f"""
<div id="ct-b" style="position:absolute;left:110px;top:180px;width:860px;height:270px;background:#F5F4EF;border-radius:40px;box-shadow:0 24px 60px rgba(0,0,0,.45);">
  <div style="position:absolute;left:0;width:860px;top:30px;text-align:center;font-family:SegoeBlack;font-size:50px;color:#111113;">COMMENT</div>
  <div id="ct-k" style="position:absolute;left:150px;top:104px;width:560px;height:130px;border-radius:24px;background:#C6F432;text-align:center;font-family:'Archivo Black';font-size:96px;line-height:124px;color:#111113;">ADVISOR</div>
</div>
<div id="ct-dm" style="position:absolute;left:0;width:1080px;top:476px;text-align:center;font-family:SegoeBlack;font-size:40px;color:#F5F4EF;"><span style="background:rgba(10,11,15,.86);padding:8px 22px 12px;border-radius:14px;">I’ll send you the setup</span></div>
<div id="ct-f" style="position:absolute;left:150px;top:220px;width:780px;height:150px;background:rgba(14,15,19,.92);border-radius:30px;border:2px solid rgba(245,244,239,.15);">
  <div style="position:absolute;left:36px;top:30px;font-family:SegoeBlack;font-size:40px;color:#F5F4EF;line-height:1.15;">Every Claude update,<br><span style="color:#C6F432">explained.</span></div>
  <div id="ct-btn" style="position:absolute;right:30px;top:40px;width:250px;height:70px;border-radius:16px;background:#C6F432;text-align:center;font-family:SegoeBlack;font-size:36px;line-height:66px;color:#111113;"><span id="ct-fo">Follow</span></div>
</div>
""", f"""
tl.fromTo("#ct-b",{{scale:.5,opacity:0,y:40}},{{scale:1,opacity:1,y:0,duration:.35,ease:"back.out(1.8)"}},0.05);
tl.fromTo("#ct-k",{{scale:1}},{{scale:1.08,duration:.35,yoyo:true,repeat:3,ease:"sine.inOut"}},.5);
tl.fromTo("#ct-dm",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.25}},{A['send'] - s0 - 0.2:.2f});
tl.to("#ct-b, #ct-dm",{{opacity:0,y:-30,duration:.25,ease:"power2.in"}},{VIDEO_END + 0.2 - s0:.2f});
tl.fromTo("#ct-f",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.3,ease:"power3.out"}},{VIDEO_END + 0.35 - s0:.2f});
tl.to("#ct-btn",{{backgroundColor:"#2A2B31",color:"#F5F4EF",duration:.15}},{VIDEO_END + 1.2 - s0:.2f});
tl.set("#ct-fo",{{textContent:"Following"}},{VIDEO_END + 1.2 - s0:.2f});
tl.fromTo("#ct-btn",{{scale:1}},{{scale:.92,duration:.08,yoyo:true,repeat:1}},{VIDEO_END + 1.15 - s0:.2f});
""")))

# ---------- camera ----------
# Layout switches are hard cuts on the scene's first frame plus a 0.18 s settle (scale 1.03 -> 1).
# A 0.34 s slide moves the whole frame for ~10 frames, which QA (and viewers) read as flashes.
SEG = [(snap(a) if a else a, snap(b), l) for a, b, l in SEG]
scenes = [(cid, snap(a) if a else a, snap(b), h) for cid, a, b, h in scenes]
cam, prev = [], None
for s, e, l in SEG:
    L = LAY[l]
    t0 = s
    cam.append(f'tl.set("#facemask",{{clipPath:"{L["clip"]}"}},{t0:.3f});')
    cam.append(f'tl.set("#pipframe",{{opacity:{1 if l == "pip" else 0}}},{t0:.3f});')
    cam.append(f'tl.set("#divider",{{opacity:{1 if l == "split" else 0}}},{t0:.3f});')
    if prev:
        sx = L["s"] * 1.03
        cam.append(f'tl.set("#facecam",{{x:{L["x"] - FACE_CX * L["s"] * 0.03:.1f},y:{L["y"] - FACE_CY * L["s"] * 0.03:.1f},scale:{sx:.3f}}},{t0:.3f});')
        cam.append(f'tl.to("#facecam",{{x:{L["x"]},y:{L["y"]},scale:{L["s"]},duration:0.18,ease:"power2.out"}},{t0 + 0.001:.3f});')
    else:
        cam.append(f'tl.set("#facecam",{{x:{L["x"]},y:{L["y"]},scale:{L["s"]}}},0);')
    prev = l


def punch(t, s, d=0.25, ease="power3.out", base=(0, 0, 1.0)):
    """Punch-in about the face. One that would overlap a take cut snaps onto the cut and lands
    instantly, so the cut and the zoom are one change instead of two back to back."""
    bx, by, bs = base
    cx, cy = FACE_CX * bs + bx, FACE_CY * bs + by
    sc = bs * s
    x, y = cx - FACE_CX * sc, cy - FACE_CY * sc
    near = [c for c in CUTS if t - 0.3 <= c <= t + max(d, 0.3)]
    if near and d <= 0.3:
        cam.append(f'tl.set("#facecam",{{x:{x:.1f},y:{y:.1f},scale:{sc:.3f}}},{near[0] - 0.0015:.3f});')
    else:
        cam.append(f'tl.to("#facecam",{{x:{x:.1f},y:{y:.1f},scale:{sc:.3f},duration:{d},ease:"{ease}"}},{t:.3f});')


punch(A["every"] - 0.1, 1.10)                       # hook

punch(A["whole"] - 0.08, 1.07)                      # "the whole time"
punch(A["catch"] - 0.12, 1.16)                      # "the catch"
punch(A["sonnet2"] - 0.08, 1.0, 0.2)
punch(A["nothing"] - 0.05, 1.08)                    # "anything extra"
punch(A["experimental"] - 0.05, 1.06)
punch(A["long"] - 0.05, 1.0, 0.2)
punch(A["comment"], 1.06, VIDEO_END - A["comment"], "none")
cam.append(f'tl.fromTo("#facehold",{{scale:1.0}},{{scale:1.09,duration:{DUR - VIDEO_END:.2f},ease:"none"}},{VIDEO_END:.3f});')

# ---------- SFX ----------
SFX = [
    ("whoosh.mp3", 0.0, 0.22), ("impact-bass-1.mp3", A["opus"] - 0.05, 0.42), ("whoosh-short.mp3", A["task"] - 0.1, 0.25),
    ("whoosh.mp3", A["claude"] - 0.3, 0.22), ("pop.mp3", A["claude"] + 0.1, 0.3),
    ("click.mp3", A["slash"] - 0.1, 0.32), ("click.mp3", A["slash"] + 0.35, 0.28), ("click.mp3", A["opus2"], 0.3), ("ping.mp3", A["opus2"] + 0.45, 0.3),
    ("whoosh.mp3", A["now"] - 0.3, 0.22), ("pop.mp3", A["sonnet"], 0.3), ("riser_tail.wav", A["opus3"] - 0.1, 0.25), ("pop.mp3", A["hard"], 0.3),
    ("tick.wav", A["planning"] + 0.4, 0.4), ("tick.wav", A["error"] + 0.4, 0.4), ("tick.wav", A["final"] + 0.4, 0.4),
    ("whoosh-short.mp3", A["plan"] - 0.2, 0.25), ("chime.mp3", A["plan"] + 0.35, 0.3),
    ("whoosh.mp3", A["that"] - 0.3, 0.22), ("pop.mp3", A["less"], 0.28), ("impact-bass-2.mp3", A["whole"], 0.32),
    ("riser.wav", A["catch"] - 2.3, 0.28), ("impact.wav", A["catch"] - 0.15, 0.4),
    ("pop.mp3", A["sonnet2"], 0.28), ("error.mp3", A["nothing"] + 0.5, 0.25),
    ("whoosh.mp3", A["so"] - 0.3, 0.22), ("click.mp3", A["tell"], 0.3), ("click.mp3", A["consult"] + 0.3, 0.28), ("click.mp3", A["consult"] + 0.8, 0.28),
    ("whoosh.mp3", A["its2"] - 0.3, 0.22), ("pop.mp3", A["experimental"], 0.3), ("ping.mp3", A["long"], 0.28), ("error.mp3", A["quick"], 0.2),
    ("notification.mp3", A["comment"] - 0.05, 0.35), ("pop.mp3", VIDEO_END + 0.35, 0.3), ("click.mp3", VIDEO_END + 1.15, 0.35),
]
_d = {}


def sdur(f):
    if f not in _d:
        _d[f] = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                               os.path.join(HERE, "assets", "sfx", f)]).decode().strip())
    return _d[f]


sfx_html = "\n".join(
    f'<audio id="sfx{k}" class="clip" src="assets/sfx/{f}" data-start="{max(0, t):.3f}" data-duration="{min(sdur(f), DUR - max(0, t)):.3f}" data-volume="{v}" data-track-index="{20 + k}"></audio>'
    for k, (f, t, v) in enumerate(SFX))

hosts = "\n".join(
    f'<div id="{cid}" class="clip" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{s:.3f}" data-duration="{e - s:.3f}" data-track-index="{3 + k % 2}" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:10"></div>'
    for k, (cid, s, e, _) in enumerate(scenes))

INDEX = f"""<!doctype html>
<html lang="en" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box;}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#0D0E12;}}
#root{{width:100%;height:100%;position:relative;overflow:hidden;}}
#bg{{position:absolute;inset:0;background:radial-gradient(1200px 900px at 50% 30%,#1A1C24 0%,#0D0E12 70%);}}
#grid{{position:absolute;inset:0;background-image:linear-gradient(rgba(245,244,239,.035) 2px,transparent 2px),linear-gradient(90deg,rgba(245,244,239,.035) 2px,transparent 2px);background-size:60px 60px;}}
#facemask{{position:absolute;inset:0;overflow:hidden;z-index:2;}}
#facecam{{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0;}}
#face,#facehold{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;}}
#facehold{{transform-origin:{FACE_CX:.0f}px {FACE_CY:.0f}px;}}
#pipframe{{position:absolute;left:44px;top:1126px;width:308px;height:388px;border:5px solid #F5F4EF;border-radius:40px;z-index:3;opacity:0;box-shadow:0 20px 50px rgba(0,0,0,.6);}}
#divider{{position:absolute;left:0;top:1050px;width:1080px;height:8px;background:#C6F432;z-index:3;opacity:0;}}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
  <div id="bg"></div><div id="grid"></div>
  <div id="facemask"><div id="facecam">
    <video id="face" class="clip" src="assets/footage/face.mp4" playsinline data-has-audio="true" data-volume="1" data-start="0" data-duration="{VIDEO_END}" data-track-index="0"></video>
    <img id="facehold" class="clip" src="assets/footage/face_last.jpg" data-start="{VIDEO_END - 0.04:.3f}" data-duration="{DUR - VIDEO_END + 0.04:.3f}" data-track-index="1" />
  </div></div>
  <div id="pipframe"></div>
  <div id="divider"></div>
{hosts}
  <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}" data-track-index="2" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:20"></div>
  <audio id="bgm" class="clip" src="assets/bgm/bed.mp3" data-start="0" data-duration="{DUR}" data-volume="0.09" data-track-index="9"></audio>
{sfx_html}
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(cam)}
window.__timelines["main"]=tl;
</script>
</body>
</html>"""

os.makedirs(os.path.join(HERE, "compositions"), exist_ok=True)
for cid, s, e, h in scenes:
    open(os.path.join(HERE, "compositions", f"{cid}.html"), "w", encoding="utf-8").write(h)
open(os.path.join(HERE, "compositions", "captions.html"), "w", encoding="utf-8").write(CAPTIONS)
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(INDEX)
storyboard = [{"beat": cid, "start": round(s, 2), "end": round(e, 2), "layout": layout_at((s + e) / 2)} for cid, s, e, _ in scenes]
json.dump({"anchors": A, "segments": SEG, "storyboard": storyboard, "groups": [[w["text"] for w in g] for g in groups]},
          open(os.path.join(HERE, "..", "project", "storyboard.json"), "w"), indent=1)
print("scenes:", [(c, round(s, 2), round(e, 2)) for c, s, e, _ in scenes])
print("caption groups:", len(groups))
