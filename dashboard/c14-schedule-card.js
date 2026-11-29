/* C14 Harmonogram Nano - karta Lovelace dla add-onu c14_mqtt (osiem dni: pon..niedz + święto, 3 przedziały na dzień) */
const SCH = {
  title: "Harmonogram Nano",
  entity: "sensor.rekuperator_harmonogram_nano",
  topic: "c14/rekuperator/harmonogram/set",
};
const DAYS = [["pon", "PN"], ["wt", "WT"], ["sr", "ŚR"], ["czw", "CZ"], ["pt", "PT"], ["sob", "SO"], ["niedz", "ND"], ["swieto", "Święto"]];
const PERIODS = ["Linia 1", "Linia 2", "Poza domem"];
const COLORS = ["#4aa3e8", "#9b7be8", "#e8a03c"];
const TIMES = Array.from({ length: 97 }, (_, i) => `${String(Math.floor(i / 4)).padStart(2, "0")}:${String((i % 4) * 15).padStart(2, "0")}`);
const q = t => { const [h, m] = t.split(":").map(Number); return h * 4 + m / 15; };

class C14ScheduleCard extends HTMLElement {
  setConfig(config) {
    this._cfg = { ...SCH, ...config };
    this._day = this._day || "pon";
    this._draft = this._draft || {};      // draft[dzień][przedział] = [start, koniec]
    this._pending = this._pending || {};  // pending[dzień|przedział] = {start, koniec, t}
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._built = false;
  }
  getCardSize() { return 8; }
  set hass(hass) {
    this._hass = hass;
    const st = hass.states[this._cfg.entity];
    const sig = st ? JSON.stringify(st.attributes.dni || null) : "x";
    if (!this._built) { this._build(); this._built = true; }
    if (sig !== this._sig) { this._sig = sig; this._refresh(); }
  }
  _data() {
    const st = this._hass && this._hass.states[this._cfg.entity];
    return st && st.attributes && st.attributes.dni ? st.attributes : null;
  }
  _saved(day, p) { const d = this._data(); return d && d.dni[day] ? d.dni[day][p] : null; }
  _cur(day, p) { return (this._draft[day] && this._draft[day][p]) || this._saved(day, p) || ["00:00", "00:00"]; }
  _build() {
    this.shadowRoot.innerHTML = `
<style>
:host{display:block}
ha-card{background:var(--ha-card-background,#1c1c1c);border-radius:28px;color:var(--primary-text-color,#eee);padding:20px 22px}
.head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px}
.title{font-size:1.4rem;font-weight:700}.stamp{font-size:.72rem;opacity:.55}
.days{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;margin-bottom:16px}
.days button{background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:8px 2px;font:inherit;font-size:.8rem;cursor:pointer}
.days button.on{background:#2a7fc0;border-color:#4aa3e8;color:#fff}
.bar{position:relative;height:34px;border-radius:10px;background:rgba(255,255,255,.06);margin:6px 0 4px;overflow:hidden}
.seg{position:absolute;top:0;bottom:0;opacity:.85}
.seg.dr{opacity:.45;outline:2px dashed #fff;outline-offset:-2px}
.axis{display:flex;justify-content:space-between;font-size:.68rem;opacity:.5;margin-bottom:14px}
.per{border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:12px 14px;margin-bottom:10px}
.per.dr{border-style:dashed;border-color:#fff}
.per h4{margin:0 0 8px;font-size:.85rem;display:flex;justify-content:space-between;align-items:center}
.per h4 i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}
.per .st{font-size:.7rem;opacity:.6;font-weight:400}
.row{display:grid;grid-template-columns:1fr 1fr auto auto;gap:8px;align-items:end}
.row label{display:grid;gap:3px;font-size:.72rem;opacity:.8}
select,button.act{background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.18);border-radius:10px;padding:7px 8px;font:inherit}
button.act{cursor:pointer}button.save{background:#2a7fc0;border-color:#4aa3e8;color:#fff}button.save:disabled{opacity:.4;cursor:default}
.help{font-size:.72rem;opacity:.55;margin-top:6px}.err{color:#ff7a7a;font-size:.8rem;margin-bottom:8px}
</style>
<ha-card>
 <div class="head"><div class="title">${this._cfg.title}</div><div class="stamp" id="stamp"></div></div>
 <div class="err" id="err" hidden></div>
 <div class="days" id="days">${DAYS.map(d => `<button data-d="${d[0]}">${d[1]}</button>`).join("")}</div>
 <div class="bar" id="bar"></div>
 <div class="axis"><span>0:00</span><span>6:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>
 <div id="pers"></div>
 <div class="help">Każdy przedział zapisujesz osobno (dwa rejestry w jednym oknie, ok. 30 s). Koniec dnia: 24:00. „Wyłącz” ustawia 00:00 – 00:00.</div>
</ha-card>`;
    this.shadowRoot.getElementById("days").querySelectorAll("button").forEach(b =>
      b.addEventListener("click", () => { this._day = b.dataset.d; this._refresh(); }));
  }
  _refresh() {
    const $ = id => this.shadowRoot.getElementById(id);
    const data = this._data();
    $("days").querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.d === this._day));
    $("stamp").textContent = data ? "Odczyt: " + (data.odczyt || "") : "";
    const err = $("err");
    err.hidden = !!data;
    if (!data) err.textContent = "Brak odczytu harmonogramu (sensor " + this._cfg.entity + "). Poczekaj do 10 minut po starcie add-onu.";
    // podgląd osi 0-24
    let bar = "";
    PERIODS.forEach((_, p) => {
      const [s, e] = this._cur(this._day, p);
      const a = q(s), b = q(e); if (a === b) return;
      const dr = this._isDraft(this._day, p) ? " dr" : "";
      const seg = (x, y) => `<div class="seg${dr}" style="left:${x / 96 * 100}%;width:${(y - x) / 96 * 100}%;background:${COLORS[p]}"></div>`;
      bar += a < b ? seg(a, b) : seg(a, 96) + seg(0, b);
    });
    $("bar").innerHTML = bar;
    // trzy przedziały
    const opts = sel => TIMES.map(t => `<option${t === sel ? " selected" : ""}>${t}</option>`).join("");
    $("pers").innerHTML = PERIODS.map((n, p) => {
      const [s, e] = this._cur(this._day, p), dirty = this._isDraft(this._day, p);
      const pend = dirty ? null : this._pending[this._day + "|" + p];
      const stat = pend ? (pend.done ? "Zmiana potwierdzona" : "Oczekiwanie na potwierdzenie…")
        : dirty ? "Niezapisane zmiany" : (s === "00:00" && e === "00:00" ? "Wyłączony" : "");
      return `<div class="per${dirty ? " dr" : ""}"><h4><span><i style="background:${COLORS[p]}"></i>${n}</span><span class="st">${stat}</span></h4>
        <div class="row">
         <label>Początek<select data-p="${p}" data-k="0">${opts(s)}</select></label>
         <label>Koniec<select data-p="${p}" data-k="1">${opts(e)}</select></label>
         <button class="act" data-off="${p}">Wyłącz</button>
         <button class="act save" data-save="${p}" ${dirty && data ? "" : "disabled"}>Zapisz</button>
        </div></div>`;
    }).join("");
    $("pers").querySelectorAll("select").forEach(sel => sel.addEventListener("change", () => {
      const p = +sel.dataset.p, cur = [...this._cur(this._day, p)];
      cur[+sel.dataset.k] = sel.value;
      (this._draft[this._day] = this._draft[this._day] || {})[p] = cur;
      this._refresh();
    }));
    $("pers").querySelectorAll("[data-off]").forEach(b => b.addEventListener("click", () => {
      (this._draft[this._day] = this._draft[this._day] || {})[+b.dataset.off] = ["00:00", "00:00"];
      this._refresh();
    }));
    $("pers").querySelectorAll("[data-save]").forEach(b => b.addEventListener("click", () => this._save(+b.dataset.save)));
    // potwierdzenia: odczyt zgodny z wysłanym
    for (const k of Object.keys(this._pending)) {
      const [d, p] = k.split("|"), pend = this._pending[k], sv = this._saved(d, +p);
      if (!pend.done && sv && sv[0] === pend.start && sv[1] === pend.koniec) { pend.done = true; delete (this._draft[d] || {})[+p]; }
    }
  }
  _isDraft(day, p) {
    const d = this._draft[day] && this._draft[day][p], sv = this._saved(day, p);
    return !!(d && sv && (d[0] !== sv[0] || d[1] !== sv[1]));
  }
  _save(p) {
    const [s, e] = this._cur(this._day, p);
    this._hass.callService("mqtt", "publish", { topic: this._cfg.topic, payload: JSON.stringify({ dzien: this._day, przedzial: p + 1, start: s, koniec: e }) });
    this._pending[this._day + "|" + p] = { start: s, koniec: e, done: false, t: Date.now() };
    this._refresh();
  }
}
customElements.define("c14-schedule-card", C14ScheduleCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "c14-schedule-card", name: "C14 Harmonogram Nano", description: "Harmonogram tygodniowy i świąteczny Nano One (Compit C14)" });
