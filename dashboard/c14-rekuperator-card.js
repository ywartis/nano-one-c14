/* C14 Rekuperator Card - karta Lovelace dla add-onu c14_mqtt */
const DEFAULTS = {
  title: "AERO 4",
  subtitle: "COMPIT · REKUPERACJA",
  entities: {
    czerpnia: "sensor.rekuperator_temperatura_czerpni",
    wywiew: "sensor.rekuperator_temperatura_wywiewu", // T4 wywiew (potwierdzone: f[17]-40)
    wyrzut: "sensor.rekuperator_temperatura_wyrzutu",
    nawiew: "sensor.rekuperator_temperatura_nawiewu",
    bieg: "sensor.rekuperator_bieg",
    nawiew_pct: "sensor.rekuperator_nawiew",
    wyciag_pct: "sensor.rekuperator_wyciag",
    zadana: "sensor.rekuperator_temperatura_zadana",
  },
  controls: {
    mode: "select.rekuperator_sterowanie_trybem_wentylacji",
    result: "sensor.rekuperator_wynik_ostatniego_sterowania_trybem",
    zones: [
      { name: "Komfort", entity: "select.rekuperator_wydajnosc_strefy_komfort" },
      { name: "Eko", entity: "select.rekuperator_wydajnosc_strefy_eko" },
      { name: "Poza domem / urlop", entity: "select.rekuperator_wydajnosc_strefy_poza_domem_urlop" },
    ],
  },
  tiles: [ // {name, entity, unit?, map?}  - dowolna lista, 3 kolumny
    { name: "Tryb wentylacji", entity: "sensor.rekuperator_tryb_wentylacji" },
    { name: "Bypass", entity: "binary_sensor.rekuperator_bypass", map: { on: "Otwarty", off: "Zamknięty" } },
    { name: "Sprawność odzysku", entity: "sensor.rekuperator_sprawnosc_odzysku_ciepla", unit: "%" },
    { name: "Stan pracy", entity: "sensor.rekuperator_stan_pracy" },
    { name: "Urlop", entity: "binary_sensor.rekuperator_urlop", map: { on: "Włączony", off: "Wyłączony" } },
    { name: "Temp. zadana", entity: "zadana", unit: "°C" },
    { name: "Temp. pomieszczenia", entity: "sensor.rekuperator_temperatura_pomieszczenia", unit: "°C" },
  ],
};
const BIEG = { 0: "STOP", 1: "B1", 2: "B2", 3: "B3" };
const GEARS = [["STOP", "Stop"], ["B1", "Bieg 1"], ["B2", "Bieg 2"], ["B3", "Bieg 3"]];
const MODES = ["Harmonogram", "Ręcznie", "Święto", "Poza domem"];
const ZONE_OPTS = ["STOP", "Bieg 1", "Bieg 2", "Bieg 3"];

class C14RekuperatorCard extends HTMLElement {
  setConfig(config) {
    this._cfg = { ...DEFAULTS, ...config, entities: { ...DEFAULTS.entities, ...(config.entities || {}) } };
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._render();
  }
  getCardSize() { return 8; }
  set hass(hass) { this._hass = hass; this._update(); }

  _st(key) {
    const id = this._cfg.entities[key] || key;
    const s = this._hass && this._hass.states[id];
    return s && !["unknown", "unavailable"].includes(s.state) ? s.state : null;
  }
  _num(key, d = 1) { const v = parseFloat(this._st(key)); return isNaN(v) ? "—" : v.toFixed(d).replace(".", ","); }

  _render() {
    this.shadowRoot.innerHTML = `
<style>
:host{display:block}
ha-card{background:var(--ha-card-background,#1c1c1c);border-radius:28px;overflow:hidden;color:var(--primary-text-color,#eee)}
.head{display:flex;justify-content:space-between;align-items:center;padding:22px 26px}
.sub{font-size:.7rem;letter-spacing:.2em;opacity:.7}.title{font-size:1.8rem;font-weight:700;margin-top:6px}
.badge{display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:20px;background:rgba(80,200,160,.12);color:#5ad1a8;font-size:.85rem}
.badge.off{background:rgba(255,100,100,.12);color:#ff7a7a}.dot{width:8px;height:8px;border-radius:50%;background:currentColor}
.hero{position:relative;background:radial-gradient(circle at 50% 50%,#164a73,#0c2a46);padding:78px 0}
.hero svg{display:block;width:100%;height:auto}
.t{position:absolute;font-weight:700}.t small{display:block;font-size:.7rem;letter-spacing:.1em;opacity:.8;margin-bottom:2px}
.t b{font-size:1.9rem}.tl{left:5%}.tr{right:5%;text-align:right}.tt{top:14px}.tb{bottom:14px}
.fans{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:20px 22px}
.fan{display:flex;align-items:center;gap:16px;border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:16px}
.fan small{opacity:.7;font-size:.75rem;letter-spacing:.05em}.fan b{display:block;font-size:1.7rem;margin-top:4px}
.fan svg{width:44px;height:44px}.spin{animation:spin var(--d,0s) linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid rgba(255,255,255,.1)}
.tile{padding:16px;border-right:1px solid rgba(255,255,255,.1);border-bottom:1px solid rgba(255,255,255,.1)}
.tile:nth-child(3n){border-right:0}.tile small{opacity:.7;font-size:.75rem}.tile b{display:block;font-size:1.05rem;margin-top:6px}
.ctl{padding:18px 22px;border-top:1px solid rgba(255,255,255,.1);display:grid;gap:14px}
.ctl .row{display:flex;justify-content:space-between;align-items:center;gap:12px}
.ctl label,.ctl .lbl{font-size:.8rem;opacity:.75;letter-spacing:.04em}
.ctl select{background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:8px 10px;font:inherit}
.seg{display:flex;gap:6px}.seg button{background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:8px 14px;font:inherit;cursor:pointer}
.seg button.on{background:#2a7fc0;border-color:#4aa3e8;color:#fff}.seg button:disabled{opacity:.4;cursor:default}
.zones{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.zones div{display:grid;gap:4px}
.res{font-size:.72rem;opacity:.55}.ctl h4{margin:0;font-size:.7rem;letter-spacing:.2em;opacity:.6;font-weight:600}
.foot{display:flex;justify-content:space-between;padding:14px 22px;font-size:.75rem;opacity:.6}
.flow{stroke-dasharray:3 9;animation:dash 1.2s linear infinite}.flow.r{animation-direction:reverse}
@keyframes dash{to{stroke-dashoffset:-24}}
</style>
<ha-card>
 <div class="head"><div><div class="sub">${this._cfg.subtitle}</div><div class="title">${this._cfg.title}</div></div>
  <div class="badge" id="badge"><span class="dot"></span><span id="conn">Połączono</span></div></div>
 <div class="hero">
  <svg viewBox="0 0 800 300" aria-hidden="true">
   <defs>
    <linearGradient id="gc" x1="0" x2="1"><stop offset="0" stop-color="#2ad4d8"/><stop offset="1" stop-color="#9fd3f0"/></linearGradient>
    <linearGradient id="gw" x1="0" x2="1"><stop offset="0" stop-color="#f0c040"/><stop offset="1" stop-color="#e8a03c"/></linearGradient>
    <linearGradient id="gn" x1="0" x2="1"><stop offset="0" stop-color="#c0a0e8"/><stop offset="1" stop-color="#f0507a"/></linearGradient>
    <linearGradient id="gx" x1="0" x2="1"><stop offset="0" stop-color="#4bd0f0"/><stop offset="1" stop-color="#a8b8f0"/></linearGradient>
   </defs>
   <path d="M60 110 H300 L400 150 M400 150 L500 110 H740" fill="none" stroke="url(#gc)" stroke-width="22" stroke-linecap="round" opacity=".9"/>
   <path d="M740 110 H500 L400 150" fill="none" stroke="url(#gw)" stroke-width="22" stroke-linecap="round" opacity=".9"/>
   <path d="M60 230 H300 L400 150 L500 230 H740" fill="none" stroke="url(#gn)" stroke-width="22" stroke-linecap="round" opacity=".9"/>
   <path d="M60 230 H300 L400 150" fill="none" stroke="url(#gx)" stroke-width="22" stroke-linecap="round" opacity=".9"/>
   <path class="flow" d="M70 110 H300 L400 150" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>
   <path class="flow" d="M730 110 H500 L400 150" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>
   <path class="flow r" d="M70 230 H300 L400 150" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>
   <path class="flow" d="M400 150 L500 230 H730" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>
   <rect x="345" y="105" width="110" height="90" rx="18" fill="#0d2740" stroke="#2d5a82"/>
   <text x="400" y="138" fill="#9ab" font-size="11" text-anchor="middle" letter-spacing="2">ŻĄDANY BIEG</text>
   <text id="bieg" x="400" y="172" fill="#fff" font-size="30" font-weight="700" text-anchor="middle">—</text>
  </svg>
  <div class="t tl tt"><small>CZERPNIA</small><b id="czerpnia">—</b></div>
  <div class="t tr tt"><small>WYWIEW</small><b id="wywiew">—</b></div>
  <div class="t tl tb"><small>WYRZUTNIA</small><b id="wyrzut">—</b></div>
  <div class="t tr tb"><small>NAWIEW</small><b id="nawiew">—</b></div>
 </div>
 <div class="fans">
  <div class="fan">${this._fanSvg("#35c8d8", "f1")}<div><small>NAWIEW</small><b id="np">—</b></div></div>
  <div class="fan">${this._fanSvg("#ff6a8e", "f2")}<div><small>WYWIEW</small><b id="wp">—</b></div></div>
 </div>
 <div class="tiles" id="tiles"></div>
 <div class="ctl">
  <div class="row"><label>Tryb pracy</label><select id="mode">${MODES.map(m => `<option>${m}</option>`).join("")}</select></div>
  <div class="row"><label>Bieg</label><div class="seg" id="gear">${GEARS.map(g => `<button data-opt="${g[1]}">${g[0]}</button>`).join("")}</div></div>
  <h4>WYDAJNOŚĆ STREF</h4>
  <div class="zones" id="zones">${(this._cfg.controls.zones || []).map((z, i) => `<div><label>${z.name}</label><select data-i="${i}">${ZONE_OPTS.map(o => `<option>${o}</option>`).join("")}</select></div>`).join("")}</div>
  <div class="res" id="res"></div>
 </div>
 <div class="foot"><span>Dane ${this._cfg.title} · add-on C14</span><span>ODCZYT LOKALNY</span></div>
</ha-card>`;
    this._bind();
    this._update();
  }
  _call(entity, option) {
    if (this._hass && entity) this._hass.callService("select", "select_option", { entity_id: entity, option });
  }
  _bind() {
    const $ = id => this.shadowRoot.getElementById(id);
    const c = this._cfg.controls;
    $("mode").addEventListener("change", e => {
      const v = e.target.value, cur = this._st(c.mode);
      if (v === "Ręcznie") { if (!GEARS.some(g => g[1] === cur)) this._call(c.mode, "Bieg 1"); }
      else this._call(c.mode, v);
    });
    $("gear").querySelectorAll("button").forEach(b => b.addEventListener("click", () => this._call(c.mode, b.dataset.opt)));
    $("zones").querySelectorAll("select").forEach(sel => sel.addEventListener("change", e =>
      this._call((c.zones[+sel.dataset.i] || {}).entity, e.target.value)));
  }
  _updateControls() {
    const $ = id => this.shadowRoot.getElementById(id);
    const c = this._cfg.controls, cur = this._st(c.mode), manual = GEARS.some(g => g[1] === cur);
    const mode = $("mode");
    if (this.shadowRoot.activeElement !== mode && cur) mode.value = manual ? "Ręcznie" : (MODES.includes(cur) ? cur : mode.value);
    $("gear").querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.opt === cur));
    $("zones").querySelectorAll("select").forEach(sel => {
      const v = this._st((c.zones[+sel.dataset.i] || {}).entity);
      if (this.shadowRoot.activeElement !== sel && v) sel.value = v;
    });
    const r = this._st(c.result);
    $("res").textContent = r ? "Ostatnie sterowanie: " + r : "";
  }
  _fanSvg(c, id) {
    return `<svg viewBox="0 0 40 40" id="${id}"><g fill="${c}" transform-origin="20 20">${[0, 120, 240].map(a =>
      `<ellipse cx="20" cy="9" rx="5.5" ry="9" transform="rotate(${a} 20 20)"/>`).join("")}<circle cx="20" cy="20" r="3" fill="#111"/></g></svg>`;
  }
  _update() {
    if (!this._hass || !this.shadowRoot || !this.shadowRoot.getElementById("bieg")) return;
    const $ = id => this.shadowRoot.getElementById(id);
    for (const k of ["czerpnia", "wywiew", "wyrzut", "nawiew"]) $(k).textContent = this._num(k) + "°C";
    // wyrzut i wywiew są całkowite (°C) - bez miejsc po przecinku
    $("wyrzut").textContent = this._num("wyrzut", 0) + "°C";
    $("wywiew").textContent = this._num("wywiew", 0) + "°C";
    const b = parseInt(this._st("bieg"));
    $("bieg").textContent = isNaN(b) ? "—" : (BIEG[b] ?? b);
    const np = parseFloat(this._st("nawiew_pct")), wp = parseFloat(this._st("wyciag_pct"));
    $("np").textContent = isNaN(np) ? "— %" : np + " %";
    $("wp").textContent = isNaN(wp) ? "— %" : wp + " %";
    for (const [id, p] of [["f1", np], ["f2", wp]]) {
      const g = $(id).querySelector("g");
      g.classList.toggle("spin", p > 0);
      g.style.setProperty("--d", p > 0 ? `${(2.2 - p / 60).toFixed(2)}s` : "0s");
    }
    this._updateControls();
    const ok = this._st("bieg") !== null;
    $("badge").classList.toggle("off", !ok);
    $("conn").textContent = ok ? "Połączono" : "Brak danych";
    $("tiles").innerHTML = (this._cfg.tiles || []).map(t => {
      let v = this._st(t.entity);
      if (v !== null && t.map && t.map[v] !== undefined) v = t.map[v];
      else if (v !== null && t.unit) v = parseFloat(v).toFixed(1).replace(".", ",") + " " + t.unit;
      return `<div class="tile"><small>${t.name}</small><b>${v ?? "—"}</b></div>`;
    }).join("");
  }
}
customElements.define("c14-rekuperator-card", C14RekuperatorCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "c14-rekuperator-card", name: "C14 Rekuperator", description: "Widok AERO 4 (Compit C14)" });
