// Builds index.html + compositions/*.html for DD000 (Series B pilot; template for Series B) from assets/vo/words.json.
// Every animation is anchored to the word the voice says it on. Re-run after any VO change:
//   node build.mjs
import fs from "fs";

const W = JSON.parse(fs.readFileSync("assets/vo/words.json", "utf8"));
const VO_DUR = Number(fs.readFileSync("assets/vo/duration.txt", "utf8"));
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9.']/g, "").replace(/\.$/, "");
let cursor = 0;
/** start time of the first word of `phrase`, searching forward from the last match */
function at(phrase, { end = false } = {}) {
  const p = phrase.split(/\s+/).map(norm);
  for (let i = cursor; i <= W.length - p.length; i++) {
    if (p.every((w, k) => norm(W[i + k].text) === w)) {
      cursor = i + 1;
      return +(end ? W[i + p.length - 1].end : W[i].start).toFixed(3);
    }
  }
  throw new Error(`phrase not found after word ${cursor}: "${phrase}"`);
}
const r = (n) => +n.toFixed(3);


// ---------- anchors (absolute seconds) ----------
const A = {};
A.never = at("never knows");
A.so = at("So what");
A.hash = at("A hash");
A.hunter = at("hunter2 goes");
A.scramble = at("fixed scramble");
A.same = at("Same input");
A.noway = at("no way back");
A.but = at("But everyone");
A.samehash = at("same hash");
A.attack = at("Attackers");
A.rainbow = at("Rainbow tables");
A.fix1 = at("Fix one");
A.random = at("Random bytes");
A.stored = at("stored right");
A.samepw = at("Same password");
A.tables = at("The tables");
A.useless = at("useless");
A.fix2 = at("Fix two");
A.gpu = at("gaming GPU");
A.billion = at("164 billion");
A.bcrypt = at("Bcrypt");
A.k184 = at("184,000");
A.who = at("Who uses");
A.owasp = at("OWASP's");
A.argon = at("Argon2id");
A.memory = at("burn memory");
A.never2 = at("Never store");
A.store2 = at("Store salted");
A.follow = at("Follow");
const END = r(VO_DUR + 1.6);

// scene ids reuse the template's file names (trap = hash table, trace = speed, signal = spotlight)
const S = [
  { id: "hook", start: 0, end: r(A.hash - 0.2) },
  { id: "trap", start: r(A.hash - 0.2), end: r(A.fix2 - 0.2) },
  { id: "trace", start: r(A.fix2 - 0.2), end: r(A.who - 0.2) },
  { id: "signal", start: r(A.who - 0.2), end: r(A.never2 - 0.2) },
  { id: "cta", start: r(A.never2 - 0.2), end: END },
];

// ---------- shared scene pieces ----------
const FONT = `@font-face{font-family:"Kalam";src:url("assets/fonts/Kalam-Bold.ttf");font-weight:700;}`;
const BASE_CSS = `
#root{position:absolute;inset:0;font-family:"Kalam",cursive;color:#1C2330;}
.hand{position:absolute;font-family:"Kalam",cursive;font-weight:700;line-height:1.15;white-space:nowrap;}
.blk{position:absolute;font-family:"Archivo Black",sans-serif;line-height:1.02;letter-spacing:-0.01em;}
.red{color:#D23A2E;}
.acc{color:#1F5FD1;}
.sticky{position:absolute;background:#FFD84D;box-shadow:0 10px 18px rgba(28,35,48,.18),0 1px 0 rgba(28,35,48,.08);}
.wipe{position:absolute;left:0;right:0;top:150px;height:1440px;background:#F3F4F1;}
.eraser{position:absolute;top:150px;left:0;width:230px;height:1220px;}
svg.ink{position:absolute;left:0;top:0;overflow:visible;}
`;
// helpers injected into every scene script; `t` values are scene-local seconds
const HELPERS = `
const tl = gsap.timeline({ paused: true });
const write = (sel, t, d) => tl.fromTo(sel, { clipPath: "inset(-20% 103% -20% -2%)" }, { clipPath: "inset(-20% -4% -20% -2%)", duration: d, ease: "none" }, t);
const draw = (sel, t, d) => { tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: 0.01 }, t); tl.fromTo(sel, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: d, ease: "power2.inOut" }, t); };
const slap = (sel, t, rot) => { tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: 0.06 }, t); tl.fromTo(sel, { scale: 1.14, rotation: rot + 3 }, { scale: 1, rotation: rot, duration: 0.42, ease: "back.out(1.7)" }, t); };
const out = (sel, t) => tl.to(sel, { opacity: 0, duration: 0.14, ease: "power2.in" }, t);
`;
const wipeMarkup = (p) => `
  <div class="wipe" id="${p}-wipe" data-layout-ignore></div>
  <svg class="eraser" id="${p}-eraser" viewBox="0 0 230 1220" data-layout-ignore>
    <rect x="40" y="0" width="150" height="1220" rx="18" fill="#2B2F36"/>
    <rect x="40" y="0" width="34" height="1220" rx="10" fill="#5A4636"/>
    <rect x="58" y="40" width="10" height="1140" fill="#7B6450"/>
  </svg>`;
// eraser sweeps left→right over the last 0.5 s of the scene, the board-coloured wipe follows it
const wipeTweens = (p, dur) => `
tl.fromTo("#${p}-wipe", { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: 0.46, ease: "power2.inOut" }, ${r(dur - 0.5)});
tl.fromTo("#${p}-eraser", { x: -260, opacity: 1 }, { x: 1120, duration: 0.46, ease: "power2.inOut" }, ${r(dur - 0.5)});
tl.set("#${p}-eraser", { opacity: 0 }, ${r(dur - 0.03)});
tl.set("#${p}-wipe", { clipPath: "inset(0 100% 0 0)" }, 0);
tl.set("#${p}-eraser", { x: -260 }, 0);`;

function scene(s, body, script, { wipe = true } = {}) {
  const dur = r(s.end - s.start);
  const html = `<template>
<style>${FONT}${BASE_CSS}${s.css || ""}</style>
<div id="root" data-composition-id="${s.id}" data-width="1080" data-height="1920">
${body}
${wipe ? wipeMarkup(s.id) : ""}
</div>
<script>
${HELPERS}
${script}
${wipe ? wipeTweens(s.id, dur) : ""}
window.__timelines["${s.id}"] = tl;
</script>
</template>
`;
  fs.writeFileSync(`compositions/${s.id}.html`, html);
}
const L = (abs, s) => r(abs - s.start); // absolute → scene-local

fs.mkdirSync("compositions", { recursive: true });

const HIDE = (ids) => ids.map((q) => `tl.set("${q}", { clipPath: "inset(-20% 103% -20% -2%)" }, 0);`).join("\n");

// ---------- 1 HOOK ----------
{
  const s = S[0];
  s.css = `#h-head{left:70px;top:196px;font-size:54px;}
#h-sticky{left:120px;top:350px;width:800px;height:560px;transform:rotate(1.5deg);}
#h-l1{left:56px;top:60px;font-size:84px;}
#h-l2{left:60px;top:430px;font-size:42px;opacity:.75;}
#h-q{left:70px;top:1010px;font-size:80px;}`;
  scene(
    s,
    `<div class="hand" id="h-head">DEEP DIVES · #00</div>
  <svg class="ink" width="1080" height="1920" data-layout-ignore><path id="h-under" pathLength="1" stroke-dasharray="1" d="M72 270 C 260 262, 440 276, 600 266" stroke="#1C2330" stroke-width="6" fill="none" stroke-linecap="round"/></svg>
  <div class="sticky" id="h-sticky">
    <div class="blk" id="h-l1">THE SITE<br>NEVER KNEW<br>YOUR <span class="acc">PASSWORD.</span></div>
    <div class="hand" id="h-l2">(if it was built right)</div>
  </div>
  <div class="hand" id="h-q">So what does it store?</div>`,
    `tl.set("#h-under", { strokeDashoffset: 0 }, 0);
write("#h-l2", ${L(A.never + 0.3, s)}, 0.5);
write("#h-q", ${L(A.so, s)}, 0.6);
${HIDE(["#h-l2", "#h-q"])}`,
  );
}

// ---------- 2 HASH → RAINBOW TABLE → SALT (one table that grows) ----------
{
  const s = S[1];
  const rowY = { a: 640, b: 760 };
  s.css = `#p-in{left:70px;top:218px;font-size:72px;}
#p-fn{left:470px;top:228px;font-size:50px;}
#p-out{left:790px;top:226px;font-size:58px;}
#p-n1{left:70px;top:370px;font-size:42px;}
#p-n2{left:560px;top:370px;font-size:42px;}
.th{top:520px;font-size:40px;opacity:.7;}
.td{font-size:56px;}
.tdh{font-size:52px;}
#q-note{left:70px;top:850px;font-size:34px;opacity:.7;}
#q-note2{left:70px;top:850px;font-size:34px;opacity:.7;}
#q-sticky{left:300px;top:930px;width:640px;height:210px;transform:rotate(-1.5deg);}
#q-s1{left:34px;top:26px;font-size:46px;}
#q-s2{left:34px;top:112px;font-size:46px;}`;
  scene(
    s,
    `<div class="hand" id="p-in">hunter2</div>
  <div class="blk" id="p-fn">hash()</div>
  <div class="hand" id="p-out">f52f…</div>
  <div class="hand" id="p-n1">same in → same out</div>
  <div class="hand" id="p-n2">no way back</div>
  <div class="hand th" id="q-h1" style="left:70px">user</div>
  <div class="hand th" id="q-h2" style="left:330px">salt</div>
  <div class="hand th" id="q-h3" style="left:560px">stored hash</div>
  <div class="hand td" id="q-ua" style="left:70px;top:${rowY.a - 40}px">alice</div>
  <div class="hand td" id="q-ub" style="left:70px;top:${rowY.b - 40}px">bob</div>
  <div class="hand td acc" id="q-sa" style="left:330px;top:${rowY.a - 40}px">k9Qz</div>
  <div class="hand td acc" id="q-sb" style="left:330px;top:${rowY.b - 40}px">R2xb</div>
  <div class="hand tdh" id="q-ha" style="left:560px;top:${rowY.a - 38}px">f52fbd32…</div>
  <div class="hand tdh" id="q-hb" style="left:560px;top:${rowY.b - 38}px">f52fbd32…</div>
  <div class="hand tdh" id="q-ha2" style="left:560px;top:${rowY.a - 38}px">eab8b693…</div>
  <div class="hand tdh" id="q-hb2" style="left:560px;top:${rowY.b - 38}px">7884e5e1…</div>
  <div class="hand" id="q-note">both picked hunter2</div>
  <div class="hand" id="q-note2">salted rows: SHA-256(salt + pw), for illustration</div>
  <svg class="ink" width="1080" height="1920" data-layout-ignore>
    <path id="p-a1" pathLength="1" stroke-dasharray="1" d="M352 268 C 380 262, 410 266, 440 268 M418 248 L442 268 L418 290" stroke="#1C2330" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <rect id="p-box" x="452" y="206" width="260" height="120" rx="14" pathLength="1" stroke-dasharray="1" stroke="#1C2330" stroke-width="7" fill="none"/>
    <path id="p-a2" pathLength="1" stroke-dasharray="1" d="M722 268 C 740 262, 760 266, 778 268 M756 248 L780 268 L756 290" stroke="#1C2330" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <path id="q-rule" pathLength="1" stroke-dasharray="1" d="M70 586 C 380 580, 680 590, 950 584" stroke="#1C2330" stroke-width="5" fill="none" stroke-linecap="round"/>
    <path id="q-loop" pathLength="1" stroke-dasharray="1" d="M560 600 C 700 588, 900 590, 930 640 C 960 720, 920 812, 760 820 C 620 828, 540 800, 538 730 C 536 660, 548 612, 600 600" stroke="#D23A2E" stroke-width="8" fill="none" stroke-linecap="round"/>
    <path id="q-sc" pathLength="1" stroke-dasharray="1" d="M312 548 C 300 506, 350 490, 410 494 C 470 500, 470 552, 420 562 C 380 570, 320 566, 316 540" stroke="#1F5FD1" stroke-width="6" fill="none" stroke-linecap="round"/>
  </svg>
  <div class="sticky" id="q-sticky">
    <div class="blk" id="q-s1">RAINBOW TABLE</div>
    <div class="hand" id="q-s2">f52fbd32… = hunter2</div>
    <svg class="ink" width="640" height="210" data-layout-ignore><path id="q-strike" pathLength="1" stroke-dasharray="1" d="M20 140 C 200 100, 420 120, 620 60" stroke="#D23A2E" stroke-width="12" fill="none" stroke-linecap="round"/></svg>
  </div>`,
    `// the pipeline: password → hash() → digest
write("#p-in", ${L(A.hunter, s)}, 0.4);
draw("#p-a1", ${L(A.hunter + 0.35, s)}, 0.25);
draw("#p-box", ${L(A.hunter + 0.5, s)}, 0.4); write("#p-fn", ${L(A.hunter + 0.6, s)}, 0.35);
draw("#p-a2", ${L(A.scramble, s)}, 0.25); write("#p-out", ${L(A.scramble + 0.2, s)}, 0.35);
write("#p-n1", ${L(A.same, s)}, 0.6);
write("#p-n2", ${L(A.noway, s)}, 0.45);
// the users table: same password → same stored hash
write("#q-h1", ${L(A.same + 0.7, s)}, 0.2); write("#q-h3", ${L(A.same + 0.8, s)}, 0.35);
draw("#q-rule", ${L(A.same + 0.9, s)}, 0.4);
write("#q-ua", ${L(A.but + 0.2, s)}, 0.25); write("#q-ub", ${L(A.but + 0.45, s)}, 0.2);
write("#q-ha", ${L(A.samehash - 0.5, s)}, 0.35); write("#q-hb", ${L(A.samehash - 0.2, s)}, 0.35);
write("#q-note", ${L(A.samehash - 0.1, s)}, 0.4);
draw("#q-loop", ${L(A.samehash + 0.2, s)}, 0.55);
slap("#q-sticky", ${L(A.attack + 0.2, s)}, -1.5);
write("#q-s1", ${L(A.attack + 0.35, s)}, 0.35);
write("#q-s2", ${L(A.rainbow, s)}, 0.5);
// fix 1: a salt per user; same password, different hashes; the table is useless
out("#q-loop", ${L(A.fix1, s)}); out("#q-note", ${L(A.fix1, s)});
write("#q-h2", ${L(A.fix1 + 0.1, s)}, 0.25); draw("#q-sc", ${L(A.fix1 + 0.3, s)}, 0.4);
write("#q-sa", ${L(A.random, s)}, 0.3); write("#q-sb", ${L(A.random + 0.35, s)}, 0.3);
out("#q-ha", ${L(A.samepw - 0.15, s)}); out("#q-hb", ${L(A.samepw - 0.15, s)});
write("#q-ha2", ${L(A.samepw, s)}, 0.35); write("#q-hb2", ${L(A.samepw + 0.4, s)}, 0.35);
write("#q-note2", ${L(A.samepw + 0.5, s)}, 0.6);
draw("#q-strike", ${L(A.tables, s)}, 0.3);
tl.set("#q-sticky", { opacity: 0 }, 0);
${HIDE(["#p-in", "#p-fn", "#p-out", "#p-n1", "#p-n2", "#q-h1", "#q-h2", "#q-h3", "#q-ua", "#q-ub", "#q-sa", "#q-sb", "#q-ha", "#q-hb", "#q-ha2", "#q-hb2", "#q-note", "#q-note2", "#q-s1", "#q-s2"])}`,
  );
}

// ---------- 3 SPEED: fast hash vs slow hash ----------
{
  const s = S[2];
  s.css = `#v-head{left:70px;top:196px;font-size:66px;}
#v-note{left:70px;top:300px;font-size:32px;opacity:.65;}
#v-l1{left:70px;top:410px;font-size:54px;}
#v-n1{left:70px;top:590px;font-size:92px;}
#v-l2{left:70px;top:770px;font-size:54px;}
#v-arrow{left:120px;top:858px;font-size:40px;}
#v-n2{left:70px;top:950px;font-size:92px;}
#v-x{left:70px;top:1095px;font-size:42px;}`;
  scene(
    s,
    `<div class="hand" id="v-head">Fix ②: make it slow</div>
  <div class="hand" id="v-note">guesses per second · 1× RTX 4090 · hashcat 6.2.6</div>
  <div class="hand" id="v-l1">MD5 (fast hash)</div>
  <div class="blk" id="v-n1">164 billion/s</div>
  <div class="hand" id="v-l2">bcrypt (cost 5)</div>
  <div class="hand acc" id="v-arrow">← that dot is the bar</div>
  <div class="blk acc" id="v-n2">184 thousand/s</div>
  <div class="hand" id="v-x">≈ 890,000× fewer guesses</div>
  <svg class="ink" width="1080" height="1920" data-layout-ignore>
    <defs><pattern id="vh" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="14" fill="#1C2330" fill-opacity=".55"/></pattern></defs>
    <rect id="v-b1" x="70" y="490" width="870" height="76" rx="8" pathLength="1" stroke-dasharray="1" stroke="#1C2330" stroke-width="5" fill="url(#vh)" fill-opacity="0"/>
    <rect id="v-b2" x="70" y="852" width="10" height="64" rx="4" fill="#1F5FD1" opacity="0"/>
  </svg>`,
    `write("#v-head", 0.02, 0.4);
write("#v-note", ${L(A.gpu, s)}, 0.6);
write("#v-l1", ${L(A.billion - 0.5, s)}, 0.35);
draw("#v-b1", ${L(A.billion - 0.2, s)}, 0.6);
tl.fromTo("#v-b1", { attr: { "fill-opacity": 0 } }, { attr: { "fill-opacity": 1 }, duration: 0.25 }, ${L(A.billion + 0.4, s)});
write("#v-n1", ${L(A.billion, s)}, 0.5);
write("#v-l2", ${L(A.bcrypt, s)}, 0.4);
tl.fromTo("#v-b2", { opacity: 0 }, { opacity: 1, duration: 0.05 }, ${L(A.bcrypt + 0.35, s)});
write("#v-arrow", ${L(A.bcrypt + 0.45, s)}, 0.4);
write("#v-n2", ${L(A.k184, s)}, 0.5);
write("#v-x", ${L(A.bcrypt + 1.1, s)}, 0.5);
${HIDE(["#v-head", "#v-note", "#v-l1", "#v-n1", "#v-l2", "#v-arrow", "#v-n2", "#v-x"])}`,
  );
}

// ---------- 4 SPOTLIGHT ----------
{
  const s = S[3];
  s.css = `#o-head{left:70px;top:210px;font-size:64px;}
#o-big{left:64px;top:360px;font-size:150px;}
#o-l1{left:74px;top:560px;font-size:50px;}
#o-l2{left:74px;top:700px;font-size:46px;}
#o-l3{left:74px;top:790px;font-size:42px;}
#o-l4{left:74px;top:920px;font-size:38px;opacity:.7;}`;
  scene(
    s,
    `<div class="hand" id="o-head">Who uses this today?</div>
  <div class="blk acc" id="o-big">Argon2id</div>
  <div class="hand" id="o-l1">OWASP's #1 pick for passwords</div>
  <div class="hand" id="o-l2">min: 19 MiB memory · 2 passes</div>
  <div class="hand" id="o-l3">memory-hard → costly to brute-force</div>
  <div class="hand" id="o-l4">then: scrypt → bcrypt (legacy)</div>
  <svg class="ink" width="1080" height="1920" data-layout-ignore>
    <path id="o-u" pathLength="1" stroke-dasharray="1" d="M70 652 C 320 642, 640 656, 930 646" stroke="#1C2330" stroke-width="5" fill="none" stroke-linecap="round"/>
  </svg>`,
    `write("#o-head", 0.02, 0.4);
write("#o-l1", ${L(A.owasp, s)}, 0.6);
write("#o-big", ${L(A.argon, s)}, 0.6);
draw("#o-u", ${L(A.argon + 0.5, s)}, 0.4);
write("#o-l2", ${L(A.argon + 0.9, s)}, 0.55);
write("#o-l3", ${L(A.memory - 0.25, s)}, 0.5);
write("#o-l4", ${L(A.memory - 0.05, s)}, 0.35);
${HIDE(["#o-head", "#o-big", "#o-l1", "#o-l2", "#o-l3", "#o-l4"])}`,
  );
}

// ---------- 5 CTA ----------
{
  const s = S[4];
  s.css = `#e-a{left:70px;top:250px;font-size:96px;width:920px;white-space:normal;}
#e-b{left:70px;top:520px;font-size:96px;width:920px;white-space:normal;}
#e-sticky{left:110px;top:768px;width:820px;height:380px;transform:rotate(1.5deg);}
#e-logo{position:absolute;left:36px;top:28px;width:132px;height:132px;}
#e-h{left:188px;top:66px;font-size:54px;}
#e-f{left:44px;top:186px;font-size:44px;}
#e-n{left:44px;top:246px;font-size:46px;width:740px;}`;
  scene(
    s,
    `<div class="blk" id="e-a">Never store passwords.</div>
  <div class="blk" id="e-b">Store <span class="acc">salted, slow</span> hashes.</div>
  <div class="sticky" id="e-sticky">
    <img id="e-logo" src="assets/brand/brand-mark.png" alt="YourBrand logo">
    <div class="blk" id="e-h">@yourhandle</div>
    <div class="hand" id="e-f">Follow for the next deep dive:</div>
    <div class="blk" id="e-n">why your page is blank for 2 s</div>
  </div>`,
    `write("#e-a", 0.05, 0.7);
write("#e-b", ${L(A.store2, s)}, 0.8);
slap("#e-sticky", ${L(A.follow - 0.1, s)}, 1.5);
tl.fromTo("#e-logo", { scale: 0, rotation: -25 }, { scale: 1, rotation: 0, duration: 0.45, ease: "back.out(2)" }, ${L(A.follow + 0.15, s)});
write("#e-h", ${L(A.follow + 0.3, s)}, 0.45);
tl.set("#e-h", { clipPath: "inset(-20% 103% -20% -2%)" }, 0);
tl.set("#e-sticky", { opacity: 0 }, 0);
${HIDE(["#e-a", "#e-b"])}`,
    { wipe: false },
  );
}

// ---------- CAPTIONS (3–4 word groups, one at a time) ----------
{
  const groups = [];
  let g = [];
  W.forEach((w, i) => {
    g.push(w);
    const next = W[i + 1];
    const brk = !next || g.length >= 4 || /[.,?!:]$/.test(w.text) || next.start - w.end > 0.15;
    if (brk) { groups.push(g); g = []; }
  });
  const css = `${BASE_CSS}
.cap{position:absolute;left:0;right:0;top:1214px;text-align:center;font-family:"Archivo Black",sans-serif;font-size:58px;color:#1C2330;opacity:0;}`;
  const body = groups.map((gr, i) => `<div class="cap" id="cap${i}">${gr.map((w) => w.text).join(" ")}</div>`).join("\n");
  const tw = groups
    .map((gr, i) => {
      const a = Math.max(0.12, gr[0].start - 0.04), b = (groups[i + 1] ? Math.min(gr.at(-1).end + 0.12, groups[i + 1][0].start - 0.05) : gr.at(-1).end + 0.4);
      return `tl.set("#cap${i}", { opacity: 1, visibility: "visible" }, ${r(a)}); tl.set("#cap${i}", { opacity: 0, visibility: "hidden" }, ${r(b)});`;
    })
    .join("\n");
  fs.writeFileSync(
    "compositions/captions.html",
    `<template>
<style>${css}</style>
<div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
${body}
</div>
<script>
const tl = gsap.timeline({ paused: true });
${tw}
window.__timelines["captions"] = tl;
</script>
</template>
`,
  );
}


// ---------- AUDIO + ROOT ----------
const sfx = [];
const pop = (t, id) => sfx.push(`<audio id="${id}" class="clip" src="assets/sfx/pop.mp3" data-start="${r(t)}" data-duration="0.6" data-track-index="12" data-volume="0.5"></audio>`);
const swoosh = (t, id, f) => sfx.push(`<audio id="${id}" class="clip" src="assets/sfx/${f}" data-start="${r(t)}" data-duration="0.57" data-track-index="13" data-volume="0.35"></audio>`);
pop(A.attack + 0.12, "sfx-pop1");
pop(A.follow - 0.18, "sfx-pop2");
["whoosh-short.mp3", "whoosh.mp3", "whoosh-short.mp3", "whoosh.mp3"].forEach((f, i) => swoosh(S[i].end - 0.46, `sfx-wipe${i}`, f));

const hosts = S.map((s, i) => `<div id="${s.id}" data-composition-id="${s.id}" data-composition-src="compositions/${s.id}.html" data-start="${s.start}" data-duration="${r(s.end - s.start)}" data-track-index="${i + 1}" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:${i + 2}"></div>`).join("\n      ");

fs.writeFileSync(
  "index.html",
  `<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      ${FONT}
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #F3F4F1; }
      #root { width: 100%; height: 100%; position: relative; }
      #board { position: absolute; inset: 0; background:
        radial-gradient(ellipse 420px 160px at 760px 640px, rgba(28,35,48,.016), transparent 70%),
        radial-gradient(ellipse 360px 120px at 260px 1100px, rgba(28,35,48,.014), transparent 70%),
        radial-gradient(ellipse 300px 90px at 640px 260px, rgba(28,35,48,.012), transparent 70%),
        #F3F4F1; }
      #tray { position: absolute; left: 0; right: 0; top: 1620px; height: 300px; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${END}" data-width="1080" data-height="1920">
      <div id="board" data-layout-ignore></div>
      <svg id="tray" viewBox="0 0 1080 300" data-layout-ignore>
        <rect x="0" y="40" width="1080" height="26" fill="#C9CDD2"/><rect x="0" y="62" width="1080" height="10" fill="#9EA4AB"/>
        <rect x="120" y="14" width="260" height="30" rx="12" fill="#1C2330"/><rect x="380" y="20" width="40" height="18" rx="6" fill="#1C2330"/>
        <rect x="470" y="14" width="260" height="30" rx="12" fill="#D23A2E"/><rect x="730" y="20" width="40" height="18" rx="6" fill="#D23A2E"/>
        <rect x="800" y="14" width="200" height="30" rx="12" fill="#1F5FD1"/>
      </svg>
      ${hosts}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="${END}" data-track-index="8" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:20"></div>
      <audio id="vo" class="clip" src="assets/vo/vo.wav" data-start="0" data-track-index="10" data-volume="1"></audio>
      <audio id="bgm" class="clip" src="assets/bgm/bed.mp3" data-start="0" data-duration="${END}" data-track-index="11" data-volume="0.14" data-fade-in="0.4" data-fade-out="1.4"></audio>
      ${sfx.join("\n      ")}
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      window.__timelines["main"] = gsap.timeline({ paused: true });
    </script>
  </body>
</html>
`,
);
console.log(JSON.stringify({ END, scenes: S, anchors: A }, null, 0));
