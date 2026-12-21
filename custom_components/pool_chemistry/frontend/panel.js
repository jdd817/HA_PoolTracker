// Pool Chemistry dashboard: a Home Assistant sidebar panel with no dependencies.

// Categorical colors in fixed order (light, dark), validated as a set.
const COLORS = {
  free_chlorine: ["#257de0", "#338ced"],
  cya: ["#f47230", "#e76624"],
  ph: ["#00b894", "#00a888"],
  total_alkalinity: ["#f2a600", "#d28e05"],
  calcium_hardness: ["#ee7fac", "#e24d8b"],
  temperature: ["#008a17", "#0aac23"],
  csi: ["#6a4ce2", "#9887ef"],
};
const RANGES = [["30 days", 30], ["90 days", 90], ["1 year", 365], ["All", 0]];
const H = 360;
const PAD = { left: 76, right: 16, top: 12, bottom: 28 };

const STYLE = `
  :host { display:block; min-height:100%; background:var(--primary-background-color);
    color:var(--primary-text-color); font-family:var(--paper-font-body1_-_font-family, system-ui, sans-serif); }
  header { display:flex; align-items:center; gap:8px; height:56px; padding:0 12px;
    background:var(--app-header-background-color); color:var(--app-header-text-color, #fff); font-size:20px; }
  main { max-width:1100px; margin:0 auto; padding:16px; }
  .tiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(230px, 1fr)); gap:12px; }
  .card { background:var(--card-background-color); border-radius:12px; padding:14px 16px;
    border:1px solid var(--divider-color); }
  .name, .when, .status, .axis { color:var(--secondary-text-color); }
  .name { font-size:14px; cursor:pointer; }
  .value { font-size:32px; margin:4px 0; }
  .value small { font-size:14px; color:var(--secondary-text-color); margin-left:4px; }
  .status, .when { font-size:12px; min-height:17px; }
  form { display:flex; gap:6px; margin-top:8px; }
  input { flex:1; min-width:0; padding:6px 8px; border-radius:6px; border:1px solid var(--divider-color);
    background:var(--primary-background-color); color:inherit; font:inherit; }
  button { padding:6px 10px; border-radius:6px; border:1px solid var(--divider-color);
    background:none; color:inherit; font:inherit; font-size:13px; cursor:pointer; }
  button[aria-pressed="true"] { border-color:var(--primary-color); background:var(--secondary-background-color); }
  button[aria-pressed="false"].series { opacity:.45; }
  .row { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px; }
  .chart { margin-top:16px; }
  .chart h2 { margin:0 0 4px; font-size:16px; font-weight:500; }
  .hint { font-size:12px; color:var(--secondary-text-color); margin:0 0 10px; }
  .plot { position:relative; }
  svg { display:block; width:100%; height:${H}px; }
  svg text { fill:var(--secondary-text-color); font-size:11px; }
  .dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; }
  .tip { position:absolute; top:8px; pointer-events:none; background:var(--card-background-color);
    border:1px solid var(--divider-color); border-radius:8px; padding:8px 10px; font-size:12px;
    white-space:nowrap; box-shadow:0 4px 12px rgba(0,0,0,.2); }
  .error { color:var(--error-color); margin-bottom:10px; }
  details { margin-top:12px; font-size:13px; }
  table { border-collapse:collapse; width:100%; }
  td, th { text-align:left; padding:4px 8px; border-bottom:1px solid var(--divider-color);
    font-variant-numeric:tabular-nums; }
  .scroll { max-height:300px; overflow:auto; }
`;

class PoolChemistryPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.hidden_ = new Set();
    this.days = 90;
    this.data = null;
    this.signature = "";
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.shadowRoot.firstChild) this.build();
    this.menu.hass = hass;
    // Refetch only when one of our entities changed.
    const signature = this.data
      ? this.data.series.map((s) => hass.states[s.entity_id]?.last_updated).join("|")
      : "";
    if (!this.data || signature !== this.signature) {
      this.signature = signature;
      this.load();
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this.menu) this.menu.narrow = narrow;
  }

  connectedCallback() {
    this.observer = new ResizeObserver(() => this.data && this.drawChart());
    this.observer.observe(this);
  }

  disconnectedCallback() {
    this.observer?.disconnect();
  }

  build() {
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>
      <header><span class="menu"></span><span>Pool</span></header>
      <main>
        <div class="error" role="alert"></div>
        <div class="tiles"></div>
        <section class="card chart">
          <h2>History</h2>
          <p class="hint"></p>
          <div class="row ranges"></div>
          <div class="row legend"></div>
          <div class="plot"><svg role="img" aria-label="Pool chemistry history"></svg><div class="tip" hidden></div></div>
          <details><summary>Show as table</summary><div class="scroll"></div></details>
        </section>
      </main>`;
    this.menu = document.createElement("ha-menu-button");
    this.menu.narrow = this._narrow;
    this.$(".menu").append(this.menu);
    for (const [label, days] of RANGES) {
      const button = this.button(label, () => { this.days = days; this.renderChart(); });
      button.dataset.days = days;
      this.$(".ranges").append(button);
    }
    this.$("details").addEventListener("toggle", () => this.renderTable());
    const svg = this.$("svg");
    svg.addEventListener("pointermove", (e) => this.hover(e));
    svg.addEventListener("pointerleave", () => this.unhover());
  }

  $(selector) {
    return this.shadowRoot.querySelector(selector);
  }

  button(label, onClick) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", onClick);
    return button;
  }

  async load() {
    if (this.loading) { this.reload = true; return; }
    this.loading = true;
    try {
      this.data = await this._hass.callWS({ type: "pool_chemistry/data" });
      this.signature = this.data.series.map((s) => this._hass.states[s.entity_id]?.last_updated).join("|");
      this.renderTiles();
      this.renderChart();
    } catch (err) {
      this.showError(err);
    }
    this.loading = false;
    if (this.reload) { this.reload = false; this.load(); }
  }

  showError(err) {
    this.$(".error").textContent = err ? err.message || String(err) : "";
  }

  // Temperature is stored in deg F; show it in the user's unit.
  get celsius() {
    return this._hass.config.unit_system.temperature === "°C";
  }

  format(series, value) {
    if (value == null) return "—";
    if (series.key === "temperature") return (this.celsius ? ((value - 32) * 5) / 9 : value).toFixed(1);
    if (series.key === "csi") return (value > 0 ? "+" : "") + value.toFixed(2);
    return String(Math.round(value * 100) / 100);
  }

  unit(series) {
    if (series.key === "temperature") return this.celsius ? "°C" : "°F";
    return series.unit || "";
  }

  when(seconds) {
    return new Date(seconds * 1000).toLocaleString(this._hass.locale?.language, {
      year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
    });
  }

  color(key) {
    return COLORS[key][this._hass.themes?.darkMode ? 1 : 0];
  }

  renderTiles() {
    const tiles = this.$(".tiles");
    for (const s of this.data.series) {
      let tile = tiles.querySelector(`[data-key="${s.key}"]`);
      if (!tile) tile = tiles.appendChild(this.createTile(s));
      tile.querySelector(".value").firstChild.textContent = this.format(s, s.value);
      tile.querySelector("small").textContent = this.unit(s);
      let status = "";
      if (s.key !== "temperature" && s.value != null) {
        const [low, high] = s.target;
        status = s.value < low ? "▼ Low" : s.value > high ? "▲ High" : "✓ In range";
        status += ` (${low} to ${high})`;
      } else if (s.key === "csi") {
        status = "Needs pH, CYA, alkalinity, hardness and temperature";
      } else if (s.key === "temperature") {
        status = `From ${this.data.source_entity}`;
      }
      tile.querySelector(".status").textContent = status;
      // Temperature and CSI deliberately carry no timestamp.
      if (s.measured) {
        tile.querySelector(".when").textContent =
          s.last_measured == null ? "Never measured" : `Measured ${this.when(s.last_measured)}`;
        tile.querySelector(".undo").hidden = s.last_measured == null;
      }
    }
  }

  createTile(s) {
    const tile = document.createElement("div");
    tile.className = "card";
    tile.dataset.key = s.key;
    tile.innerHTML = `<div class="name"></div><div class="value"><span></span><small></small></div>
      <div class="status"></div>`;
    const name = tile.querySelector(".name");
    name.textContent = s.name;
    name.addEventListener("click", () =>
      this.dispatchEvent(new CustomEvent("hass-more-info", {
        bubbles: true, composed: true, detail: { entityId: s.entity_id },
      })));
    if (!s.measured) return tile;

    tile.insertAdjacentHTML("beforeend",
      `<div class="when"></div><form><input type="number" required inputmode="decimal"><button>Save</button></form>`);
    const form = tile.querySelector("form");
    const input = form.querySelector("input");
    Object.assign(input, { min: s.min, max: s.max, step: "any", placeholder: "New reading" });
    input.setAttribute("aria-label", `New ${s.name} reading`);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await this._hass.callService("number", "set_value", {
          entity_id: s.entity_id, value: Number(input.value),
        });
        input.value = "";
        this.showError();
        this.load();
      } catch (err) {
        this.showError(err);
      }
    });
    const undo = this.button("Undo", async () => {
      if (!confirm(`Delete the latest ${s.name} reading?`)) return;
      try {
        await this._hass.callWS({ type: "pool_chemistry/undo", key: s.key });
        this.load();
      } catch (err) {
        this.showError(err);
      }
    });
    undo.className = "undo";
    undo.title = "Delete the latest reading";
    form.append(undo);
    return tile;
  }

  renderChart() {
    for (const b of this.$(".ranges").children) b.setAttribute("aria-pressed", Number(b.dataset.days) === this.days);
    const legend = this.$(".legend");
    legend.textContent = "";
    for (const s of this.data.series) {
      const b = this.button(s.name, () => {
        this.hidden_.has(s.key) ? this.hidden_.delete(s.key) : this.hidden_.add(s.key);
        this.renderChart();
      });
      b.className = "series";
      b.setAttribute("aria-pressed", !this.hidden_.has(s.key));
      const dot = document.createElement("span");
      dot.className = "dot";
      dot.style.background = this.color(s.key);
      b.prepend(dot);
      legend.append(b);
    }
    this.drawChart();
    this.renderTable();
  }

  // Position on the shared axis: -1 is the low end of target, +1 the high end.
  position(series, value) {
    const [low, high] = series.target;
    return (value - (low + high) / 2) / ((high - low) / 2);
  }

  drawChart() {
    const svg = this.$("svg");
    const width = svg.clientWidth;
    if (!width) return;
    this.unhover();
    const visible = this.data.series.filter((s) => !this.hidden_.has(s.key));
    const single = visible.length === 1 ? visible[0] : null;
    this.$(".hint").textContent = single
      ? `${single.name} in its own units. The shaded band is ${single.key === "temperature" ? "a reference range" : "the target range"}.`
      : "The values have very different scales, so each is plotted against its own target range (shaded). " +
        "Temperature uses 70–90 °F as its reference. Hover for actual values; select one series to see its units.";

    const now = Date.now() / 1000;
    const all = visible.flatMap((s) => s.history.map((p) => p[0]));
    let start = this.days ? now - this.days * 86400 : Math.min(now - 86400, ...all);
    const end = now;
    const x = (t) => PAD.left + ((t - start) / (end - start)) * (width - PAD.left - PAD.right);

    // Include the point just before the window so lines enter from the left.
    const lines = visible.map((s) => {
      const first = s.history.findIndex((p) => p[0] >= start);
      const points = first < 0 ? [] : s.history.slice(Math.max(0, first - 1));
      return { s, points };
    });
    const positions = lines.flatMap((l) => l.points.map((p) => this.position(l.s, p[1])));
    // One wild reading must not flatten the rest: clamp the axis at +/-5.
    const lo = Math.max(-5, Math.min(-1.5, ...positions) - 0.2);
    const hi = Math.min(5, Math.max(1.5, ...positions) + 0.2);
    const y = (v) => PAD.top + ((hi - Math.min(hi, Math.max(lo, v))) / (hi - lo)) * (H - PAD.top - PAD.bottom);

    const right = width - PAD.right;
    let out = `<defs><clipPath id="clip"><rect x="${PAD.left}" y="0" width="${right - PAD.left}" height="${H}"/></clipPath></defs>
      <rect x="${PAD.left}" y="${y(1)}" width="${right - PAD.left}" height="${y(-1) - y(1)}" fill="var(--secondary-text-color)" opacity="0.1"/>`;
    const ticks = [-1, 0, 1].map((v) => {
      let label = ["Target low", "Mid", "Target high"][v + 1];
      if (single) {
        const [low, high] = single.target;
        label = this.format(single, [low, (low + high) / 2, high][v + 1]);
      }
      return [v, label];
    });
    for (const [v, label] of ticks) {
      out += `<line x1="${PAD.left}" x2="${right}" y1="${y(v)}" y2="${y(v)}" stroke="var(--divider-color)"/>
        <text x="${PAD.left - 8}" y="${y(v) + 4}" text-anchor="end">${label}</text>`;
    }
    const count = Math.max(2, Math.min(6, Math.floor(width / 140)));
    for (let i = 0; i < count; i++) {
      const t = start + ((end - start) * i) / (count - 1);
      const label = new Date(t * 1000).toLocaleDateString(this._hass.locale?.language,
        end - start > 300 * 86400 ? { month: "short", year: "numeric" } : { month: "short", day: "numeric" });
      const anchor = i === 0 ? "start" : i === count - 1 ? "end" : "middle";
      out += `<text x="${x(t)}" y="${H - 8}" text-anchor="${anchor}">${label}</text>`;
    }
    out += `<g clip-path="url(#clip)">`;
    for (const { s, points } of lines) {
      const color = this.color(s.key);
      const coords = points.map((p) => `${x(p[0]).toFixed(1)},${y(this.position(s, p[1])).toFixed(1)}`);
      if (coords.length > 1) {
        out += `<polyline points="${coords.join(" ")}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>`;
      }
      // Manual readings get a marker each; dense samples only mark the latest.
      const marked = s.measured ? coords : coords.slice(-1);
      for (const c of marked) {
        const [cx, cy] = c.split(",");
        out += `<circle cx="${cx}" cy="${cy}" r="4" fill="${color}" stroke="var(--card-background-color)" stroke-width="2"/>`;
      }
    }
    out += `</g><line class="cross" y1="${PAD.top}" y2="${H - PAD.bottom}" stroke="var(--secondary-text-color)" visibility="hidden"/>`;
    if (!positions.length) {
      out += `<text x="${(PAD.left + right) / 2}" y="${y(0) - 8}" text-anchor="middle">No readings in this period</text>`;
    }
    svg.innerHTML = out;
    this.scale = { start, end, width, lines };
  }

  hover(event) {
    if (!this.scale) return;
    const { start, end, width, lines } = this.scale;
    const px = event.offsetX;
    const span = width - PAD.left - PAD.right;
    const cursor = start + ((px - PAD.left) / span) * (end - start);
    const times = lines.flatMap((l) => l.points.map((p) => p[0])).filter((t) => t >= start);
    if (!times.length) return;
    const time = times.reduce((a, b) => (Math.abs(b - cursor) < Math.abs(a - cursor) ? b : a));
    const cx = PAD.left + ((time - start) / (end - start)) * span;
    const cross = this.$(".cross");
    cross.setAttribute("x1", cx);
    cross.setAttribute("x2", cx);
    cross.setAttribute("visibility", "visible");

    const tip = this.$(".tip");
    tip.textContent = "";
    tip.append(Object.assign(document.createElement("strong"), { textContent: this.when(time) }));
    for (const { s } of lines) {
      // The value in effect at that moment.
      const point = s.history.findLast((p) => p[0] <= time + 1);
      if (!point) continue;
      const row = document.createElement("div");
      const dot = document.createElement("span");
      dot.className = "dot";
      dot.style.background = this.color(s.key);
      row.append(dot, `${s.name}: ${this.format(s, point[1])} ${this.unit(s)}`);
      tip.append(row);
    }
    tip.hidden = false;
    tip.style.left = `${cx + 12 + tip.offsetWidth > width ? Math.max(0, cx - tip.offsetWidth - 12) : cx + 12}px`;
  }

  unhover() {
    this.$(".tip").hidden = true;
    this.$(".cross")?.setAttribute("visibility", "hidden");
  }

  renderTable() {
    if (!this.data || !this.$("details").open) return;
    const start = this.days ? Date.now() / 1000 - this.days * 86400 : 0;
    const rows = this.data.series
      .filter((s) => !this.hidden_.has(s.key))
      .flatMap((s) => s.history.filter((p) => p[0] >= start).map((p) => [p[0], s, p[1]]))
      .sort((a, b) => b[0] - a[0]);
    const table = document.createElement("table");
    table.innerHTML = "<tr><th>Time</th><th>Measure</th><th>Value</th></tr>";
    for (const [time, s, value] of rows.slice(0, 500)) {
      const tr = table.insertRow();
      for (const text of [this.when(time), s.name, `${this.format(s, value)} ${this.unit(s)}`]) {
        tr.insertCell().textContent = text;
      }
    }
    this.$(".scroll").replaceChildren(table);
  }
}

customElements.define("pool-chemistry-panel", PoolChemistryPanel);
