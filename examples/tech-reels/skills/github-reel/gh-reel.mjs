#!/usr/bin/env node
// github-reel: builds a GitHub-style HyperFrames reel from a JSON content file.
//   cd reels/<id> && node ../../.claude/skills/github-reel/gh-reel.mjs reel.json
// Reads assets/vo/words.json + assets/vo/duration.txt from the current folder, writes
// index.html + compositions/*.html there. Every element is anchored to a spoken phrase.
// Look: Primer-like dark UI, system font. Branding is the account's own; no GitHub logo or Octocat.
import fs from "fs";
import path from "path";

const SPEC = JSON.parse(fs.readFileSync(process.argv[2] || "reel.json", "utf8"));
const W = JSON.parse(fs.readFileSync("assets/vo/words.json", "utf8"));
const VO_DUR = Number(fs.readFileSync("assets/vo/duration.txt", "utf8"));
const r = (n) => +(+n).toFixed(3);
const CUT = 0.12;

// ---------- anchors ----------
// "phrase" → start of its first word, searching forward from the last match (a repeated identical phrase
// resolves to the same word, so a card can share its scene's anchor). A number is absolute seconds.
// { "at": "phrase", "dt": 0.3 } adds an offset.
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9.']/g, "").replace(/\.$/, "");
let cursor = 0;
function resolve(at, dt = 0) {
  if (typeof at === "number") return r(at + dt);
  const p = String(at).split(/\s+/).map(norm);
  for (let i = cursor; i <= W.length - p.length; i++) {
    if (p.every((w, k) => norm(W[i + k].text) === w)) { cursor = i; return r(W[i].start + dt); }
  }
  throw new Error(`phrase not found after word ${cursor} ("${W[cursor]?.text}"): "${at}"`);
}
const T = (o, fallback) => (o && o.at !== undefined ? resolve(o.at, o.dt || 0) : fallback);

// ---------- palette + glyphs ----------
const UI = `-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif`;
const MONO = `"IBM Plex Mono",Consolas,monospace`;
const C = {
  bg: "#0d1117", canvas: "#151b23", border: "#3d444d", fg: "#e6edf3", muted: "#9198a1",
  blue: "#4493f8", green: "#3fb950", greenBtn: "#238636", red: "#f85149", yellow: "#d29922", purple: "#ab7df8", orange: "#f78166",
};
const LABELS = { security: C.red, "ai-outage": C.yellow, outage: C.yellow, privacy: C.purple, infra: C.blue, ai: C.purple, release: C.green, tooling: C.blue, "good first issue": C.purple, ...(SPEC.labels || {}) };
const labelColor = (name) => LABELS[name] || C.blue;
const tint = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;");
const ico = {
  open: (c = C.green, s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.3" fill="none" stroke="${c}" stroke-width="1.6"/><circle cx="8" cy="8" r="1.6" fill="${c}"/></svg>`,
  check: (c = C.green, s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M3 8.5 L6.5 12 L13 4.5" fill="none" stroke="${c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  x: (c = C.red, s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M4 4 L12 12 M12 4 L4 12" fill="none" stroke="${c}" stroke-width="2" stroke-linecap="round"/></svg>`,
  dot: (c = C.muted, s = 40) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><circle cx="8" cy="8" r="3" fill="${c}"/></svg>`,
  alert: (c = C.yellow, s = 48) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M8 1.8 L15 14.2 H1 Z" fill="none" stroke="${c}" stroke-width="1.5" stroke-linejoin="round"/><path d="M8 6 V9.6" stroke="${c}" stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="11.9" r=".95" fill="${c}"/></svg>`,
  info: (c = C.blue, s = 48) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.3" fill="none" stroke="${c}" stroke-width="1.5"/><path d="M8 7.2 V11.2" stroke="${c}" stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="4.9" r=".95" fill="${c}"/></svg>`,
  book: (c = C.muted, s = 36) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M2.5 2.5 H7 Q8 2.5 8 3.6 V13.5 Q8 12.5 7 12.5 H2.5 Z M13.5 2.5 H9 Q8 2.5 8 3.6 V13.5 Q8 12.5 9 12.5 H13.5 Z" fill="none" stroke="${c}" stroke-width="1.3" stroke-linejoin="round"/></svg>`,
  code: (c = C.muted, s = 34) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M5.5 4 L1.5 8 L5.5 12 M10.5 4 L14.5 8 L10.5 12" fill="none" stroke="${c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  pr: (c = C.muted, s = 34) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><circle cx="4" cy="3.5" r="1.8" fill="none" stroke="${c}" stroke-width="1.4"/><circle cx="4" cy="12.5" r="1.8" fill="none" stroke="${c}" stroke-width="1.4"/><circle cx="12" cy="12.5" r="1.8" fill="none" stroke="${c}" stroke-width="1.4"/><path d="M4 5.3 V10.7 M12 10.7 V6 Q12 4 10 4 H8" fill="none" stroke="${c}" stroke-width="1.4"/></svg>`,
  star: (c = C.muted, s = 34) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M8 1.6 L9.9 5.7 L14.3 6.2 L11 9.2 L11.9 13.6 L8 11.4 L4.1 13.6 L5 9.2 L1.7 6.2 L6.1 5.7 Z" fill="none" stroke="${c}" stroke-width="1.3" stroke-linejoin="round"/></svg>`,
  law: (c = C.muted, s = 34) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><path d="M8 2 V14 M4 14 H12 M3 4.5 H13 M3 4.5 L1.3 9 Q3 10.5 4.7 9 Z M13 4.5 L11.3 9 Q13 10.5 14.7 9 Z" fill="none" stroke="${c}" stroke-width="1.2" stroke-linejoin="round"/></svg>`,
  term: (c = C.muted, s = 34) => `<svg width="${s}" height="${s}" viewBox="0 0 16 16"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5" fill="none" stroke="${c}" stroke-width="1.3"/><path d="M4.5 6 L6.8 8 L4.5 10 M8.5 10.5 H11.5" fill="none" stroke="${c}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
};
const TAB_ICON = { code: ico.code, issues: ico.open, pr: ico.pr, star: ico.star };
const LINE_ICON = { dot: () => ico.dot(C.muted, 34), x: () => ico.x(C.red, 34), check: () => ico.check(C.green, 36), open: () => ico.open(C.blue, 34) };
const LINE_COL = { x: C.red, check: C.green };

const CSS = `
#root{position:absolute;inset:0;color:${C.fg};}
.card{position:absolute;inset:0;}
.card [id]{opacity:0;}
.ui{position:absolute;font-family:${UI};color:${C.fg};white-space:nowrap;line-height:1.2;}
.mono{font-family:${MONO};}
.muted{color:${C.muted};}
.pill{position:absolute;display:flex;align-items:center;gap:10px;padding:8px 22px;border-radius:999px;font-family:${UI};font-weight:600;font-size:30px;white-space:nowrap;}
.box{position:absolute;left:60px;width:880px;border:2px solid ${C.border};border-radius:16px;background:${C.bg};overflow:hidden;}
.box-h{height:84px;display:flex;align-items:center;gap:16px;padding:0 28px;background:${C.canvas};border-bottom:2px solid ${C.border};font-family:${UI};font-size:32px;color:${C.muted};white-space:nowrap;}
.row{position:absolute;left:0;right:0;display:flex;align-items:center;gap:22px;padding:0 28px;border-top:2px solid ${C.border};font-family:${UI};white-space:nowrap;}
.badge{position:absolute;width:64px;height:64px;border-radius:50%;background:${C.canvas};border:2px solid ${C.border};display:flex;align-items:center;justify-content:center;}
.tline{position:absolute;left:120px;width:3px;background:${C.border};transform-origin:50% 0;}
.flash{position:absolute;inset:0;background:${C.bg};opacity:0;}
.btn{font-family:${UI};font-weight:700;font-size:44px;color:#fff;}
`;
const HELPERS = `
const tl = gsap.timeline({ paused: true });
const pop = (sel, t) => { tl.fromTo(sel, { opacity: 0, y: 36 }, { opacity: 1, y: 0, duration: 0.22, ease: "power3.out" }, t); };
const slam = (sel, t) => { tl.fromTo(sel, { opacity: 0, scale: 1.6 }, { opacity: 1, scale: 1, duration: 0.26, ease: "power4.out" }, t); };
const rise = (sel, t) => { tl.fromTo(sel, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.28, ease: "power3.out" }, t); };
const cut = (sel, t) => tl.set(sel, { opacity: 0 }, t);
`;

fs.mkdirSync("compositions", { recursive: true });
function scene(s, body, js, { outro = true, css = "" } = {}) {
  const dur = r(s.end - s.start);
  fs.writeFileSync(path.join("compositions", `${s.id}.html`), `<template>
<style>${CSS}${css}</style>
<div id="root" data-composition-id="${s.id}" data-width="1080" data-height="1920">
${body}
${outro ? `<div class="flash" id="${s.id}-flash" data-layout-ignore></div>` : ""}
</div>
<script>
${HELPERS}
${js}
${outro ? `tl.fromTo("#${s.id}-flash", { opacity: 0 }, { opacity: 0.85, duration: 0.06 }, ${r(dur - 0.12)}); tl.to("#${s.id}-flash", { opacity: 1, duration: 0.05 }, ${r(dur - 0.06)});` : ""}
window.__timelines["${s.id}"] = tl;
</script>
</template>
`);
}

// ---------- timeline (scenes) ----------
const scenesIn = SPEC.scenes;
const starts = scenesIn.map((sc) => resolve(sc.at, sc.dt || 0));
const ctaAt = resolve(SPEC.cta.at);
cursor = 0; // anchors inside scenes are resolved again, in speaking order, below
const END = r(VO_DUR + 1.6);
const S = [{ id: "hook", start: 0, end: r(starts[0] - CUT) }];
scenesIn.forEach((sc, i) => S.push({ id: sc.id || `s${i + 1}`, start: r(starts[i] - CUT), end: r((starts[i + 1] ?? ctaAt) - CUT), spec: sc }));
S.push({ id: "cta", start: r(ctaAt - CUT), end: END });
const L = (abs, s) => r(Math.max(0.02, abs - s.start));

// ---------- components ----------
const pill = (text, col, x, y, id, solid = false) => `<div class="pill" id="${id}" style="left:${x}px;top:${y}px;${solid ? `color:#fff;background:${col};padding:8px 24px 8px 18px;` : `color:${col};background:${tint(col, 0.15)};border:2px solid ${tint(col, 0.45)};`}">${solid ? ico.open("#fff", 34) : ""}${esc(text)}</div>`;
const textW = (t, px) => Math.round(String(t).length * px * 0.56) + 48; // pill width estimate for laying pills in a row

function repoCard(it, id, y, big = false) {
  const h = big ? 330 : 290;
  return { h, html: `<div class="box" id="${id}" style="top:${y}px;height:${h}px;">
  <div class="ui" style="left:32px;top:30px;display:flex;align-items:center;gap:14px;font-size:${big ? 46 : 42}px;">${ico.book(C.muted, 40)}<span style="color:${C.blue};">${esc(it.owner)}</span><span class="muted">/</span><span style="color:${C.blue};font-weight:700;">${esc(it.name)}</span></div>
  <div class="ui" style="left:32px;top:${big ? 104 : 96}px;width:816px;white-space:normal;font-size:${big ? 36 : 34}px;color:${C.muted};line-height:1.3;">${esc(it.desc || "")}</div>
  <div class="ui" style="left:32px;top:${h - 70}px;display:flex;align-items:center;gap:34px;font-size:32px;color:${C.muted};">
    ${it.lang ? `<span style="display:flex;align-items:center;gap:10px;"><span style="width:22px;height:22px;border-radius:50%;background:${it.langColor || C.blue};display:inline-block;"></span>${esc(it.lang)}</span>` : ""}
    ${it.stars ? `<span style="display:flex;align-items:center;gap:8px;color:${C.fg};">${ico.star(C.yellow, 32)}${esc(it.stars)}</span>` : ""}
    ${it.license ? `<span style="display:flex;align-items:center;gap:8px;">${ico.law(C.muted, 32)}${esc(it.license)}</span>` : ""}
  </div>
</div>` };
}

function renderCard(s, card, ci) {
  const p = `${s.id}c${ci}`;
  const cardT = T(card, s.start + CUT);
  let y = 450, h = "";
  const js = [];
  const at = (o) => L(T(o, cardT), s);
  let items = [], tn = 0;
  const flush = () => {
    if (!items.length) return;
    const tid = `${p}-tl${tn++}`;
    const gap = items.some((x) => x.small) ? 130 : 150, y0 = y + 10;
    if (items.length > 1) {
      h += `<div class="tline" id="${tid}" style="top:${y0 + 32}px;height:${(items.length - 1) * gap}px;"></div>`;
      js.unshift(`tl.fromTo("#${tid}", { opacity: 0, scaleY: 0 }, { opacity: 1, scaleY: 0, duration: 0.01 }, ${items[0].t});`);
      items.slice(1).forEach((x, k) => js.push(`tl.to("#${tid}", { scaleY: ${r((k + 1) / (items.length - 1))}, duration: 0.25, ease: "power2.out" }, ${r(Math.max(0.03, x.t - 0.2))});`));
    }
    items.forEach((x, xi) => {
      const yy = y0 + xi * gap, kind = x.kind || "dot";
      h += `<div class="badge" id="${x.id}g" style="left:89px;top:${yy}px;border-color:${LINE_COL[kind] || C.border};">${(LINE_ICON[kind] || LINE_ICON.dot)()}</div>
<div class="ui" id="${x.id}" style="left:180px;top:${yy + (x.small ? 12 : 8)}px;font-size:${x.small ? 38 : 46}px;font-weight:600;${LINE_COL[kind] ? `color:${LINE_COL[kind]};` : ""}">${esc(x.text)}</div>`;
      js.push(`pop("#${x.id}g", ${x.t}); pop("#${x.id}", ${r(x.t + 0.06)});`);
    });
    y = y0 + items.length * gap;
    items = [];
  };
  card.items.forEach((it, ii) => {
    const id = `${p}-i${ii}`;
    if (it.k !== "timeline") flush();
    switch (it.k) {
      case "big": {
        const f = it.size || (String(it.text).length > 4 ? 210 : 250);
        h += `<div class="ui" id="${id}" style="left:56px;top:${y - 10}px;font-size:${f}px;font-weight:800;letter-spacing:-0.03em;${it.color ? `color:${it.color};` : ""}">${esc(it.text)}</div>`;
        js.push(`slam("#${id}", ${at(it)});`); y += f + 40; break;
      }
      case "title":
        h += `<div class="ui" id="${id}" style="left:60px;top:${y}px;font-size:${it.size || 56}px;font-weight:700;width:880px;white-space:normal;">${esc(it.text)}</div>`;
        js.push(`pop("#${id}", ${at(it)});`); y += Math.ceil(String(it.text).length / 26) * (it.size || 56) * 1.2 + 26; break;
      case "sub":
        h += `<div class="ui mono muted" id="${id}" style="left:60px;top:${y}px;font-size:34px;">${esc(it.text)}</div>`;
        js.push(`pop("#${id}", ${at(it)});`); y += 60; break;
      case "timeline":
        (it.lines || []).forEach((ln, li) => items.push({ text: ln.text, kind: ln.kind, small: ln.small, t: at(ln), id: `${id}l${li}` }));
        break;
      case "checks": {
        const rows = it.rows, fails = rows.filter((x) => x.status !== "pass").length;
        const head = it.title || (fails ? `${fails} failing check${fails > 1 ? "s" : ""}` : "All checks have passed");
        h += `<div class="box" id="${id}" style="top:${y}px;height:${84 + rows.length * 130}px;">
  <div class="box-h">${fails ? ico.x(C.red, 34) : ico.check(C.green, 34)}<span style="color:${C.fg};font-weight:600;">${esc(head)}</span></div>
  ${rows.map((rw, ri) => `<div class="row" id="${id}r${ri}" style="top:${84 + ri * 130}px;height:130px;">${rw.status === "pass" ? ico.check(C.green, 44) : ico.x(C.red, 44)}<div><div style="font-size:44px;font-weight:600;color:${C.fg};">${esc(rw.name)}</div>${rw.meta ? `<div class="mono" style="font-size:28px;color:${C.muted};margin-top:4px;">${esc(rw.meta)}</div>` : ""}</div></div>`).join("")}
</div>`;
        const t0 = at(rows[0]);
        js.push(`pop("#${id}", ${r(Math.max(0.02, t0 - 0.05))});`);
        rows.forEach((rw, ri) => js.push(`pop("#${id}r${ri}", ${at(rw)});`));
        y += 84 + rows.length * 130 + 40; break;
      }
      case "diff": {
        const lines = it.lines;
        h += `<div class="box" id="${id}" style="top:${y}px;height:${84 + lines.length * 96}px;">
  <div class="box-h mono" style="font-size:28px;">${esc(it.file || "changes.diff")}</div>
  ${lines.map((ln, li) => { const col = ln.op === "-" ? C.red : ln.op === "+" ? C.green : C.muted; return `<div class="row mono" id="${id}r${li}" style="top:${84 + li * 96}px;height:96px;${ln.op === " " ? "" : `background:${tint(col, 0.15)};`}border-top:none;font-size:34px;color:${C.fg};"><span style="color:${col};">${ln.op === "-" ? "−" : ln.op === "+" ? "+" : "&nbsp;"}</span>${esc(ln.text)}</div>`; }).join("")}
</div>`;
        const t0 = at(lines[0]);
        js.push(`pop("#${id}", ${r(Math.max(0.02, t0 - 0.15))});`);
        lines.forEach((ln, li) => js.push(`tl.fromTo("#${id}r${li}", { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: 0.25, ease: "power3.out" }, ${at(ln)});`));
        y += 84 + lines.length * 96 + 40; break;
      }
      case "banner": {
        const tone = { warn: [C.yellow, ico.alert], danger: [C.red, ico.alert], success: [C.green, ico.check], info: [C.blue, ico.info] }[it.tone || "warn"];
        const long = String(it.text).length > 26, bh = long ? 250 : 190;
        h += `<div class="box" id="${id}" style="top:${y}px;height:${bh}px;background:${tint(tone[0], 0.12)};border-color:${tint(tone[0], 0.5)};">
  <div style="position:absolute;left:30px;top:${long ? 40 : 38}px;">${tone[1](tone[0], 64)}</div>
  <div class="ui" style="left:120px;top:${long ? 34 : 50}px;font-size:${long ? 54 : 60}px;font-weight:700;width:720px;white-space:normal;line-height:1.15;">${esc(it.text)}</div>
</div>`;
        js.push(`rise("#${id}", ${at(it)});`); y += bh + 40; break;
      }
      case "repo": {
        const c = repoCard(it, id, y);
        h += c.html; js.push(`rise("#${id}", ${at(it)});`); y += c.h + 40; break;
      }
      case "code": {
        const lines = it.lines;
        h += `<div class="box" id="${id}" style="top:${y}px;height:${84 + lines.length * 82 + 28}px;background:#010409;">
  <div class="box-h" style="font-size:30px;">${ico.term(C.muted, 34)}<span>${esc(it.title || "Terminal")}</span></div>
  ${lines.map((ln, li) => `<div class="ui mono" id="${id}r${li}" style="left:28px;top:${84 + 20 + li * 82}px;font-size:${it.size || 31}px;${ln.comment ? `color:${C.muted};` : ""}">${ln.comment ? "# " : ln.cont ? "&nbsp;&nbsp;&nbsp;" : `<span style="color:${C.green};">${esc(ln.prompt || "$")}</span> `}${esc(ln.text)}</div>`).join("")}
</div>`;
        const t0 = at(lines[0]);
        js.push(`rise("#${id}", ${r(Math.max(0.02, t0 - 0.2))});`);
        lines.forEach((ln, li) => js.push(`tl.fromTo("#${id}r${li}", { opacity: 0, clipPath: "inset(0 100% 0 0)" }, { opacity: 1, clipPath: "inset(0 0% 0 0)", duration: 0.45, ease: "none" }, ${at(ln)});`));
        y += 84 + lines.length * 82 + 28 + 40; break;
      }
      case "quote": {
        const qh = 60 + Math.ceil(String(it.text).length / 34) * 54;
        h += `<div class="ui" id="${id}" style="left:60px;top:${y}px;width:880px;height:${qh}px;border-left:8px solid ${C.border};padding:18px 0 0 32px;white-space:normal;font-size:42px;color:${C.muted};line-height:1.3;">${esc(it.text)}${it.cite ? `<div class="mono" style="font-size:26px;margin-top:10px;">${esc(it.cite)}</div>` : ""}</div>`;
        js.push(`pop("#${id}", ${at(it)});`); y += qh + 40; break;
      }
      case "source":
        h += `<div class="ui mono muted" id="${id}" style="left:60px;top:${Math.max(y, 1070)}px;font-size:28px;">● source: ${esc(it.text)}</div>`;
        js.push(`pop("#${id}", ${at(it)});`); break;
      default:
        throw new Error(`unknown item kind "${it.k}" in ${p}`);
    }
  });
  flush();
  if (y > 1160) console.warn(`warning: card ${p} runs to y=${Math.round(y)} (captions start at 1180)`);
  return { html: `<div class="card" id="${p}">${h}</div>`, js: js.join("\n"), t: cardT };
}

// ---------- story scenes ----------
S.filter((s) => s.spec).forEach((s) => {
  const sc = s.spec, hd = sc.header || {};
  let body = "", js = "";
  let x = 60;
  if (hd.state) { body += pill(hd.state, hd.state === "Closed" ? "#8957e5" : C.greenBtn, x, 340, `${s.id}-st`, true); js += `pop("#${s.id}-st", 0.02);\n`; x += textW(hd.state, 30) + 60; }
  if (hd.label) { body += pill(hd.label, labelColor(hd.label), x, 340, `${s.id}-lb`); js += `pop("#${s.id}-lb", 0.08);\n`; x += textW(hd.label, 30) + 16; }
  if (hd.meta) { body += `<div class="ui muted" id="${s.id}-mt" style="left:${x}px;top:348px;font-size:36px;">${esc(hd.meta)}</div>`; js += `pop("#${s.id}-mt", 0.14);\n`; }
  const cards = sc.cards.map((c, ci) => renderCard(s, c, ci));
  s.cardTimes = cards.map((c) => c.t);
  cards.forEach((c, ci) => { body += c.html; js += c.js + "\n"; if (ci > 0) js += `cut("#${s.id}c${ci - 1}", ${L(c.t - CUT, s)});\n`; });
  scene(s, body, js);
});

// ---------- hook (complete on frame 0) ----------
{
  const s = S[0], hk = SPEC.hook;
  const title = esc(hk.title).replace(esc(hk.accent || "\u0000"), `<span style="color:${C.blue};">${esc(hk.accent || "")}</span>`);
  let body = `<div class="ui" id="h-t" style="left:60px;top:350px;font-size:${hk.size || 88}px;font-weight:800;width:900px;white-space:normal;line-height:1.05;letter-spacing:-0.02em;">${title}</div>`;
  let js = "";
  const top = 350 + Math.ceil(hk.title.length / 18) * (hk.size || 88) * 1.05 + 60;
  if (hk.list) {
    const rows = hk.list.map((it, i) => `<div class="row" id="h-r${i}" style="top:${84 + i * 120}px;height:120px;">${ico.open(C.green, 40)}<span style="font-size:40px;font-weight:600;color:${C.fg};">${esc(it.text)}</span>${it.label ? `<span style="font-size:28px;font-weight:600;color:${labelColor(it.label)};background:${tint(labelColor(it.label), 0.15)};border:2px solid ${tint(labelColor(it.label), 0.45)};border-radius:999px;padding:4px 14px;">${esc(it.label)}</span>` : ""}</div>`).join("");
    body += `<div class="box" id="h-box" style="top:${top}px;height:${84 + hk.list.length * 120}px;">
  <div class="box-h">${ico.open(C.fg, 34)}<span style="color:${C.fg};font-weight:600;">${hk.list.length} Open</span><span style="margin-left:18px;">${ico.check(C.muted, 34)}</span><span>0 Closed</span></div>
  ${rows}
</div>`;
    js += hk.list.map((_, i) => `tl.fromTo("#h-r${i}", { backgroundColor: "rgba(68,147,248,0)" }, { backgroundColor: "rgba(68,147,248,.14)", duration: 0.12, yoyo: true, repeat: 1 }, ${r(0.3 + i * 0.4)});`).join("\n");
  }
  if (hk.repo) {
    const c = repoCard(hk.repo, "h-repo", top, true);
    body += c.html;
    if (hk.repo.note) body += `<div class="ui mono muted" id="h-note" style="left:60px;top:${top + c.h + 24}px;font-size:28px;">${esc(hk.repo.note)}</div>`;
    if (hk.line) body += `<div class="ui" id="h-line" style="left:60px;top:${top + c.h + 90}px;font-size:52px;font-weight:700;width:880px;white-space:normal;">${esc(hk.line)}</div>`;
    js += `tl.fromTo("#h-repo", { scale: 1 }, { scale: 1.03, duration: 0.18, yoyo: true, repeat: 1, ease: "power2.out" }, 0.4);`;
  }
  scene(s, body, js);
}

// ---------- CTA: profile card + Follow button ----------
{
  const s = S.at(-1), ct = SPEC.cta;
  const followT = L(resolve(ct.followAt || "Follow"), s);
  s.followT = followT;
  const q = esc(ct.question).replace(esc(ct.accent || "\u0000"), `<span style="color:${C.blue};">${esc(ct.accent || "")}</span>`);
  scene(s,
    `<div class="ui" id="e-q" style="left:60px;top:350px;font-size:${ct.size || 100}px;font-weight:800;letter-spacing:-0.02em;width:900px;white-space:normal;line-height:1.05;">${q}</div>
<div class="box" id="e-card" style="opacity:0;top:${r(350 + Math.ceil((String(ct.question).length * (ct.size || 100) * 0.52) / 900) * (ct.size || 100) * 1.05 + 50)}px;height:470px;">
  <img id="e-av" src="${ct.avatar || "assets/brand/brand-mark.png"}" alt="${esc(ct.name)} logo" style="position:absolute;left:40px;top:44px;width:150px;height:150px;border-radius:50%;background:#F3F4F1;border:2px solid ${C.border};">
  <div class="ui" style="left:220px;top:58px;font-size:58px;font-weight:700;">${esc(ct.name)}</div>
  <div class="ui muted" style="left:220px;top:132px;font-size:40px;">${esc(ct.handle)}</div>
  <div class="ui" style="left:40px;top:236px;font-size:40px;width:800px;white-space:normal;">${esc(ct.line)}</div>
  <div id="e-btn" style="position:absolute;left:40px;top:330px;width:800px;height:100px;border-radius:14px;background:${C.greenBtn};border:2px solid rgba(240,246,252,.1);display:flex;align-items:center;justify-content:center;" class="btn"><span id="e-b1">Follow</span><span id="e-b2" style="position:absolute;opacity:0;">Following</span></div>
</div>`,
    `slam("#e-q", 0.05);
tl.fromTo("#e-card", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.3, ease: "power3.out" }, ${r(Math.max(0.1, followT - 0.25))});
tl.fromTo("#e-btn", { scale: 1 }, { scale: 0.94, duration: 0.1, yoyo: true, repeat: 1, ease: "power2.inOut" }, ${r(followT + 0.25)});
tl.to("#e-btn", { backgroundColor: "#21262d", duration: 0.05 }, ${r(followT + 0.45)});
tl.set("#e-b1", { opacity: 0 }, ${r(followT + 0.45)}); tl.set("#e-b2", { opacity: 1 }, ${r(followT + 0.45)});`,
    { outro: false });
}

// ---------- chrome: repo header + tabs ----------
{
  const ch = SPEC.chrome;
  const tabs = ch.tabs || [{ name: "Code", icon: "code" }, { name: "Issues", icon: "issues", count: scenesIn.length, active: true }, { name: "Pull requests", icon: "pr" }];
  let tx = 60, ul = null;
  const tabHtml = tabs.map((t) => {
    const w = textW(t.name, 32) + (t.count !== undefined ? 56 : 0) + 4;
    if (t.active) ul = { x: tx - 6, w: w - 12 };
    const out = `<span style="${t.active ? `color:${C.fg};font-weight:600;` : ""}">${(TAB_ICON[t.icon] || ico.code)(t.active ? C.fg : C.muted, 34)}${esc(t.name)}${t.count !== undefined ? ` <b class="cnt" id="c-n">${esc(t.count)}</b>` : ""}</span>`;
    tx += w + 44 - 48;
    return out;
  }).join("");
  const bumps = S.filter((s) => s.spec).map((s) => `tl.to("#c-n", { scale: 1.5, duration: 0.06 }, ${s.start}); tl.to("#c-n", { scale: 1, duration: 0.22, ease: "power3.out" }, ${r(s.start + 0.06)});`).join("\n");
  fs.writeFileSync(path.join("compositions", "chrome.html"), `<template>
<style>${CSS}
#c-hdr{left:60px;top:176px;display:flex;align-items:center;gap:14px;font-size:38px;}
#c-pub{left:${ch.badgeX || 770}px;top:178px;font-size:28px;padding:4px 18px;border:2px solid ${C.border};border-radius:999px;color:${C.muted};}
#c-tabs{left:60px;top:252px;display:flex;gap:44px;font-size:32px;color:${C.muted};}
#c-tabs span{display:flex;align-items:center;gap:10px;}
.cnt{display:inline-block;min-width:40px;text-align:center;padding:0 12px;border-radius:999px;background:#2f3742;color:${C.fg};font-size:28px;font-weight:600;}
#c-ul{position:absolute;left:${ul ? ul.x : 0}px;top:304px;width:${ul ? ul.w : 0}px;height:5px;border-radius:3px;background:${C.orange};}
#c-div{position:absolute;left:0;right:0;top:310px;height:2px;background:${C.border};}
</style>
<div id="root" data-composition-id="chrome" data-width="1080" data-height="1920">
<div class="ui" id="c-hdr">${ico.book(C.muted, 38)}<span style="color:${C.blue};">${esc(ch.owner)}</span><span class="muted">/</span><span style="color:${C.blue};font-weight:700;">${esc(ch.repo)}</span></div>
${ch.badge ? `<div class="ui" id="c-pub">${esc(ch.badge)}</div>` : ""}
<div class="ui" id="c-tabs">${tabHtml}</div>
<div id="c-div"></div>
<div id="c-ul"></div>
</div>
<script>
const tl = gsap.timeline({ paused: true });
${tabs.some((t) => t.count !== undefined) ? bumps : ""}
window.__timelines["chrome"] = tl;
</script>
</template>
`);
}

// ---------- captions (3-word groups, hard cuts) ----------
{
  const groups = [];
  let g = [];
  W.forEach((w, i) => {
    g.push(w);
    const next = W[i + 1];
    if (!next || g.length >= 3 || /[.,?!:]$/.test(w.text) || next.start - w.end > 0.15) { groups.push(g); g = []; }
  });
  const hot = new RegExp(SPEC.captionHighlight || "^\\d", "i");
  const body = groups.map((gr, i) => `<div class="cap" id="cap${i}">${gr.map((w) => (hot.test(w.text) ? `<span class="hl">${esc(w.text)}</span>` : esc(w.text))).join(" ")}</div>`).join("\n");
  const tw = groups.map((gr, i) => {
    const a = Math.max(0.12, gr[0].start - 0.04), b = groups[i + 1] ? Math.min(gr.at(-1).end + 0.12, groups[i + 1][0].start - 0.05) : gr.at(-1).end + 0.4;
    return `tl.set("#cap${i}", { opacity: 1, visibility: "visible" }, ${r(a)}); tl.set("#cap${i}", { opacity: 0, visibility: "hidden" }, ${r(b)});`;
  }).join("\n");
  fs.writeFileSync(path.join("compositions", "captions.html"), `<template>
<style>#root{position:absolute;inset:0;}
.cap{position:absolute;left:0;right:0;top:1214px;text-align:center;font-family:${UI};font-weight:800;font-size:64px;color:#fff;text-shadow:0 2px 0 #000,0 0 18px rgba(0,0,0,.9);opacity:0;}
.cap .hl{color:${C.blue};}</style>
<div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
${body}
</div>
<script>
const tl = gsap.timeline({ paused: true });
${tw}
window.__timelines["captions"] = tl;
</script>
</template>
`);
}

// ---------- audio + root ----------
const sfx = [];
const add = (f, t, id, vol, d = 0.6) => sfx.push(`<audio id="${id}" class="clip" src="assets/sfx/${f}" data-start="${r(Math.max(0, t))}" data-duration="${d}" data-track-index="${12 + (sfx.length % 3)}" data-volume="${vol}"></audio>`);
S.forEach((s, i) => {
  if (s.spec) add("pop.mp3", s.start + 0.4, `sfx-in${i}`, 0.5);
  if (i < S.length - 1) add(i === 0 ? "whoosh-short.mp3" : "whoosh.mp3", s.end - 0.36, `sfx-out${i}`, i === 0 ? 0.3 : 0.35, 0.57);
  if (s.spec) s.cardTimes.slice(1).forEach((t, ci) => add("whoosh-short.mp3", t - CUT - 0.05, `sfx-c${i}-${ci}`, 0.22, 0.5));
});
add("pop.mp3", S.at(-1).start + S.at(-1).followT - 0.18, "sfx-follow", 0.5);

const hosts = S.map((s, i) => `<div id="${s.id}" data-composition-id="${s.id}" data-composition-src="compositions/${s.id}.html" data-start="${s.start}" data-duration="${r(s.end - s.start)}" data-track-index="${i + 1}" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:${i + 2}"></div>`).join("\n      ");
const bgm = fs.existsSync("assets/bgm/bed.mp3") ? `<audio id="bgm" class="clip" src="assets/bgm/bed.mp3" data-start="0" data-duration="${END}" data-track-index="11" data-volume="${SPEC.bgmVolume ?? 0.16}" data-fade-in="0.3" data-fade-out="1.4"></audio>` : "";
fs.writeFileSync("index.html", `<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: ${C.bg}; }
      #root { width: 100%; height: 100%; position: relative; }
      #board { position: absolute; inset: 0; background: ${C.bg}; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${END}" data-width="1080" data-height="1920">
      <div id="board" data-layout-ignore></div>
      ${hosts}
      <div id="chrome" data-composition-id="chrome" data-composition-src="compositions/chrome.html" data-start="0" data-duration="${END}" data-track-index="7" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:15"></div>
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="${END}" data-track-index="8" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:20"></div>
      <audio id="vo" class="clip" src="assets/vo/vo.wav" data-start="0" data-track-index="10" data-volume="1"></audio>
      ${bgm}
      ${sfx.join("\n      ")}
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      window.__timelines["main"] = gsap.timeline({ paused: true });
    </script>
  </body>
</html>
`);
console.log(JSON.stringify({ END, scenes: S.map((s) => [s.id, s.start, s.end]) }));
