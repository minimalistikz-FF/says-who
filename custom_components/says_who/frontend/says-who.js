/* Says Who: the page of a diagnosis. The same file draws the panel in Home Assistant and the report (says-who.html).
   It has no words of its own: sentences and labels arrive with the data. Surfaces and text follow the theme of the home;
   colour is kept for the evidence alone: noticed, worth a look, not working. */
(() => {
  "use strict";
  const PROJECT = "https://github.com/minimalistikz-FF/says-who", DAY = 86400, HIGH = 24, TALL = 72;

  const CSS = `
:host,.says-who{
  --ground:var(--primary-background-color,#f2f4f3);--panel:var(--card-background-color,#fff);--ink:var(--primary-text-color,#17201d);--soft:var(--secondary-text-color,#5a6662);--hair:var(--divider-color,#dbe1de);
  --yes:#00856a;--odd:#c28200;--bad:#b3202c;--mute:color-mix(in srgb,var(--ink) 50%,transparent);
  display:block;box-sizing:border-box;min-height:100vh;background:var(--ground);color:var(--ink);
  font:400 14px/1.5 var(--ha-font-family-body,Roboto),"Segoe UI",system-ui,"Helvetica Neue",Arial,sans-serif;-webkit-font-smoothing:antialiased;color-scheme:light}
:host([dark]){--yes:#4fd6a8;--odd:#efb23f;--bad:#ff6d5f;color-scheme:dark}
@media (prefers-color-scheme:dark){.says-who{--ground:#121516;--panel:#1b2021;--ink:#e8ecea;--soft:#98a39f;--hair:#2b3132;--yes:#4fd6a8;--odd:#efb23f;--bad:#ff6d5f;color-scheme:dark}}
*,*::before,*::after{box-sizing:border-box}
.page{container:page/inline-size;max-width:1720px;margin:auto;padding:0 clamp(16px,2.6vw,44px) 56px}
h1,h2,h3,h4,p,ol,ul{margin:0;padding:0;font-weight:400}ol,ul{list-style:none}
h1,h2,.brand,.number{font-family:"Minimalistikz Light","Segoe UI Light",Roboto,system-ui,sans-serif;font-weight:300}
h1{font-size:clamp(34px,3.6cqi,54px);line-height:1.08;text-wrap:balance}
h2{font-size:25px;line-height:1.2}
a{color:inherit;text-underline-offset:.2em;text-decoration-color:var(--mute)}
button{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;cursor:pointer;text-align:inherit}
:focus-visible{outline:2px solid var(--ink);outline-offset:3px;border-radius:6px}
[hidden]{display:none!important}

.top{display:flex;align-items:center;gap:16px;min-height:64px}
.brand{font-size:21px;white-space:nowrap}
.made{margin-left:auto;color:var(--soft)}
.pill{display:inline-flex;align-items:center;justify-content:center;min-height:38px;padding:0 18px;border:1px solid var(--mute);border-radius:99px;white-space:nowrap;transition:background .2s,border-color .2s}
.pill:hover{background:color-mix(in srgb,var(--ink) 8%,transparent);border-color:var(--ink)}
.pill[disabled]{opacity:.6;cursor:default}
.menu{display:none;width:40px;height:40px;margin-left:-8px;font-size:20px;text-align:center}
:host([narrow]) .menu{display:block}

.split{display:grid;grid-template-columns:minmax(330px,430px) minmax(0,1fr);gap:0 clamp(36px,4vw,72px);align-items:start;padding-top:18px}
.lead{margin-top:16px;font-size:17px;line-height:1.45}
.what{margin-top:14px;color:var(--soft);max-width:34em}

.group{margin-top:34px}
.group>h3{display:flex;justify-content:space-between;padding-bottom:9px;border-bottom:1px solid var(--hair);color:var(--soft)}
.issue{border-bottom:1px solid var(--hair)}
.issue>button{display:grid;grid-template-columns:3px 1fr 12px;gap:14px;align-items:center;width:100%;padding:13px 0;font-size:16px;line-height:1.35}
.tick{align-self:center;width:3px;height:19px;border-radius:2px;background:var(--c)}
.fault{--c:var(--bad)}.warning{--c:var(--odd)}.seen{--c:var(--yes)}.soon,.unseen,.idle,.absent{--c:var(--mute)}
.issue>button::after,.fold>summary::after{content:"";width:8px;height:8px;border:solid var(--soft);border-width:0 1.5px 1.5px 0;transform:translateY(-2px) rotate(45deg);transition:transform .2s}
.issue>button[aria-expanded=true]::after,.fold[open]>summary::after{transform:translateY(2px) rotate(225deg)}
.issue>button:hover span{text-decoration:underline;text-decoration-color:var(--mute);text-underline-offset:.25em}
.told{padding:0 0 20px 17px}
.told p+p,.told h4{margin-top:12px}
.told h4{font-weight:500}.detail h4{margin-bottom:6px;color:var(--soft)}
.told .also{color:var(--soft)}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.acts .pill{min-height:34px;padding:0 14px}

.week{container:week/inline-size;min-width:0}
.week>header{display:flex;flex-wrap:wrap;gap:8px 28px;align-items:end;justify-content:space-between}
.week>header p{margin-top:4px;color:var(--soft)}
.legend{display:flex;flex-wrap:wrap;gap:4px 20px;color:var(--soft);font-size:13px}
.legend span{display:inline-flex;align-items:center;gap:8px}
.legend i{width:2px;height:14px;border-radius:1px;background:var(--c)}.legend i.low{height:8px}
.legend i.hole{width:18px;height:1px;background:linear-gradient(90deg,var(--soft) 35%,transparent 35% 65%,var(--soft) 65%)}
.board{--room:112px;--name:150px;--by:190px;--line:${HIGH}px;position:relative;margin-top:14px;padding-top:26px;touch-action:pan-y}
.over{position:absolute;inset:0 var(--by) 0 calc(var(--room) + var(--name));pointer-events:none}
.over .day{position:absolute;top:0;bottom:0;border-left:1px solid var(--hair);padding-left:7px;font-size:12px;line-height:18px;color:var(--soft);white-space:nowrap}
.over .day.first{border-color:transparent}
.over svg{position:absolute;inset:0;width:100%;height:100%}
.over path{fill:none;stroke:var(--yes);stroke-width:1;vector-effect:non-scaling-stroke}
.scan,.cursor{position:absolute;top:22px;bottom:0;left:0;width:1px;background:var(--ink);opacity:0}
.cursor{opacity:.55}
.row{position:relative;display:grid;grid-template-columns:var(--room) var(--name) minmax(0,1fr) var(--by);align-items:center;width:100%;min-height:var(--line);font-size:13px;line-height:1.5}
.row>span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-right:12px;transition:opacity .2s}
.row .where,.row .who{color:var(--soft)}
.row .who{padding:0 0 0 16px}
.row .device{display:flex;align-items:center;gap:8px}.row .device b{font-weight:400;overflow:hidden;text-overflow:ellipsis}
.row .tick{flex:none;height:13px}
.row.on,.row[aria-expanded=true]{--lit:color-mix(in srgb,var(--ink) 7%,transparent);background:linear-gradient(var(--lit),var(--lit)) bottom/100% var(--line) no-repeat}
.row:focus-visible{outline-offset:-2px}
.head{border-top:1px solid var(--hair)}
.focus .row:not(.on,.with)>.device,.focus .row:not(.on,.with)>.who,.focus .row:not(.on,.with)>.trace{opacity:.28}
.trace{display:block;width:100%;height:${HIGH}px;overflow:visible;transition:opacity .2s}
.trace path{fill:none;vector-effect:non-scaling-stroke;stroke-linecap:round}
.trace .rest{stroke:var(--hair);stroke-width:1}
.trace .band{stroke:var(--c);stroke-width:6;stroke-linecap:butt;opacity:.2}
.trace .m0{stroke:var(--mute);stroke-width:1.5}.trace .m2{stroke:var(--yes);stroke-width:2}.trace .m3{stroke:var(--bad);stroke-width:2}
.trace .wave{stroke:var(--c);stroke-width:1.5;stroke-linejoin:round}
.pulse{--line:${TALL + 8}px}.pulse .trace{height:${TALL}px}
.trace .area{fill:var(--c);opacity:.13;stroke:none}
.board.new .trace{animation:reveal 1.7s linear both}.board.new .scan,.board.busy .scan{animation:scan 1.7s linear both}
.board.busy .scan{animation-iteration-count:infinite;animation-duration:3.2s}
@keyframes reveal{from{clip-path:inset(-4px 100% -4px 0)}to{clip-path:inset(-4px 0 -4px 0)}}
@keyframes scan{from{left:0;opacity:.8}97%{opacity:.8}to{left:100%;opacity:0}}
.tip{position:absolute;z-index:2;width:max-content;max-width:min(320px,100%);padding:6px 11px;border-radius:8px;background:var(--ink);color:var(--ground);font-size:12px;line-height:1.35;pointer-events:none;opacity:0;transition:opacity .12s}
.tip b{display:block;font-weight:500}
.detail{position:relative;display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px 40px;margin:0 0 10px;padding:16px 18px 20px;background:var(--panel);border-radius:0 0 12px 12px}
.detail li+li{margin-top:9px}.detail li b{font-weight:500}.detail p+p{margin-top:9px}
.tools{margin-top:14px}
input{font:inherit;color:inherit;width:min(100%,280px);min-height:38px;padding:0 16px;border:1px solid var(--hair);border-radius:99px;background:var(--panel)}

.below{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:48px clamp(36px,4vw,72px);margin-top:72px}
.below h2+*{margin-top:18px}
.below li+li{margin-top:16px}.below li h3{font-size:16px}.below li p{color:var(--soft)}
.steps li{display:grid;grid-template-columns:26px 1fr;color:var(--soft)}.steps .number{font-size:22px;line-height:1;color:var(--ink)}
.steps+p{margin-top:16px}
.fold{border-top:1px solid var(--hair)}.fold:last-child{border-bottom:1px solid var(--hair)}
.fold>summary{display:grid;grid-template-columns:1fr 12px;align-items:center;padding:13px 0;cursor:pointer;list-style:none;font-size:16px}.fold>summary::-webkit-details-marker{display:none}
.fold>div{padding-bottom:18px}.fold li+li{margin-top:12px}.fold .issue:last-child{border-bottom:0}
footer{display:flex;flex-wrap:wrap;gap:12px 28px;align-items:center;margin-top:56px;color:var(--soft);font-size:13px}
footer .pill{color:var(--ink);font-size:14px}

.chart{position:relative;margin-top:16px;max-width:460px}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.chart text{font:11px var(--ha-font-family-body,Roboto),"Segoe UI",system-ui,Arial,sans-serif;fill:var(--soft)}.chart text.strong{fill:var(--ink);font-weight:500}
.empty{max-width:640px;padding:9vh 0}.empty p{margin-top:16px;font-size:17px}

/* the room that is left counts, not the screen: Home Assistant may have its sidebar open */
@container page (max-width:1060px){.split{grid-template-columns:minmax(0,1fr);gap:52px}.answer{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:0 56px}.answer .group:first-child{margin-top:8px}}
@container page (max-width:700px){.top{gap:10px}.made{font-size:13px;line-height:1.3;text-align:right}.answer .group:first-child{margin-top:30px}}
@container week (max-width:900px){.board{--room:0px;--by:160px}.row{grid-template-columns:0 var(--name) minmax(0,1fr) var(--by)}.row .where{grid-column:1/-1;padding:13px 0 2px}.row .where:empty{display:none}.row .device{grid-column:1/3}}
@container week (max-width:760px){.over .day span{display:none}}
@container week (max-width:600px){.board{--name:118px;--by:0px;--line:32px}.row{grid-template-columns:0 var(--name) minmax(0,1fr)}.row .where{padding:16px 0 3px}.row .who{display:none}.over .day{padding-left:4px;font-size:11px}.over .day.late{font-size:0}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@media print{.top .pill,.acts,.tools,footer .pill{display:none}}
`;

  const safe = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const make = (tag, cls = "", html = "") => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });
  const pill = (label, onclick) => Object.assign(make("button", "pill", safe(label)), { onclick });
  const number = (x) => (Math.abs(x) >= 1000 ? Math.round(x).toLocaleString("en") : Math.abs(x) >= 100 || x === Math.round(x) ? String(Math.round(x)) : x.toFixed(Math.abs(x) >= 10 ? 1 : 2));
  const two = (n) => String(n).padStart(2, "0");
  const calm = () => matchMedia("(prefers-reduced-motion:reduce)").matches;

  function font(url) {
    if ([...document.fonts].some((f) => f.family.includes("Minimalistikz Light"))) return Promise.resolve();
    const f = new FontFace("Minimalistikz Light", `url(${url}) format("woff")`);
    document.fonts.add(f);
    return f.load().catch(() => {});
  }

  /* `live` is Home Assistant: { bar, running, fresh, ignore(keys, yes), open(id) }. The report has none, and shows only what can be read. */
  function render(root, data, live) {
    const ui = data.ui, D = data.devices, life = data.life, long = life.slots * life.slot, page = make("div", "page"), rows = [];
    const at = (t) => { const d = new Date((t + data.shift) * 1000); return { week: ui.days[d.getUTCDay()], day: d.getUTCDate(), month: data.months[d.getUTCMonth()], time: `${two(d.getUTCHours())}:${two(d.getUTCMinutes())}` }; }; // the hours of the home, not those of the reader
    const date = (t) => { const q = at(t); return `${q.day} ${q.month}`; };

    // --- the answer: what is wrong, how we know, what to do
    const answer = make("section", "answer"), listed = data.issues.some((q) => !q.ignored), list = make("div");
    answer.append(make("div", "", `<h1>${safe(ui.title)}</h1><p class="lead">${safe(ui.lead)}</p><p class="what">${safe(ui.what)}${live ? " " + safe(ui.todo[listed ? "some" : "none"]) : ""}</p>`), list);
    const first = data.issues.findIndex((q) => q.state === "fault" && !q.ignored), entries = data.issues.map((q, i) => {
      const e = make("div", "issue " + q.state), head = make("button", "", `<i class="tick"></i><span>${safe(q.title)}</span>`), told = make("div", "told"), acts = make("div", "acts"), drawn = [q, ...q.more].filter((f) => f.chart);
      let more = "";
      told.innerHTML = `<p>${safe(q.text)}</p>${q.do ? `<h4>${safe(ui.do)}</h4><p>${safe(q.do)}</p>` : ""}${q.more.map((m) => `<p class="also">${safe(ui.also)}: ${safe(m.title)}. ${safe(m.text)}</p>`).join("")}`;
      if (drawn.length) {
        const box = make("div"), show = pill(ui.proof, () => {
          if (!box.children.length) box.append(...drawn.map(chart));
          box.hidden = !box.hidden;
          show.textContent = box.hidden ? ui.proof : ui.hide;
          show.setAttribute("aria-expanded", String(!box.hidden));
        });
        box.hidden = true;
        show.setAttribute("aria-expanded", "false");
        acts.append(show);
        more = box;
      }
      if (live && q.device !== null) acts.append(pill(ui.open, () => live.open(D[q.device].id)));
      if (live) acts.append(pill(q.ignored ? ui.again : ui.ignore, () => live.ignore(q.keys, !q.ignored)));
      if (acts.children.length) told.append(acts, more);
      const open = (yes) => { told.hidden = !yes; head.setAttribute("aria-expanded", String(yes)); };
      head.onclick = () => open(told.hidden);
      head.onpointerenter = head.onfocus = () => relate(q.device);
      head.onpointerleave = head.onblur = () => relate(null);
      open(i === first);
      e.append(head, told);
      return { e, q, open };
    });
    for (const state of ["fault", "warning"]) {
      const mine = entries.filter((v) => v.q.state === state && !v.q.ignored);
      if (!mine.length) continue;
      const g = make("div", "group", `<h3><span>${safe(ui.state[state])}</span><span>${mine.length}</span></h3>`);
      g.append(...mine.map((v) => v.e));
      list.append(g);
    }
    const put = entries.filter((v) => v.q.ignored);
    if (put.length) {
      const f = make("details", "fold group", `<summary>${safe((put.length === 1 ? ui.ignored_one : ui.ignored_more).replace("{n}", put.length))}</summary>`), box = make("div");
      box.append(...put.map((v) => v.e));
      f.append(box);
      list.append(f);
    }

    // --- the week of the home: a line for every device, a mark for everything it did
    const week = make("section", "week"), title = make("header", "", `<div><h2>${safe(ui.week)}</h2><p>${safe(ui.week_text)}</p></div>`), key = make("div", "legend"), board = make("div", "board" + (!live || live.fresh ? " new" : "") + (live && live.running ? " busy" : ""));
    const lost = D.some((d) => d.life.marks.some((m, i) => i % 2 && m === 3)), hole = D.some((d) => d.life.gaps.length);
    key.innerHTML = `<span><i style="--c:var(--yes)"></i>${safe(ui.legend.noticed)}</span><span><i class="low" style="--c:var(--mute)"></i>${safe(ui.legend.unknown)}</span>${lost ? `<span><i style="--c:var(--bad)"></i>${safe(ui.legend.lost)}</span>` : ""}${hole ? `<span><i class="hole"></i>${safe(ui.legend.gap)}</span>` : ""}`;
    title.append(key);
    const over = make("div", "over"), cursor = make("div", "cursor"), tip = make("div", "tip"), bridge = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    cursor.hidden = true;
    bridge.setAttribute("preserveAspectRatio", "none");
    for (let t = Math.floor((life.since + data.shift) / DAY) * DAY - data.shift; t < life.since + long; t += DAY) {
      const from = Math.max(0, (t - life.since) / long), q = at(t + DAY / 2);
      if ((t + DAY - life.since) / long - from < 0.1) continue;
      const e = make("div", "day" + (t < life.since ? " first" : life.since + long - t < 0.9 * DAY ? " late" : ""), `${safe(q.week)}<span> ${q.day}</span>`);
      e.style.left = 100 * from + "%";
      over.append(e);
    }
    over.append(bridge, make("div", "scan"), cursor);
    board.append(over);

    const curve = (v, top, bottom, zero) => { // readings, hour by hour or ten minutes by ten minutes
      const ok = v.filter((z) => z !== null), a = Math.min(...ok, ...(zero ? [0] : [])), b = Math.max(...ok), x = (i) => (((i + 0.5) / v.length) * life.slots).toFixed(1), y = (z) => (b - a < 1e-9 ? (top + bottom) / 2 : bottom - ((z - a) / (b - a)) * (bottom - top)).toFixed(1);
      return v.reduce((s, z, i) => s + (z === null ? "" : `${i && v[i - 1] !== null ? "L" : "M"}${x(i)} ${y(z)}`), "");
    };
    const trace = (d, pulse) => {
      const W = life.slots, H = pulse ? TALL : HIGH, mid = H / 2, q = d.life, m = [[], [], [], []], bars = (v, a, b) => v.map((x) => `M${x} ${a}V${b}`).join("");
      const tone = pulse ? "--yes" : d.state === "fault" ? "--bad" : d.by.length ? "--yes" : "--mute";
      let out = "";
      if (pulse) {
        const line = curve(life.pulse.v, 5, H - 4, true);
        out = `<path class="area" d="${line.split("M").filter(Boolean).map((p) => { const s = p.split("L"); return `M${s[0].split(" ")[0]} ${H - 4}L${p}L${s[s.length - 1].split(" ")[0]} ${H - 4}Z`; }).join("")}"/><path class="wave" d="${line}"/>`;
      } else {
        if (q.wave) out = `<path class="wave" d="${curve(q.wave.v, 4, H - 4)}"/>`;
        else {
          let rest = "", from = 0;
          for (const [a, b] of [...q.gaps, [W, W]]) { if (a > from) rest += `M${from} ${mid}H${a}`; from = Math.max(from, b, a + 1.5); }
          if (rest) out = `<path class="rest" d="${rest}"/>`;
        }
        if (q.bands.length) out += `<path class="band" d="${q.bands.map(([a, b]) => `M${a} ${mid}H${b}`).join("")}"/>`;
        for (let i = 0; i < q.marks.length; i += 2) m[q.marks[i + 1] || 0].push(q.marks[i] + 0.5);
        if (m[0].length + m[1].length) out += `<path class="m0" d="${bars([...m[0], ...m[1]], mid - 3.5, mid + 3.5)}"/>`;
        if (m[2].length) out += `<path class="m2" d="${bars(m[2], mid - 7.5, mid + 7.5)}"/>`;
        if (m[3].length) out += `<path class="m3" d="${bars(m[3], mid - 7.5, mid + 7.5)}"/>`;
      }
      return `<svg class="trace" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true" style="--c:var(${tone})">${out}</svg>`;
    };
    const kinds = ["light", "screen", "cover", "climate", "switch", "appliance", "robot", "lock", "eye", "air", "lux", "meter"], rooms = new Map(), main = life.pulse ? life.pulse.device : null;
    D.forEach((d, i) => { if (i !== main) rooms.set(d.area || "", [...(rooms.get(d.area || "") || []), i]); });
    const order = [...rooms].sort((a, b) => !a[0] - !b[0] || a[0].localeCompare(b[0])).flatMap(([area, v]) => v.sort((a, b) => kinds.indexOf(D[a].kind) - kinds.indexOf(D[b].kind) || D[a].short.localeCompare(D[b].short)).map((i, k) => [i, k ? "" : area || ui.elsewhere]));
    if (main !== null) order.unshift([main, ui.elsewhere]);
    for (const [i, area] of order) {
      const d = D[i], pulse = i === main, r = make("button", `row ${d.state}${area ? " head" : ""}${pulse ? " pulse" : ""}`), bad = d.state === "fault" || d.state === "warning";
      const by = pulse ? ui.pulse.replace("{value}", number(Math.max(...life.pulse.v))) : d.by.length ? d.by.slice(0, 2).join(", ") + (d.by.length > 2 ? ` +${d.by.length - 2}` : "") : ui.state[d.state];
      r.innerHTML = `<span class="where">${safe(area)}</span><span class="device" title="${safe(d.name)}">${bad ? '<i class="tick"></i>' : ""}<b>${safe(pulse ? d.name : d.short)}</b></span>${trace(d, pulse)}<span class="who"${pulse ? "" : ` title="${safe(d.by.join(", "))}"`}>${safe(by)}</span>`;
      r.setAttribute("aria-label", `${d.name}. ${ui.state[d.state]}. ${d.by.length ? `${ui.by} ${d.by.join(", ")}` : d.nobody || ""}`);
      r.setAttribute("aria-expanded", "false");
      let more = null;
      r.onclick = () => {
        if (more) more.hidden = !more.hidden;
        else r.after((more = detail(d)));
        r.setAttribute("aria-expanded", String(!more.hidden));
        relate(more.hidden ? null : i, true);
      };
      r.onfocus = () => { if (r.matches(":focus-visible")) relate(i); };
      rows[i] = { r, d, pulse };
      board.append(r);
    }
    board.append(tip);
    board.addEventListener("animationend", (e) => { if (e.animationName === "scan") board.classList.remove("new"); });

    /* Says who? The device, whoever confirms it, and a line between the two marks of the same moment. */
    let shown = null;
    function relate(i, again) {
      if (i === shown && !again) return;
      shown = i;
      const some = i !== null && Boolean(rows[i]), with_ = new Set(), box = board.getBoundingClientRect(), y = (k) => { const q = rows[k].r.querySelector("svg").getBoundingClientRect(); return q.top + (rows[k].pulse ? q.height - 4 : q.height / 2) - box.top; };
      let path = "", n = 0;
      if (some) {
        D[i].witnesses.forEach((w) => { if (w.id !== null && !w.shared) with_.add(w.id); });
        for (const [a, b, when, , mutual] of life.links) {
          if ((b !== i && (a !== i || !mutual)) || rows[a].r.hidden || rows[b].r.hidden) continue; // who sees the people says nothing about the lamp that they switch on
          with_.add(a === i ? b : a);
          path += when.map((s) => `M${s + 0.5} ${y(a).toFixed(1)}V${y(b).toFixed(1)}`).join("");
          n += when.length;
        }
      }
      board.classList.toggle("focus", some);
      rows.forEach((v, k) => { v.r.classList.toggle("on", some && k === i); v.r.classList.toggle("with", some && with_.has(k)); });
      bridge.setAttribute("viewBox", `0 0 ${life.slots} ${box.height}`);
      bridge.innerHTML = path ? `<path d="${path}" style="opacity:${n > 120 ? 0.3 : 0.55}"/>` : "";
    }

    function detail(d) {
      const e = make("div", "detail"), a = make("div", "", `<h4>${safe(d.by.length || !d.witnesses.some((w) => w.broken) ? ui.by : ui.was)}</h4>${d.witnesses.length ? `<ul>${d.witnesses.map((w) => `<li><b>${safe(w.name)}</b><br>${safe(w.say)}</li>`).join("")}</ul>` : ""}${d.nobody ? `<p>${safe(d.nobody)}</p>` : ""}`);
      const b = make("div", "", `<h4>${safe(d.name)}</h4><p>${safe(ui.state[d.state])}</p>${d.when ? `<p>${safe(d.when)}</p>` : ""}`), acts = make("div", "acts");
      if (d.issue !== null) acts.append(pill(ui.see, () => { entries[d.issue].open(true); entries[d.issue].e.scrollIntoView({ block: "center", behavior: calm() ? "auto" : "smooth" }); }));
      if (live) acts.append(pill(ui.open, () => live.open(d.id)));
      if (acts.children.length) b.append(acts);
      e.append(a, b);
      return e;
    }

    // under the pointer: the time, what happened then, and who noticed
    board.onpointerdown = board.onpointermove = (e) => {
      const box = over.getBoundingClientRect(), f = (e.clientX - box.left) / box.width, i = rows.findIndex((v) => v && v.r.contains(e.target)), hit = rows[i];
      if (hit) relate(i);
      const show = Boolean(hit) && f >= 0 && f <= 1;
      cursor.hidden = !show;
      tip.style.opacity = show ? 1 : 0;
      if (!show) return;
      const { d, pulse } = hit, m = d.life.marks, near = (9 / box.width) * life.slots, wave = pulse ? { v: life.pulse.v, unit: "W" } : d.life.wave, say = [];
      let s = f * life.slots, best = null;
      const close = (k) => { if (Math.abs(k + 0.5 - s) <= near && (best === null || Math.abs(k + 0.5 - s) < Math.abs(best + 0.5 - s))) best = k; };
      if (wave) {
        const v = wave.v[Math.min(wave.v.length - 1, Math.floor(f * wave.v.length))];
        say.push(v === null || v === undefined ? ui.legend.gap : `${number(v)} ${wave.unit}`);
        life.links.forEach(([a, b, when, , mutual]) => { if (b === i || (a === i && mutual)) when.forEach(close); });
      } else {
        for (let k = 0; k < m.length; k += 2) close(m[k]);
        if (best === null && d.life.gaps.some(([a, b]) => s >= a && s <= b)) say.push(ui.legend.gap);
      }
      if (best !== null) {
        s = best + 0.5;
        const k = m.findIndex((v, j) => j % 2 === 0 && v === best), known = say.length;
        for (const mine of [0, 1]) {
          for (const [how, words] of Object.entries(ui.lines)) {
            const names = [...new Set(life.links.filter((v) => v[mine] === i && v[3] === how && (mine || v[4]) && v[2].includes(best)).map((v) => D[v[1 - mine]].name))], text = words[mine].replace("{names}", names.slice(0, 4).join(", "));
            if (names.length && !say.includes(text)) say.push(text);
          }
        }
        if (say.length === known && k >= 0) say.push([ui.legend.unknown, ui.legend.missed, ui.legend.noticed, ui.legend.lost][m[k + 1]]);
      }
      const q = at(life.since + s * life.slot), all = board.getBoundingClientRect(), row = hit.r.querySelector("svg").getBoundingClientRect(), x = box.left - all.left + (s / life.slots) * box.width;
      cursor.style.left = (100 * s) / life.slots + "%";
      tip.innerHTML = `${safe(q.week)} ${q.day} ${safe(q.month)}, ${q.time}${say.map((v) => `<b>${safe(v)}</b>`).join("")}`;
      const w = tip.offsetWidth;
      tip.style.left = Math.max(0, Math.min(all.width - w, x + 14 + w > all.width ? x - w - 14 : x + 14)) + "px";
      tip.style.top = row.top - all.top - tip.offsetHeight - 4 + "px";
    };
    const leave = () => { cursor.hidden = true; tip.style.opacity = 0; relate(null); };
    board.onpointerleave = (e) => { if (e.pointerType !== "touch") leave(); }; // a finger goes away at once: what it touched stays, until it touches something else
    page.onpointerdown = (e) => { if (!board.contains(e.target)) leave(); };
    week.append(title, board);
    if (D.length > 45) {
      const tools = make("div", "tools"), search = Object.assign(make("input"), { type: "search", placeholder: ui.search });
      search.setAttribute("aria-label", ui.search);
      search.oninput = () => { const q = search.value.trim().toLowerCase(); rows.forEach((v) => { v.r.hidden = !`${v.d.name} ${v.d.area || ""} ${ui.state[v.d.state]} ${v.d.by.join(" ")}`.toLowerCase().includes(q); }); };
      tools.append(search);
      board.before(tools);
    }

    // --- the rest: how it knows, what would help, what else was checked
    const below = make("div", "below"), column = (name, ...parts) => { const e = make("section", "", `<h2>${safe(name)}</h2>`); e.append(...parts); below.append(e); }, folds = make("div");
    const fold = (name, inside) => folds.append(make("details", "fold", `<summary>${safe(name)}</summary><div>${inside}</div>`));
    column(ui.how, make("ol", "steps", ui.how_steps.map((s, i) => `<li><span class="number">${i + 1}</span><span>${safe(s)}</span></li>`).join("")), make("p", "", `<a href="${PROJECT}#readme" target="_blank" rel="noopener">${safe(ui.more)}</a>`));
    if (data.advice.length) column(ui.advice, make("ul", "", data.advice.slice(0, 3).map((q) => `<li><h3>${safe(q.title)}</h3><p>${safe(q.text)}</p></li>`).join("")));
    if (data.notes.length) fold(`${ui.notes} (${data.notes.length})`, `<ul>${data.notes.map((q) => `<li><h3>${safe(q.title)}</h3><p>${safe(q.text)} ${safe(q.do)}</p></li>`).join("")}</ul>`);
    if (data.fine.length) fold(ui.checked, `<ul>${data.fine.map((s) => `<li>${safe(s)}</li>`).join("")}</ul>`);
    if (folds.children.length) column(ui.rest, folds);

    const foot = make("footer");
    foot.append(pill(ui.share, () => picture().toBlob((b) => {
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(b), download: "says-who.png" });
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    })), make("span", "", safe(ui.foot)), make("a", "", `Says Who ${safe(data.version)}`));
    Object.assign(foot.lastChild, { href: PROJECT, target: "_blank", rel: "noopener" });

    /* For a post: the week of the home, without names, rooms or dates. */
    function picture() {
      const c = Object.assign(document.createElement("canvas"), { width: 1200, height: 630 }), g = c.getContext("2d"), tones = ["#6b7572", "#6b7572", "#4fd6a8", "#ff6d5f"], X = 60, W = 1080;
      g.fillStyle = "#121516";
      g.fillRect(0, 0, 1200, 630);
      const show = order.map(([i]) => i).filter((i) => i !== main).slice(0, 48), top = main === null ? 52 : 168, step = Math.min(22, (520 - top) / Math.max(show.length, 1));
      const wave = (v, y0, y1, colour, width) => {
        const path = new Path2D(curve(v, y0, y1)), scaled = new Path2D();
        scaled.addPath(path, new DOMMatrix([W / life.slots, 0, 0, 1, X, 0]));
        Object.assign(g, { strokeStyle: colour, lineWidth: width, lineJoin: "round" }).stroke(scaled);
      };
      if (main !== null) wave(life.pulse.v, 48, 146, tones[2], 2);
      show.forEach((i, k) => {
        const d = D[i], y = top + (k + 0.5) * step, h = step * 0.36, m = d.life.marks;
        if (d.life.wave) return wave(d.life.wave.v, y - h, y + h, d.state === "fault" ? tones[3] : d.by.length ? tones[2] : tones[0], 1.4);
        g.fillStyle = "#2b3132";
        g.fillRect(X, y, W, 1);
        for (let j = 0; j < m.length; j += 2) {
          const tall = m[j + 1] >= 2 ? h : h * 0.5;
          g.fillStyle = tones[m[j + 1]];
          g.fillRect(X + ((m[j] + 0.5) / life.slots) * W - 1, y - tall, 2, 2 * tall);
        }
      });
      g.fillStyle = "#e8ecea";
      g.font = '30px "Minimalistikz Light","Segoe UI Light",sans-serif';
      g.fillText(ui.share_text, X, 586);
      g.textAlign = "right";
      g.fillText("Says Who", X + W, 586);
      g.font = '15px "Segoe UI",Roboto,Arial,sans-serif';
      g.fillStyle = "#98a39f";
      g.fillText(PROJECT.replace("https://", ""), X + W, 610);
      return c;
    }

    const made = at(data.made), ago = Math.floor((Date.now() / 1000 + data.shift) / DAY) - Math.floor((data.made + data.shift) / DAY), when = live && ago === 0 ? ui.today : live && ago === 1 ? ui.yesterday : `${made.day} ${made.month}, {time}`;
    const bar = live ? live.bar : make("div", "top", '<span class="brand">Says Who</span><span class="made"></span>');
    bar.querySelector(".made").textContent = ui.made.replace("{date}", when.replace("{time}", made.time));
    const split = make("div", "split");
    split.append(answer, week);
    page.append(bar, split, below, foot);
    root.append(page);
    return { picture };

    // --- the evidence of one finding: the ink of the text for what is usual, red for what is wrong
    function chart(f) {
      const c = f.chart, W = 376, H = 210, L = 40, R = 14, T = { points: 30, hits: 28 }[c.type] || 16, B = 34, box = make("div", "chart"), hint = make("div", "tip"), marks = [], INK = "var(--ink)", BAD = "var(--bad)", HAIR = "var(--hair)";
      const text = (x, y, s, more = "") => `<text x="${x}" y="${y}" ${more}>${safe(s)}</text>`;
      const scale = (a, b, p, q) => (v) => p + ((v - a) / (b - a || 1)) * (q - p);
      const ticks = (a, b, n) => {
        const raw = (b - a) / n, m = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 5, 10].map((k) => k * m).find((k) => k >= raw), out = [];
        for (let v = Math.ceil(a / s) * s; v <= b + 1e-9; v += s) out.push(Math.abs(v) < 1e-9 ? 0 : v);
        return out;
      };
      let g = "";
      if (c.type === "hits") {
        const x = scale(c.t[0], c.t[c.t.length - 1], L, W - R), y = scale(0, 100, H - B - 18, T), rate = c.h.map((_, i) => {
          const s = c.h.slice(Math.max(0, i - 7), i + 1);
          return 100 * s.reduce((a, b) => a + b, 0) / s.length;
        });
        g += [0, 50, 100].map((v) => `<path d="M${L} ${y(v)}H${W - R}" stroke="${HAIR}"/>` + text(L - 7, y(v) + 4, v + "%", 'text-anchor="end"')).join("");
        g += `<path d="M${L} ${y(100 * c.chance)}H${W - R}" stroke="${INK}" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(L + 4, y(100 * c.chance) - 5, ui.chart.chance);
        g += `<path d="M${x(c.when)} ${T - 6}V${H - B}" stroke="${BAD}" stroke-width="1.5"/>` + text(Math.min(W - 24, Math.max(24, x(c.when))), T - 11, date(c.when), 'class="strong" text-anchor="middle"');
        g += `<path d="${rate.map((v, i) => (i ? "L" : "M") + x(c.t[i]).toFixed(1) + " " + y(v).toFixed(1)).join("")}" fill="none" stroke="${INK}" stroke-width="1.5" stroke-linejoin="round"/>`;
        c.t.forEach((t, i) => { g += `<path d="M${x(t).toFixed(1)} ${H - B - 9}v${c.h[i] ? -8 : 8}" stroke="${c.h[i] ? "var(--yes)" : BAD}" stroke-width="2"/>`; marks.push([x(t), H - B - 9, `${date(t)}: ${c.h[i] ? ui.chart.hits : ui.chart.misses}`]); });
        g += text(L, H - 12, date(c.t[0])) + text(W - R, H - 12, date(c.t[c.t.length - 1]), 'text-anchor="end"');
      } else if (c.type === "points") {
        const far = (v, q) => { const s = v.map(Math.abs).sort((a, b) => a - b); return s[Math.floor(q * (s.length - 1))] * 1.12; }, mx = far(c.x, 0.97), my = 1.5 * mx * Math.max(Math.abs(c.line), Math.abs(c.ideal));
        const x = scale(-mx, mx, L, W - R), y = scale(-my, my, H - B, T), line = (k, look) => { const e = Math.min(mx, my / Math.abs(k || 1e-9)); return `<path d="M${x(-e)} ${y(-e * k)}L${x(e)} ${y(e * k)}" ${look}/>`; };
        g += `<path d="M${L} ${y(0)}H${W - R}M${x(0)} ${T}V${H - B}" stroke="${HAIR}"/>` + ticks(-my, my, 5).map((v) => text(L - 7, y(v) + 4, number(v), 'text-anchor="end"')).join("");
        g += `<path d="M${L} ${H - B}H${W - R}" stroke="${INK}"/>` + ticks(-mx, mx, 5).map((v) => text(x(v), H - B + 15, number(v), 'text-anchor="middle"')).join("") + text((L + W - R) / 2, H - 3, ui.chart[c.xlabel], 'text-anchor="middle"');
        c.x.forEach((v, i) => { // a point beyond the edge stays on the edge, hollow
          const px = x(Math.max(-mx, Math.min(mx, v))), py = y(Math.max(-my, Math.min(my, c.y[i]))), out = Math.abs(v) > mx || Math.abs(c.y[i]) > my;
          g += `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="2.6" ${out ? `fill="none" stroke="${INK}" stroke-opacity=".35"` : `fill="${INK}" fill-opacity=".32"`}/>`;
          marks.push([px, py, `${number(v)}: ${number(c.y[i])}`]);
        });
        g += line(c.ideal, `stroke="${INK}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"`) + line(c.line, `stroke="${BAD}" stroke-width="2" stroke-linecap="round"`);
        g += text(0, 9, ui.chart[c.ylabel]) + `<path d="M${W - 176} 5h16" stroke="${BAD}" stroke-width="2"/>` + text(W - 155, 9, ui.chart.found, 'class="strong"') + `<path d="M${W - 106} 5h16" stroke="${INK}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(W, 9, ui.chart.ideal, 'text-anchor="end"');
      } else if (c.type === "before") {
        const all = [...c.then, ...c.usually].sort((a, b) => a - b), a = all[Math.floor(all.length * 0.005)], b = all[Math.ceil((all.length - 1) * 0.995)], pad = (b - a) * 0.06 || 1, x = scale(a - pad, b + pad, 14, W - R);
        [[c.then, 58, BAD, ui.chart.then, 4, 0.85], [c.usually, 134, INK, ui.chart.usually, 2.5, 0.3]].forEach(([v, y, colour, label, size, solid], k) => {
          g += text(14, y - 26, label, 'class="strong"');
          v.forEach((q, i) => { if (q >= a - pad && q <= b + pad) { const up = y + ((i * 7) % 11) * 1.7 - 8; g += `<circle cx="${x(q).toFixed(1)}" cy="${up.toFixed(1)}" r="${size}" fill="${colour}" fill-opacity="${solid}"/>`; marks.push([x(q), up, number(q)]); } });
          const m = c.middle[k];
          g += `<path d="M${x(m)} ${y - 15}V${y + 17}" stroke="${colour}" stroke-width="2.5" stroke-linecap="round"/>` + text(x(m), y + 31, number(m), 'class="strong" text-anchor="middle"');
        });
        g += `<path d="M14 ${H - B + 4}H${W - R}" stroke="${INK}"/>` + ticks(a - pad, b + pad, 5).map((v) => text(x(v), H - B + 18, number(v), 'text-anchor="middle"')).join("") + text((14 + W - R) / 2, H - 1, c.label, 'text-anchor="middle"');
      } else if (c.type === "days") { // one row for each day: solid while it works, red from when it is wrong, a dashed box while it is silent
        const home = (t) => t + data.shift, start = Math.floor(home(c.since) / DAY) + 1, n = Math.floor(home(c.until) / DAY) - start + 1, x = scale(0, 24, L + 10, W - R), high = (H - B - T) / n, thick = Math.min(high - 6, 13);
        const name = (d) => date(d * DAY - data.shift), clock = (s) => `${Math.floor(s / 3600)}:${two(Math.floor((s % 3600) / 60))}`;
        const pieces = (a, b, paint) => { for (a = home(a), b = home(b); a < b;) { const d = Math.floor(a / DAY), e = Math.min(b, (d + 1) * DAY); if (d >= start) paint(x((a - d * DAY) / 3600), x((e - d * DAY) / 3600), T + (d - start + 0.5) * high, d, a - d * DAY); a = e; } };
        for (let d = 0; d < n; d++) g += text(L + 2, T + (d + 0.5) * high + 4, name(start + d), 'text-anchor="end"') + `<path d="M${x(0)} ${T + (d + 0.5) * high}H${W - R}" stroke="${HAIR}"/>`;
        c.runs.forEach(([a, b]) => pieces(a, b, (p, q, y, d, s) => { g += `<rect x="${p.toFixed(1)}" y="${(y - thick / 2).toFixed(1)}" width="${Math.max(1.2, q - p).toFixed(1)}" height="${thick.toFixed(1)}" fill="${c.red !== null && a >= c.red ? BAD : INK}"/>`; marks.push([(p + q) / 2, y, `${name(d)}, ${clock(s)}`]); }));
        if (c.silence !== null) pieces(c.silence, c.until, (p, q, y) => { g += `<rect x="${p.toFixed(1)}" y="${(y - thick / 2).toFixed(1)}" width="${(q - p).toFixed(1)}" height="${thick.toFixed(1)}" rx="3" fill="${BAD}" fill-opacity=".12" stroke="${BAD}" stroke-width="1.2" stroke-dasharray="3 4"/>`; });
        g += [0, 6, 12, 18, 24].map((v) => text(x(v), H - B + 15, v, 'text-anchor="middle"')).join("") + text((x(0) + W - R) / 2, H - 3, ui.chart.hour, 'text-anchor="middle"');
      } else if (c.type === "bars") {
        const lo = Math.min(...c.v, c.limits[0]) - 2, hi = Math.max(...c.v, c.limits[1]) + 2, n = 34, w = (hi - lo) / n, k = Array(n).fill(0);
        c.v.forEach((v) => k[Math.min(n - 1, Math.floor((v - lo) / w))]++);
        const x = scale(lo, hi, L - 24, W - R), y = scale(0, Math.max(...k), H - B, T + 14);
        k.forEach((q, i) => { if (q) { const a = lo + i * w, out = a + w / 2 < c.limits[0] || a + w / 2 > c.limits[1]; g += `<rect x="${(x(a) + 1).toFixed(1)}" y="${y(q).toFixed(1)}" width="${(x(a + w) - x(a) - 2).toFixed(1)}" height="${(H - B - y(q)).toFixed(1)}" rx="1.5" fill="${out ? BAD : INK}"/>`; marks.push([x(a + w / 2), y(q), `${number(a)}–${number(a + w)}: ${Math.round(100 * q / c.v.length)}%`]); } });
        c.limits.forEach((v, i) => { g += `<path d="M${x(v)} ${T}V${H - B}" stroke="${BAD}" stroke-width="1.2" stroke-dasharray="2 5" stroke-linecap="round"/>` + text(x(v) + (i ? -5 : 5), T + 6, `${ui.chart.limit} ${number(v)}`, `text-anchor="${i ? "end" : "start"}"`); });
        g += `<path d="M${L - 24} ${H - B}H${W - R}" stroke="${INK}"/>` + ticks(lo, hi, 5).map((v) => text(x(v), H - B + 15, number(v), 'text-anchor="middle"')).join("") + text((L + W - R) / 2 - 12, H - 3, ui.chart[c.xlabel], 'text-anchor="middle"');
      }
      box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${safe(f.text)}">${g}<circle r="6" fill="none" stroke="${INK}" stroke-width="1.5" opacity="0"/></svg>`;
      box.append(hint);
      const svg = box.firstChild, ring = svg.lastChild;
      svg.onpointermove = (e) => {
        const r = svg.getBoundingClientRect(), k = W / r.width, px = (e.clientX - r.left) * k, py = (e.clientY - r.top) * k;
        let best = null, near = 900;
        for (const m of marks) { const d = (m[0] - px) ** 2 + ((m[1] - py) * 0.6) ** 2; if (d < near) { near = d; best = m; } }
        hint.style.opacity = ring.style.opacity = best ? 1 : 0;
        if (best) {
          ring.setAttribute("cx", best[0]);
          ring.setAttribute("cy", best[1]);
          hint.textContent = best[2];
          const w = hint.offsetWidth, h = hint.offsetHeight + 12, y = best[1] / k;
          hint.style.left = Math.max(0, Math.min(best[0] / k - w / 2, r.width - w)) + "px";
          hint.style.top = (y < h ? y + 14 : y - h) + "px"; // above, where neither the pointer nor a finger covers it
        }
      };
      svg.onpointerleave = () => { hint.style.opacity = ring.style.opacity = 0; };
      return box;
    }
  }

  function style(root) {
    root.append(Object.assign(document.createElement("style"), { textContent: CSS }));
  }

  // The panel in Home Assistant: the same page, that can also check again, ignore a finding and open a device.
  class Panel extends HTMLElement {
    set hass(h) {
      this.home = h;
      this.toggleAttribute("dark", Boolean(h.themes && h.themes.darkMode));
      this.start();
    }

    set narrow(yes) {
      this.toggleAttribute("narrow", Boolean(yes));
    }

    connectedCallback() {
      this.start();
    }

    async start() {
      if (this.on || !this.home || !this.isConnected) return;
      this.on = true;
      if (!this.shadowRoot) style(this.attachShadow({ mode: "open" }));
      await font(`${this.panel.config.files}/letters.woff?v=${this.panel.config.version}`);
      const unsubscribe = await this.home.connection.subscribeEvents(() => this.load(), "says_who_updated");
      if (!this.on) return unsubscribe();
      this.unsubscribe = unsubscribe;
      return this.load();
    }

    async load() {
      const answer = await this.home.callWS({ type: "says_who/page" }), ui = answer.ui, old = this.shadowRoot.querySelectorAll(".page"), bar = make("div", "top", '<button class="menu" aria-label="Menu">&#9776;</button><span class="brand">Says Who</span><span class="made"></span>');
      const run = pill(answer.running ? ui.running : ui.run, () => this.home.callService("says_who", "run"));
      run.disabled = answer.running;
      bar.append(run);
      bar.querySelector(".menu").onclick = () => this.tell("hass-toggle-menu");
      if (answer.page) {
        const fresh = this.made !== answer.page.made;
        this.made = answer.page.made;
        render(this.shadowRoot, answer.page, { bar, fresh, running: answer.running, ignore: (keys, yes) => this.ignore(ui, keys, yes), open: (id) => this.open(id) });
        if (answer.error) bar.querySelector(".made").textContent = `${ui.failed}: ${answer.error}`;
      } else {
        const page = make("div", "page"), [title, text] = answer.error ? [ui.failed, answer.error] : answer.running ? [ui.running, ui.running_text] : [ui.first, ui.first_text];
        page.append(bar, make("div", "empty", `<h1>${safe(title)}</h1><p>${safe(text)}</p><p>${safe(ui.what)}</p>`));
        this.shadowRoot.append(page);
      }
      old.forEach((e) => e.remove());
    }

    tell(event, detail = {}) {
      this.dispatchEvent(new CustomEvent(event, { detail, bubbles: true, composed: true }));
    }

    async ignore(ui, keys, yes) {
      await this.home.callWS({ type: "says_who/ignore", keys, ignore: yes }); // the page draws itself again when Home Assistant says that something changed
      if (yes) this.tell("hass-notification", { message: ui.ignored, duration: 8000, action: { text: ui.undo, action: () => this.ignore(ui, keys, false) } });
    }

    open(id) {
      if (id.includes(".")) return this.tell("hass-more-info", { entityId: id });
      history.pushState(null, "", `/config/devices/device/${id}`);
      return window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    }

    disconnectedCallback() {
      this.on = false;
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
