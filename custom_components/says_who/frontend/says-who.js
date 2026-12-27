/* Says Who: the page of a diagnosis. The same file draws the report (says-who.html) and the panel in Home Assistant.
   It has no words of its own: sentences and labels arrive with the data. */
(() => {
  "use strict";
  const PROJECT = "https://github.com/minimalistikz-FF/says-who";

  // Line art in a box of 48.
  const ICON = {
    light: '<path d="M17.500 32c0-6-6.500-8-6.500-16a13 13 0 0 1 26 0c0 8-6.500 10-6.500 16z"/><path d="M18 37.500h12M20.500 43h7"/>',
    cover: '<rect x="8.500" y="6.500" width="31" height="35" rx="2"/><path d="M8.500 13h31M8.500 19h31M8.500 25h31M24 25v16"/>',
    climate: '<path d="M10 11v27M17 11v27M24 11v27M31 11v27M38 11v27M6 17h36M6 32h36"/>',
    lock: '<path d="M15 22v-6a9 9 0 0 1 18 0v6"/><rect x="10" y="22" width="28" height="20" rx="4"/><path d="M24 30v4"/>',
    robot: '<circle cx="24" cy="24" r="17"/><circle cx="24" cy="18" r="5"/><path d="M11 31c7 6 19 6 26 0"/>',
    eye: '<path d="M4 24c6-9 13-13 20-13s14 4 20 13c-6 9-13 13-20 13S10 33 4 24z"/><circle cx="24" cy="24" r="6" class="dot"/>',
    screen: '<rect x="5" y="9" width="38" height="25" rx="3"/><path d="M17 41h14M24 34v7"/>',
    switch: '<path d="M17 5v10M31 5v10M11 15h26v8a13 13 0 0 1-26 0zM24 36v8"/>',
    appliance: '<rect x="8" y="5" width="32" height="38" rx="3"/><circle cx="24" cy="27" r="9.500"/><path d="M14 11.500h7M33.500 11.500h.1"/>',
    lux: '<circle cx="24" cy="24" r="8"/><path d="M24 5v6M24 37v6M5 24h6M37 24h6M10.500 10.500l4.300 4.300M33.200 33.200l4.300 4.300M37.500 10.500l-4.300 4.300M14.800 33.200l-4.300 4.300"/>',
    meter: '<path d="M6 35a18 18 0 1 1 36 0z"/><path d="M24 34l8-13M13 30h.1M17 21h.1M35 30h.1"/>',
    air: '<path d="M19.500 28V10a4.500 4.500 0 0 1 9 0v18a9 9 0 1 1-9 0z"/><path d="M24 18v17"/>',
  };
  const icon = (kind) => `<svg viewBox="0 0 48 48" aria-hidden="true">${ICON[kind] || ICON.switch}</svg>`;

  const CSS = `
:host,.says-who{--room:#4fd6a8;--text:#000;--red:#d92d20;--amber:#ffb31a;--pen:2.5px;display:block;min-height:100%;background:var(--room);color:var(--text);color-scheme:light;
 font:400 17px/1.5 "Avenir Next",Avenir,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;-webkit-text-size-adjust:100%}
@media (prefers-color-scheme:dark){:host(:not([light])),.says-who{--room:#143229;--text:#fff;color-scheme:dark}}
:host([dark]){--room:#143229;--text:#fff;color-scheme:dark}
*{box-sizing:border-box}
.page{container-type:inline-size;max-width:1320px;margin:auto;padding:28px clamp(16px,4vw,52px) 48px}
h1,h2,h3,.big,.pill,.bubble b{font-family:"Round Pen","Avenir Next",Avenir,"Segoe UI",Roboto,Arial,sans-serif;font-weight:400;margin:0;line-height:1.06;text-wrap:balance}
h1{font-size:clamp(38px,8.4cqw,78px)}h2{font-size:clamp(30px,4.6cqw,52px);margin-bottom:.35em}h3{font-size:24px;line-height:1.18}
p{margin:0;max-width:36em}section{padding-top:72px}a{color:inherit;text-underline-offset:.18em}
:focus-visible{outline:3px solid var(--text);outline-offset:3px}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
.pill{display:inline-flex;align-items:center;gap:.5em;min-height:46px;padding:.3em 1.15em .25em;border:var(--pen) solid var(--text);border-radius:99px;font-size:18px;text-decoration:none;color:var(--text)}
.pill[aria-pressed=true],.pill.full{background:var(--text);color:var(--room)}.pills{display:flex;flex-wrap:wrap;gap:10px;margin-top:26px}
.pill i{width:14px;height:14px;border-radius:50%;border:2px solid var(--text);background:var(--c)}
.disc{--s:56px;position:relative;display:grid;place-items:center;width:var(--s);height:var(--s);flex:none;border-radius:50%;border:var(--pen) solid #000;background:#fff;color:#000}
.disc svg{width:58%;height:58%;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;overflow:visible}.disc .dot{fill:currentColor}
.disc.fault{background:var(--red);color:#fff}.disc.warning{background:var(--amber)}
.disc.soon,.disc.unseen,.disc.idle,.disc.absent{background:none;color:var(--text);border-color:var(--text)}.disc.soon{border-style:solid;opacity:.75}.disc.unseen{border-style:dashed}.disc.idle,.disc.absent{opacity:.42}
.disc.absent::after{content:"";position:absolute;width:104%;height:var(--pen);background:var(--text);transform:rotate(-45deg)}

.hero{display:grid;gap:34px;align-items:center}.hero p{margin-top:24px;font-size:clamp(17px,2cqw,20px)}
.talk{display:grid;gap:18px;min-height:320px;align-content:center}
.who{display:flex;gap:18px;align-items:flex-end}.who.b{flex-direction:row-reverse}.who .disc{--s:104px;--pen:3.5px}.who figure{margin:0;width:128px;flex:none;display:grid;justify-items:center;gap:8px;text-align:center;font-size:14px;line-height:1.25}
.bubble{position:relative;max-width:420px;margin-bottom:58px;padding:14px 20px;border:3.5px solid #000;border-radius:24px;background:#fff;color:#000}.bubble b{display:block;font-size:clamp(20px,2.5cqw,26px);line-height:1.2}
.bubble::after{content:"";position:absolute;bottom:-17px;left:22px;width:20px;height:17px;background:#000;clip-path:polygon(0 0,100% 0,0 100%)}.bubble::before{content:"";position:absolute;z-index:1;bottom:-9px;left:25.500px;width:11px;height:10px;background:#fff;clip-path:polygon(0 0,100% 0,0 100%)}
.b .bubble::after{left:auto;right:22px;clip-path:polygon(0 0,100% 0,100% 100%)}.b .bubble::before{left:auto;right:25.500px;clip-path:polygon(0 0,100% 0,100% 100%)}
.b.nobody .bubble{background:none;color:var(--text);border:3px dashed var(--text)}.b.nobody .bubble::after,.b.nobody .bubble::before{display:none}
.pop{animation:pop .45s cubic-bezier(.2,1.3,.4,1) both}.pop.late{animation-delay:.7s}@keyframes pop{0%{opacity:0;transform:translateY(12px) scale(.94)}100%{opacity:1;transform:none}}

.house{position:relative;display:flex;flex-wrap:wrap;gap:16px;margin-top:26px}.house>svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}.house>.talk{position:relative;z-index:1;flex:1 1 100%;max-width:820px;min-height:0;padding:10px 0}
.roomy{flex:1 1 auto;padding:14px 14px 16px;border:var(--pen) solid var(--text);border-radius:20px}.roomy h3{font-size:18px;margin-bottom:12px}
.things{display:flex;flex-wrap:wrap;gap:12px 8px}.thing{display:grid;justify-items:center;gap:6px;width:86px;font-size:12.500px;line-height:1.2;align-content:start;transition:opacity .25s}.thing span{overflow-wrap:anywhere}
.arc{fill:none;stroke:var(--text);stroke-width:2;opacity:.34;transition:opacity .25s}.arc.maybe{stroke-dasharray:1 8;stroke-linecap:round;stroke-width:3}.arc.broken{stroke:var(--red);stroke-dasharray:3 7;stroke-width:3.5;opacity:.9}.run{fill:var(--text)}
.house.pick .arc{opacity:.05}.house.pick .arc.on{opacity:1;stroke-width:3.5}.house.pick .run{opacity:0}.house.pick .thing:not(.on){opacity:.35}
.legend{display:flex;flex-wrap:wrap;gap:8px 20px;margin-top:20px;font-size:15px}.legend span{display:inline-flex;align-items:center;gap:8px}.legend .disc{--s:22px;--pen:2px}

.finding{display:grid;gap:14px 40px;padding:26px 0;border-top:var(--pen) solid var(--text)}.finding .tag{display:inline-flex;gap:9px;align-items:center;margin-bottom:9px;font-size:14px}.finding .tag i{width:15px;height:15px;border-radius:50%;border:2px solid var(--text);background:var(--c)}
.finding h3{font-size:clamp(24px,2.8cqw,31px);margin-bottom:9px}.finding .do{margin-top:10px}.finding .do b{font-weight:700}
.chart{position:relative;background:#fff;color:#000;border:var(--pen) solid #000;border-radius:16px;padding:12px;align-self:start}.chart svg{display:block;width:100%;height:auto;overflow:visible;font:500 11.500px/1 "Segoe UI",Roboto,Arial,sans-serif}.chart text{fill:#333}.chart .strong{fill:#000;font-weight:700}
.tip{position:absolute;pointer-events:none;padding:4px 9px;border-radius:8px;background:#000;color:#fff;font-size:12.500px;white-space:nowrap;transform:translate(-50%,-135%);opacity:0;transition:opacity .12s}
details{padding:20px 0;border-top:var(--pen) solid var(--text)}summary{cursor:pointer;font-size:18px}details .finding{border-top-width:1px}.fine{padding-top:22px;border-top:var(--pen) solid var(--text);max-width:none}

.bins{display:grid;gap:12px;margin-top:26px}.bin{border:var(--pen) solid var(--text);border-radius:20px;padding:14px;display:grid;grid-template-columns:104px 1fr;gap:12px;align-items:start}.bin .head{order:-1}.bin.never{border-style:dashed}
.bin .big{font-size:44px}.bin small{display:block;font-size:14px;line-height:1.25}.stack{display:flex;flex-wrap:wrap;gap:6px;align-content:flex-end}.stack .disc{--s:42px;--pen:2.5px}
.moved{box-shadow:0 0 0 5px var(--amber)}.effect{min-height:1.6em;margin-top:16px}
.tools{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:14px}input{font:inherit;color:inherit;min-height:46px;padding:0 18px;border:var(--pen) solid var(--text);border-radius:99px;background:none;min-width:min(280px,100%)}input::placeholder{color:inherit;opacity:.7}
.wide{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15.500px;line-height:1.35}th{font-weight:400;text-align:left;font-size:14px;padding:8px 14px 8px 0;border-bottom:var(--pen) solid var(--text);white-space:nowrap}td{padding:11px 14px 11px 0;border-bottom:1px solid color-mix(in srgb,var(--text) 34%,transparent);vertical-align:top}
td:first-child{min-width:190px}td .in{display:flex;gap:10px;align-items:center}td .disc{--s:34px;--pen:2px}td .by{font-weight:700}td.know{white-space:nowrap}
.bar{display:flex;gap:12px;align-items:center;min-height:46px}.bar .menu{display:none;font-size:26px;line-height:1;width:46px;height:46px}:host([narrow]) .bar .menu{display:block}.bar .pill{margin-left:auto}
footer{padding-top:56px;display:grid;gap:18px;font-size:15px}
.empty{display:grid;gap:22px;min-height:60vh;align-content:center;justify-items:start}
@container (min-width:860px){
 .hero{grid-template-columns:minmax(0,1.02fr) minmax(0,1fr);min-height:540px;padding-top:0}.finding.drawn{grid-template-columns:minmax(0,1fr) minmax(0,400px)}
 .bins{grid-template-columns:repeat(5,1fr)}.bin{grid-template-columns:1fr;grid-template-rows:auto 1fr;min-height:300px}.bin .head{order:2}.bin{grid-template-rows:1fr auto}.stack{align-self:end}
}
@container (max-width:560px){.who figure{width:92px}.who .disc{--s:76px}.bubble{margin-bottom:44px;padding:12px 16px}table,tbody,tr,td{display:block}thead{display:none}td{border:0;padding:2px 0}tr{padding:14px 0;border-bottom:1px solid var(--text);display:block}td.know::before{content:attr(data-label) " "}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.run{display:none}}
@media print{.hero{min-height:0}.pills,.tools,footer .pill{display:none}}
`;

  const make = (tag, cls, html) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html !== undefined) e.innerHTML = html;
    return e;
  };
  const safe = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const calm = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

  function font(url) {
    if ([...document.fonts].some((f) => f.family.includes("Round Pen"))) return Promise.resolve();
    const f = new FontFace("Round Pen", `url(${url}) format("woff")`);
    document.fonts.add(f);
    return f.load().catch(() => {});
  }

  function render(root, data, bar) {
    const ui = data.ui, D = data.devices, COLOUR = { fault: "var(--red)", warning: "var(--amber)", note: "transparent" };
    const number = (x) => (Math.abs(x) >= 100 || x === Math.round(x) ? String(Math.round(x)) : x.toFixed(Math.abs(x) >= 10 ? 1 : 2));
    const page = make("div", "page");
    const disc = (d, tag = "span") => {
      const e = make(tag, "disc " + d.state, icon(d.kind));
      return e;
    };

    // --- the opening: a title that says it all, and the devices that are questioned one by one
    const hero = make("header", "hero");
    const left = make("div", "", `<h1>${safe(ui.title_a)}<br>${safe(ui.title_b)}</h1><p>${safe(ui.lead)}</p>`);
    const pills = make("div", "pills");
    for (const [state, label] of [["fault", ui.faults], ["warning", ui.warnings]]) {
      const n = data.findings.filter((f) => f.state === state).length;
      if (n) pills.append(Object.assign(make("button", "pill", `<i style="--c:${COLOUR[state]}"></i>${safe(label.replace("{n}", n))}`), { onclick: () => findings.scrollIntoView({ behavior: calm() ? "auto" : "smooth" }) }));
    }
    if (!pills.children.length) pills.append(make("span", "pill", safe(ui.none)));
    left.append(pills);
    const talk = make("div", "talk");
    talk.setAttribute("aria-live", "polite");
    hero.append(left, talk);

    function question(i, w = 0) {
      const d = D[i], by = d.witnesses[w], other = by && by.id !== null ? D[by.id] : null;
      talk.innerHTML = "";
      const a = make("div", "who a pop"), fa = make("figure");
      fa.append(disc(d), make("span", "", safe(d.name)));
      a.append(fa, make("div", "bubble", `<b>${safe(d.says)}</b>`));
      const b = make("div", "who b pop late" + (by ? "" : " nobody"));
      if (by) {
        const fb = make("figure");
        fb.append(disc(other || { state: "seen", kind: "eye" }), make("span", "", safe(by.name)));
        b.append(fb);
      }
      b.append(make("div", "bubble", `<b>${safe(by ? by.say : d.nobody)}</b>`));
      talk.append(a, b);
    }

    // --- the house: rooms, devices, and who vouches for whom
    const house = make("section", "", `<h2>${safe(ui.house)}</h2><p>${safe(ui.house_text)}</p>`);
    const plan = make("div", "house"), arcs = document.createElementNS("http://www.w3.org/2000/svg", "svg"), rooms = new Map(), spots = [];
    D.forEach((d, i) => rooms.set(d.area || "", [...(rooms.get(d.area || "") || []), i]));
    for (const [area, list] of [...rooms].sort((a, b) => (a[0] ? 0 : 1) - (b[0] ? 0 : 1) || b[1].length - a[1].length)) {
      const box = make("div", "roomy", `<h3>${safe(area || ui.elsewhere)}</h3>`), things = make("div", "things");
      for (const i of list) {
        const d = D[i], b = make("button", "thing");
        b.append(disc(d), make("span", "", safe(area && d.name.toLowerCase().startsWith(area.toLowerCase() + " ") ? d.name.slice(area.length + 1) : d.name)));
        b.setAttribute("aria-label", `${d.name}: ${ui.state[d.state]}`);
        b.onmouseenter = () => pick(i);
        b.onmouseleave = () => pick(chosen);
        b.onclick = () => {
          chosen = chosen === i ? null : i;
          pick(chosen);
          if (chosen !== null) answer(b, i);
        };
        spots[i] = b;
        things.append(b);
      }
      box.append(things);
      plan.append(box);
    }
    plan.append(arcs);
    let chosen = null;
    const reply = make("div", "talk");
    reply.hidden = true;
    function answer(b, i) {
      stop();
      question(i);
      const copy = talk.cloneNode(true);
      reply.replaceChildren(...copy.childNodes);
      for (const w of D[i].witnesses.slice(1, 4)) reply.append(make("p", "", `<b>${safe(w.name)}</b>: ${safe(w.say)}`));
      reply.hidden = false;
      b.closest(".roomy").after(reply);
      draw();
    }
    function pick(i) {
      plan.classList.toggle("pick", i !== null);
      if (i === null) return;
      const near = new Set([i]);
      for (const a of arcs.querySelectorAll(".arc")) {
        const on = +a.dataset.a === i || +a.dataset.b === i;
        a.classList.toggle("on", on);
        if (on) near.add(+a.dataset.a).add(+a.dataset.b);
      }
      spots.forEach((b, k) => b.classList.toggle("on", near.has(k)));
    }
    function draw() {
      const at = plan.getBoundingClientRect(), centre = (i) => {
        const r = spots[i].firstChild.getBoundingClientRect();
        return [r.left - at.left + r.width / 2, r.top - at.top + r.height / 2, r.width / 2 + 3];
      };
      let out = "", n = 0;
      const seen = new Set();
      D.forEach((d, i) => d.witnesses.forEach((w, k) => {
        const key = [i, w.id].sort().join();
        if (w.id === null || w.id === i || seen.has(key) || k > 2 && !w.broken) return;
        seen.add(key);
        const [x1, y1, r1] = centre(i), [x2, y2, r2] = centre(w.id), dx = x2 - x1, dy = y2 - y1, l = Math.hypot(dx, dy) || 1;
        const cx = (x1 + x2) / 2 - dy * 0.16, cy = (y1 + y2) / 2 + dx * 0.16 - Math.min(40, l * 0.1);
        const a = Math.hypot(cx - x1, cy - y1) || 1, b = Math.hypot(cx - x2, cy - y2) || 1;
        const path = `M${(x1 + (cx - x1) / a * r1).toFixed(1)} ${(y1 + (cy - y1) / a * r1).toFixed(1)}Q${cx.toFixed(1)} ${cy.toFixed(1)} ${(x2 + (cx - x2) / b * r2).toFixed(1)} ${(y2 + (cy - y2) / b * r2).toFixed(1)}`;
        out += `<path class="arc${w.broken ? " broken" : w.shared ? " maybe" : ""}" data-a="${i}" data-b="${w.id}" d="${path}"/>`;
        if (!w.broken && !w.shared && k === 0 && n++ < 40) out += `<circle class="run" r="4"><animateMotion dur="${(1.6 + l / 260).toFixed(1)}s" begin="-${(n * 0.37 % 3).toFixed(2)}s" repeatCount="indefinite" path="${path}"/></circle>`;
      }));
      arcs.innerHTML = out;
      pick(chosen);
    }
    const legend = make("div", "legend");
    for (const s of Object.keys(ui.state)) if (data.count[s]) legend.append(make("span", "", `<i class="disc ${s}"></i>${safe(ui.state[s])} (${data.count[s]})`));
    house.append(plan, legend);

    // --- what to look at, with the evidence
    const findings = make("section", "", `<h2>${safe(ui.findings)}</h2>`);
    const one = (f) => {
      const e = make("article", "finding" + (f.chart ? " drawn" : "")), t = make("div");
      t.innerHTML = `<div class="tag"><i style="--c:${COLOUR[f.state]}"></i>${safe([f.state === "note" ? "" : ui.state[f.state], f.area].filter(Boolean).join(", "))}</div><h3>${safe(f.title)}</h3><p>${safe(f.text)}</p><p class="do"><b>${safe(ui.do)}</b> ${safe(f.do)}</p>`;
      e.append(t);
      if (f.chart) e.append(chart(f));
      return e;
    };
    const large = data.findings.filter((f) => f.state !== "note"), small = data.findings.filter((f) => f.state === "note");
    findings.append(...(large.length ? large.map(one) : [make("p", "", safe(ui.none) + ".")]));
    if (small.length) {
      const more = make("details", "", `<summary>${safe(ui.notes)} (${small.length})</summary>`);
      more.append(...small.map(one));
      findings.append(more);
    }
    if (data.fine.length) findings.append(make("p", "fine", `<b>${safe(ui.fine)}</b> ${safe(data.fine.join(", "))}.`));

    // --- charts, small and all alike: evidence in black, what is wrong in red
    function chart(f) {
      const c = f.chart, W = 376, H = 210, L = 40, R = 14, T = { points: 30, hits: 28 }[c.type] || 16, B = 34, box = make("div", "chart"), tip = make("div", "tip"), marks = [];
      const text = (x, y, s, more = "") => `<text x="${x}" y="${y}" ${more}>${safe(s)}</text>`;
      const scale = (a, b, p, q) => (v) => p + ((v - a) / (b - a || 1)) * (q - p);
      const ticks = (a, b, n) => {
        const raw = (b - a) / n, m = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 5, 10].map((k) => k * m).find((k) => k >= raw), out = [];
        for (let v = Math.ceil(a / s) * s; v <= b + 1e-9; v += s) out.push(Math.abs(v) < 1e-9 ? 0 : v);
        return out;
      };
      let g = "";
      const axis = (x, a, b, label) => {
        g += `<path d="M${L} ${H - B}H${W - R}" stroke="#000" stroke-width="1.500"/>` + ticks(a, b, 5).map((v) => text(x(v), H - B + 15, number(v), 'text-anchor="middle"')).join("") + text((L + W - R) / 2, H - 3, label, 'text-anchor="middle"');
      };
      if (c.type === "hits") {
        const x = scale(c.t[0], c.t[c.t.length - 1], L, W - R), y = scale(0, 100, H - B - 18, T), rate = c.h.map((_, i) => {
          const s = c.h.slice(Math.max(0, i - 7), i + 1);
          return 100 * s.reduce((a, b) => a + b, 0) / s.length;
        });
        const day = (t) => { const d = new Date((t + data.shift) * 1000); return `${d.getUTCDate()} ${data.months[d.getUTCMonth()]}`; }; // the days of the home, not those of the reader
        g += [0, 50, 100].map((v) => `<path d="M${L} ${y(v)}H${W - R}" stroke="#ddd"/>` + text(L - 7, y(v) + 4, v + "%", 'text-anchor="end"')).join("");
        g += `<path d="M${L} ${y(100 * c.chance)}H${W - R}" stroke="#000" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(L + 4, y(100 * c.chance) - 5, ui.chart.chance);
        g += `<path d="M${x(c.when)} ${T - 6}V${H - B}" stroke="#d92d20" stroke-width="2"/>` + text(Math.min(W - 24, Math.max(24, x(c.when))), T - 11, day(c.when), 'class="strong" text-anchor="middle"');
        g += `<path d="${rate.map((v, i) => (i ? "L" : "M") + x(c.t[i]).toFixed(1) + " " + y(v).toFixed(1)).join("")}" fill="none" stroke="#000" stroke-width="2" stroke-linejoin="round"/>`;
        c.t.forEach((t, i) => { g += `<path d="M${x(t).toFixed(1)} ${H - B - 9}v${c.h[i] ? -8 : 8}" stroke="${c.h[i] ? "#000" : "#d92d20"}" stroke-width="2"/>`; marks.push([x(t), H - B - 9, `${day(t)}: ${c.h[i] ? ui.chart.hits : ui.chart.misses}`]); });
        g += text(L, H - 12, day(c.t[0])) + text(W - R, H - 12, day(c.t[c.t.length - 1]), 'text-anchor="end"');
      } else if (c.type === "points") {
        const far = (v, q) => { const s = v.map(Math.abs).sort((a, b) => a - b); return s[Math.floor(q * (s.length - 1))] * 1.12; }, mx = far(c.x, 0.97), my = 1.5 * mx * Math.max(Math.abs(c.line), Math.abs(c.ideal));
        const x = scale(-mx, mx, L, W - R), y = scale(-my, my, H - B, T), line = (k, look) => { const e = Math.min(mx, my / Math.abs(k || 1e-9)); return `<path d="M${x(-e)} ${y(-e * k)}L${x(e)} ${y(e * k)}" ${look}/>`; };
        g += `<path d="M${L} ${y(0)}H${W - R}M${x(0)} ${T}V${H - B}" stroke="#ccc"/>` + ticks(-my, my, 5).map((v) => text(L - 7, y(v) + 4, number(v), 'text-anchor="end"')).join("");
        axis(x, -mx, mx, ui.chart[c.xlabel]);
        c.x.forEach((v, i) => { // a point beyond the edge stays on the edge, hollow
          const px = x(Math.max(-mx, Math.min(mx, v))), py = y(Math.max(-my, Math.min(my, c.y[i]))), out = Math.abs(v) > mx || Math.abs(c.y[i]) > my;
          g += `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="3" ${out ? 'fill="none" stroke="#000" stroke-opacity=".35"' : 'fill="#000" fill-opacity=".32"'}/>`;
          marks.push([px, py, `${number(v)} → ${number(c.y[i])}`]);
        });
        g += line(c.ideal, 'stroke="#000" stroke-width="1.500" stroke-dasharray="2 5" stroke-linecap="round"') + line(c.line, 'stroke="#d92d20" stroke-width="2.500" stroke-linecap="round"');
        g += text(0, 9, ui.chart[c.ylabel]) + `<path d="M${W - 176} 5h16" stroke="#d92d20" stroke-width="2.500"/>` + text(W - 155, 9, ui.chart.found, 'class="strong"') + `<path d="M${W - 106} 5h16" stroke="#000" stroke-width="1.500" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(W, 9, ui.chart.ideal, 'text-anchor="end"');
      } else if (c.type === "before") {
        const all = [...c.then, ...c.usually].sort((a, b) => a - b), a = all[Math.floor(all.length * 0.005)], b = all[Math.ceil((all.length - 1) * 0.995)], pad = (b - a) * 0.06 || 1, x = scale(a - pad, b + pad, 14, W - R);
        const middle = (v) => [...v].sort((p, q) => p - q)[Math.floor(v.length / 2)];
        [[c.then, 58, "#d92d20", ui.chart.then], [c.usually, 134, "#000", ui.chart.usually]].forEach(([v, y, colour, label]) => {
          g += text(14, y - 26, label, 'class="strong"');
          v.forEach((q, i) => { if (q >= a - pad && q <= b + pad) { const up = y + ((i * 7) % 11) * 1.700 - 8; g += `<circle cx="${x(q).toFixed(1)}" cy="${up.toFixed(1)}" r="${colour === "#000" ? 2.5 : 4}" fill="${colour}" fill-opacity="${colour === "#000" ? 0.3 : 0.85}"/>`; marks.push([x(q), up, number(q)]); } });
          const m = middle(v);
          g += `<path d="M${x(m)} ${y - 15}V${y + 17}" stroke="${colour}" stroke-width="3" stroke-linecap="round"/>` + text(x(m), y + 31, number(m), 'class="strong" text-anchor="middle"');
        });
        g += `<path d="M14 ${H - B + 4}H${W - R}" stroke="#000" stroke-width="1.500"/>` + ticks(a - pad, b + pad, 5).map((v) => text(x(v), H - B + 18, number(v), 'text-anchor="middle"')).join("") + text((14 + W - R) / 2, H - 1, c.label, 'text-anchor="middle"');
      } else if (c.type === "days") { // one row for each day: black while it works, red from when it is wrong, a dashed box while it is silent
        const DAY = 86400, home = (t) => t + data.shift, first = Math.floor(home(c.since) / DAY) + 1, n = Math.floor(home(c.until) / DAY) - first + 1, x = scale(0, 24, L + 10, W - R), high = (H - B - T) / n, thick = Math.min(high - 6, 15);
        const name = (d) => { const q = new Date(d * DAY * 1000); return `${q.getUTCDate()} ${data.months[q.getUTCMonth()]}`; }, clock = (s) => `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}`;
        const pieces = (a, b, draw) => { for (a = home(a), b = home(b); a < b;) { const d = Math.floor(a / DAY), e = Math.min(b, (d + 1) * DAY); if (d >= first) draw(x((a - d * DAY) / 3600), x((e - d * DAY) / 3600), T + (d - first + 0.5) * high, d, a - d * DAY); a = e; } };
        for (let d = 0; d < n; d++) g += text(L + 2, T + (d + 0.5) * high + 4, name(first + d), 'text-anchor="end"') + `<path d="M${x(0)} ${T + (d + 0.5) * high}H${W - R}" stroke="#ddd"/>`;
        c.runs.forEach(([a, b]) => pieces(a, b, (p, q, y, d, s) => { g += `<rect x="${p.toFixed(1)}" y="${(y - thick / 2).toFixed(1)}" width="${Math.max(1.2, q - p).toFixed(1)}" height="${thick.toFixed(1)}" fill="${c.red !== null && a >= c.red ? "#d92d20" : "#000"}"/>`; marks.push([(p + q) / 2, y, `${name(d)}, ${clock(s)}`]); }));
        if (c.silence !== null) pieces(c.silence, c.until, (p, q, y) => { g += `<rect x="${p.toFixed(1)}" y="${(y - thick / 2).toFixed(1)}" width="${(q - p).toFixed(1)}" height="${thick.toFixed(1)}" rx="3" fill="#d92d20" fill-opacity=".12" stroke="#d92d20" stroke-width="1.500" stroke-dasharray="3 4"/>`; });
        g += [0, 6, 12, 18, 24].map((v) => text(x(v), H - B + 15, v, 'text-anchor="middle"')).join("") + text((x(0) + W - R) / 2, H - 3, ui.chart.hour, 'text-anchor="middle"');
      } else if (c.type === "bars") {
        const lo = Math.min(...c.v, c.limits[0]) - 2, hi = Math.max(...c.v, c.limits[1]) + 2, n = 34, w = (hi - lo) / n, k = Array(n).fill(0);
        c.v.forEach((v) => k[Math.min(n - 1, Math.floor((v - lo) / w))]++);
        const x = scale(lo, hi, L - 24, W - R), y = scale(0, Math.max(...k), H - B, T + 14);
        k.forEach((q, i) => { if (q) { const a = lo + i * w, out = a + w / 2 < c.limits[0] || a + w / 2 > c.limits[1]; g += `<rect x="${(x(a) + 1).toFixed(1)}" y="${y(q).toFixed(1)}" width="${(x(a + w) - x(a) - 2).toFixed(1)}" height="${(H - B - y(q)).toFixed(1)}" rx="2" fill="${out ? "#d92d20" : "#000"}"/>`; marks.push([x(a + w / 2), y(q), `${number(a)}–${number(a + w)}: ${Math.round(100 * q / c.v.length)}%`]); } });
        c.limits.forEach((v, i) => { g += `<path d="M${x(v)} ${T}V${H - B}" stroke="#d92d20" stroke-width="1.500" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(x(v) + (i ? -5 : 5), T + 6, `${ui.chart.limit} ${number(v)}`, `text-anchor="${i ? "end" : "start"}"`); });
        g += `<path d="M${L - 24} ${H - B}H${W - R}" stroke="#000" stroke-width="1.500"/>` + ticks(lo, hi, 5).map((v) => text(x(v), H - B + 15, number(v), 'text-anchor="middle"')).join("") + text((L + W - R) / 2 - 12, H - 3, ui.chart[c.xlabel], 'text-anchor="middle"');
      }
      box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${safe(f.text)}">${g}<circle r="6" fill="none" stroke="#000" stroke-width="2" opacity="0"/></svg>`;
      box.append(tip);
      const svg = box.firstChild, ring = svg.lastChild;
      svg.onpointermove = (e) => {
        const r = svg.getBoundingClientRect(), k = W / r.width, px = (e.clientX - r.left) * k, py = (e.clientY - r.top) * k;
        let best = null, near = 900;
        for (const m of marks) { const d = (m[0] - px) ** 2 + ((m[1] - py) * 0.6) ** 2; if (d < near) { near = d; best = m; } }
        tip.style.opacity = ring.style.opacity = best ? 1 : 0;
        if (best) {
          ring.setAttribute("cx", best[0]);
          ring.setAttribute("cy", best[1]);
          tip.textContent = best[2];
          tip.style.left = Math.min(Math.max(best[0] / k, 60), r.width - 40) + 12 + "px";
          tip.style.top = best[1] / k + 12 + "px";
        }
      };
      svg.onpointerleave = () => { tip.style.opacity = ring.style.opacity = 0; };
      return box;
    }

    // --- how long before you know, today and with one more sensor
    const when = make("section", "", `<h2>${safe(ui.when)}</h2><p>${safe(ui.when_text)}</p>`), bins = make("div", "bins");
    const judged = D.map((d, i) => i).filter((i) => !D[i].dead && !["absent", "idle"].includes(D[i].state)), bin = (days) => (days === null ? 4 : days < 1 ? 0 : days <= 7 ? 1 : days <= 31 ? 2 : 3);
    const stacks = ui.bins.map((label, i) => {
      const e = make("div", "bin" + (i === 4 ? " never" : ""), `<div class="head"><span class="big"></span><small>${safe(label)}</small></div>`), s = make("div", "stack");
      e.prepend(s);
      bins.append(e);
      return s;
    });
    const chips = new Map(judged.map((i) => {
      const e = disc(D[i]);
      e.title = `${D[i].name}: ${D[i].know}`;
      return [i, e];
    }));
    function sort(days, moved = []) {
      const from = new Map([...chips].map(([i, e]) => [i, e.getBoundingClientRect()]));
      for (const i of [...judged].sort((a, b) => D[a].kind.localeCompare(D[b].kind))) stacks[bin(days.has(i) ? days.get(i) : D[i].days)].append(chips.get(i));
      stacks.forEach((s) => { s.parentNode.querySelector(".big").textContent = s.children.length; });
      for (const [i, e] of chips) {
        const a = from.get(i), b = e.getBoundingClientRect();
        e.classList.toggle("moved", moved.includes(i));
        if (a.width && !calm() && (a.left !== b.left || a.top !== b.top)) e.animate([{ transform: `translate(${a.left - b.left}px,${a.top - b.top}px)` }, { transform: "none" }], { duration: moved.includes(i) ? 900 : 450, easing: "cubic-bezier(.3,0,.1,1)" });
      }
    }
    const choices = make("div", "pills"), effect = make("p", "effect");
    const options = [{ title: ui.today, text: "", devices: [] }, ...data.advice];
    options.forEach((o, k) => {
      const b = make("button", "pill", safe(o.title));
      b.setAttribute("aria-pressed", k === 0);
      b.onclick = () => {
        [...choices.children].forEach((c) => c.setAttribute("aria-pressed", c === b));
        sort(new Map(o.devices), o.devices.map((q) => q[0]));
        effect.textContent = o.text;
      };
      choices.append(b);
    });
    when.append(bins, make("h3", "", safe(ui.advice)));
    when.lastChild.style.marginTop = "34px";
    when.append(...(data.advice.length ? [choices, effect] : [make("p", "", safe(ui.advice_none))]));
    choices.style.marginTop = "16px";

    // --- every device, in words
    const list = make("section", "", `<h2>${safe(ui.devices)}</h2>`), tools = make("div", "tools"), search = make("input");
    search.type = "search";
    search.placeholder = ui.search;
    search.setAttribute("aria-label", ui.search);
    tools.append(search);
    const table = make("table", "", `<thead><tr><th>${safe(ui.device)}</th><th>${safe(ui.room)}</th><th>${safe(ui.who)}</th><th>${safe(ui.know)}</th></tr></thead>`), body = make("tbody");
    const rank = ["fault", "warning", "unseen", "soon", "seen", "idle", "absent"];
    const lines = D.map((d, i) => i).sort((a, b) => rank.indexOf(D[a].state) - rank.indexOf(D[b].state) || D[a].name.localeCompare(D[b].name)).map((i) => {
      const d = D[i], tr = make("tr"), first = make("td"), into = make("div", "in");
      into.append(disc(d), make("span", "", safe(d.name)));
      first.append(into);
      tr.append(first, make("td", "", safe(d.area || "")), make("td", "", d.witnesses.length ? d.witnesses.slice(0, 2).map((w) => `<div><span class="by">${safe(w.name)}:</span> ${safe(w.say)}</div>`).join("") : safe(d.nobody)), make("td", "know", safe(d.know)));
      tr.lastChild.dataset.label = d.days === null || d.dead ? "" : ui.know;
      tr.dataset.text = `${d.name} ${d.area || ""} ${ui.state[d.state]} ${d.witnesses.map((w) => w.name).join(" ")}`.toLowerCase();
      body.append(tr);
      return tr;
    });
    search.oninput = () => { const q = search.value.trim().toLowerCase(); lines.forEach((tr) => { tr.hidden = !tr.dataset.text.includes(q); }); };
    const wide = make("div", "wide");
    table.append(body);
    wide.append(table);
    list.append(tools, wide);

    // --- the end, and a picture to show around
    const foot = make("footer", "", `<div><button class="pill full">${safe(ui.share)}</button> &nbsp;${safe(ui.share_text)}</div><p>${safe(ui.foot)}</p><p>${safe(ui.made)}. <a href="${PROJECT}" target="_blank" rel="noopener">Says Who</a></p>`);
    foot.querySelector("button").onclick = () => picture().toBlob((b) => {
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(b), download: "says-who.png" });
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    });
    function picture() {
      const c = document.createElement("canvas"), g = c.getContext("2d"), pen = '"Round Pen",Arial,sans-serif';
      [c.width, c.height] = [1200, 630];
      g.fillStyle = "#4fd6a8";
      g.fillRect(0, 0, 1200, 630);
      g.fillStyle = "#000";
      g.font = `82px ${pen}`;
      g.fillText(ui.title_a, 60, 122, 1080);
      g.fillText(ui.title_b, 60, 214, 1080);
      const n = ui.bins.map((_, i) => judged.filter((k) => bin(D[k].days) === i)), most = Math.max(...n.map((v) => v.length), 1), per = Math.max(6, Math.ceil(most / 6)), step = Math.min(30, 196 / per);
      n.forEach((v, i) => {
        const x = 60 + i * 220;
        v.forEach((k, j) => {
          g.beginPath();
          g.arc(x + step / 2 + (j % per) * step, 456 - Math.floor(j / per) * step, step * 0.38, 0, 7);
          g.fillStyle = { fault: "#d92d20", warning: "#ffb31a" }[D[k].state] || (i === 4 ? "#4fd6a8" : "#fff");
          g.fill();
          g.lineWidth = 2.5;
          g.stroke();
        });
        g.fillStyle = "#000";
        g.font = `38px ${pen}`;
        g.fillText(v.length, x, 522);
        g.font = "20px Segoe UI,Roboto,Arial,sans-serif";
        g.fillText(ui.bins[i], x + 14 + 22 * String(v.length).length, 520, 170);
      });
      g.font = `24px ${pen}`;
      g.fillText(ui.when, 60, 282, 1080);
      g.fillText("Says Who", 60, 588);
      g.font = "20px Segoe UI,Roboto,Arial,sans-serif";
      g.fillText(PROJECT.replace("https://", ""), 190, 587);
      return c;
    }

    if (bar) page.append(bar);
    page.append(hero, findings, house, when, list, foot);
    root.append(page);
    sort(new Map());

    // the questions go on by themselves until somebody touches the house: first one that is confirmed, then one that nobody can confirm, then a broken one
    const by = (s) => D.map((d, i) => i).filter((i) => D[i].state === s && (s !== "seen" || !["meter", "air"].includes(D[i].kind) || Math.random() < 0.3)).sort((a, b) => ["light", "cover", "switch", "climate", "eye"].includes(D[b].kind) - ["light", "cover", "switch", "climate", "eye"].includes(D[a].kind));
    const queue = [], groups = [by("seen"), by("unseen"), [...by("fault"), ...by("warning")].filter((i) => D[i].witnesses.length), by("seen").slice(1), by("soon")];
    for (let k = 0; k < 12; k++) for (const g of groups) if (g[k] !== undefined && !queue.includes(g[k])) queue.push(g[k]);
    if (!queue.length && D.length) queue.push(0);
    let turn = 0, timer = null;
    const next = () => { if (document.visibilityState !== "hidden" && !talk.matches(":hover")) question(queue[turn++ % queue.length]); };
    const stop = () => { clearInterval(timer); timer = null; };
    if (queue.length) {
      next();
      if (!calm() && queue.length > 1) timer = setInterval(next, 5200);
    }
    const eye = new ResizeObserver(() => draw());
    eye.observe(plan);
    draw();
    return { stop: () => { stop(); eye.disconnect(); }, picture };
  }

  function style(root) {
    const s = document.createElement("style");
    s.textContent = CSS;
    root.append(s);
  }

  // The panel in Home Assistant: the same page, with a button to ask again.
  class Panel extends HTMLElement {
    set hass(h) {
      this.home = h;
      const dark = Boolean(h.themes && h.themes.darkMode);
      this.toggleAttribute("dark", dark);
      this.toggleAttribute("light", !dark);
      this.start();
    }

    set narrow(yes) {
      this.toggleAttribute("narrow", yes);
    }

    connectedCallback() {
      this.start();
    }

    async start() {
      if (this.on || !this.home || !this.isConnected) return;
      this.on = true;
      if (!this.shadowRoot) style(this.attachShadow({ mode: "open" }));
      await font(`${this.panel.config.files}/letters.woff`);
      const unsubscribe = await this.home.connection.subscribeEvents(() => this.load(), "says_who_updated");
      if (!this.on) return unsubscribe();
      this.unsubscribe = unsubscribe;
      return this.load();
    }

    async load() {
      const answer = await this.home.callWS({ type: "says_who/page" }), ui = answer.ui, bar = make("div", "bar"), menu = make("button", "menu", "&#9776;");
      const run = make("button", "pill", safe(answer.running ? ui.panel_running : ui.panel_run));
      menu.setAttribute("aria-label", "Menu");
      menu.onclick = () => this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
      run.disabled = answer.running;
      run.onclick = () => this.home.callService("says_who", "run");
      bar.append(menu, run);
      if (this.view) this.view.stop();
      this.shadowRoot.querySelectorAll(".page").forEach((e) => e.remove());
      this.view = null;
      if (answer.page) {
        this.view = render(this.shadowRoot, answer.page, bar);
        return;
      }
      const page = make("div", "page"), empty = make("div", "empty", `<h1>Says Who</h1><p>${safe(answer.error || (answer.running ? ui.panel_running : ui.panel_empty))}</p>`);
      page.append(bar, empty);
      this.shadowRoot.append(page);
    }

    disconnectedCallback() {
      this.on = false;
      if (this.view) this.view.stop();
      if (this.unsubscribe) this.unsubscribe();
      this.unsubscribe = null;
    }
  }
  if (!customElements.get("says-who-panel")) customElements.define("says-who-panel", Panel);

  // The report: data and font are in the page.
  window.saysWho = (root, data, letters) => {
    style(root);
    return font(letters).then(() => render(root, data));
  };
})();
