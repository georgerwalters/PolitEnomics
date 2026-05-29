/**
 * dashboard.js — PolitEconomics Country Dashboard
 *
 * Renders Tier-1 headline stat cards (big number + sparkline + trend arrow)
 * and Tier-2 structural gauge dials for a single selected country.
 *
 * Depends on: Chart.js (loaded before this file)
 * Does NOT depend on ui.js / app.js / charts.js — fully self-contained.
 */

/* ==========================================================================
   CONSTANTS
   ========================================================================== */
const DASH_STATUS_COLOR = {
  green:   "#22C55E",
  amber:   "#F59E0B",
  red:     "#EF4444",
  neutral: "#94A3B8",
};

const DASH_STATUS_BG = {
  green:   "rgba(34,197,94,0.14)",
  amber:   "rgba(245,158,11,0.14)",
  red:     "rgba(239,68,68,0.14)",
  neutral: "rgba(148,163,184,0.06)",
};

// All 10 countries already in the site
const DASH_COUNTRIES = [
  ["GB", "United Kingdom"],
  ["US", "United States"],
  ["CN", "China"],
  ["DE", "Germany"],
  ["JP", "Japan"],
  ["IN", "India"],
  ["FR", "France"],
  ["IT", "Italy"],
  ["BR", "Brazil"],
  ["CA", "Canada"],
];


/* ==========================================================================
   STATE
   ========================================================================== */
let _currentCountry = "GB";
let _sparkCharts    = {};   // canvasId → Chart instance
let _gaugeCharts    = {};   // canvasId → Chart instance


/* ==========================================================================
   INIT
   ========================================================================== */
function initDashboard() {
  const sel = document.getElementById("dash-country-select");
  if (!sel) return;

  DASH_COUNTRIES.forEach(([code, name]) => {
    const opt       = document.createElement("option");
    opt.value       = code;
    opt.textContent = name;
    if (code === _currentCountry) opt.selected = true;
    sel.appendChild(opt);
  });

  sel.addEventListener("change", () => {
    _currentCountry = sel.value;
    loadDashboard(_currentCountry);
  });

  loadDashboard(_currentCountry);
}


/* ==========================================================================
   LOAD — fetch and render
   ========================================================================== */
async function loadDashboard(country) {
  const elContent = document.getElementById("dash-content");
  const elLoading = document.getElementById("dash-loading");
  const elError   = document.getElementById("dash-error");

  // Close any open drill-down panel when switching countries
  if (typeof closeDrillPanel === "function") closeDrillPanel();

  elContent.setAttribute("hidden", "");
  elError.setAttribute("hidden", "");
  elLoading.removeAttribute("hidden");

  // Destroy existing Chart instances before re-render
  Object.values(_sparkCharts).forEach(c => c.destroy());
  Object.values(_gaugeCharts).forEach(c => c.destroy());
  _sparkCharts = {};
  _gaugeCharts = {};

  try {
    const res = await fetch(`/api/dashboard?country=${country}`);
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.error || `HTTP ${res.status}`);
    }
    const data = await res.json();

    const nameEl = document.getElementById("dash-country-name");
    if (nameEl) nameEl.textContent = data.country_name;

    renderTier1(data.tier1 || []);
    renderTier2(data.tier2 || []);

    elLoading.setAttribute("hidden", "");
    elContent.removeAttribute("hidden");

  } catch (err) {
    console.error("[dashboard.js]", err);
    const msgEl = document.getElementById("dash-error-msg");
    if (msgEl) msgEl.textContent = `Could not load dashboard: ${err.message}`;
    elLoading.setAttribute("hidden", "");
    elError.removeAttribute("hidden");
  }
}


/* ==========================================================================
   TIER 1 — headline stat cards
   ========================================================================== */
function renderTier1(indicators) {
  const grid = document.getElementById("dash-tier1");
  if (!grid) return;
  grid.innerHTML = "";

  indicators.forEach((ind, i) => {
    const card = buildStatCard(ind, i);
    grid.appendChild(card);

    // Sparkline — render after card is in DOM
    if (ind.sparkline && ind.sparkline.length > 1) {
      const canvas = card.querySelector(".sparkline-canvas");
      if (canvas) {
        const id = `spark-${ind.id}`;
        canvas.id = id;
        _sparkCharts[id] = createSparkline(canvas, ind.sparkline, ind.status);
      }
    }
  });
}

function buildStatCard(ind, index) {
  const status = ind.status || "neutral";
  const card   = document.createElement("div");
  card.className = `stat-card stat-card--${status}`;
  card.style.animationDelay = `${index * 70}ms`;
  card.dataset.indicatorId   = ind.id;
  card.dataset.indicatorName = ind.name;

  // ── Big number ──
  const numStr  = _dashFmtNumber(ind.value);
  const unitStr = ind.unit || "";

  // ── Trend row ──
  let trendHtml = "";
  if (ind.change !== null && ind.change !== undefined && ind.value !== null) {
    const arrow      = ind.change > 0 ? "↑" : ind.change < 0 ? "↓" : "→";
    const arrowClass = ind.trend_good === true  ? "good"
                     : ind.trend_good === false ? "bad"
                     : "neutral";
    const pp         = unitStr === "%" ? "pp" : unitStr ? " " + unitStr : "";
    const sign       = ind.change > 0 ? "+" : "";
    const vsYear     = ind.prev_year ? `vs ${ind.prev_year}` : "vs prev. year";
    trendHtml = `
      <div class="stat-trend">
        <span class="stat-arrow stat-arrow--${arrowClass}">${arrow}</span>
        <span class="stat-change">${sign}${ind.change.toFixed(1)}${pp} ${vsYear}</span>
      </div>`;
  }

  // ── Sparkline slot ──
  const sparkHtml = (ind.sparkline && ind.sparkline.length > 1)
    ? `<div class="stat-sparkline"><canvas class="sparkline-canvas"></canvas></div>`
    : `<div class="stat-sparkline stat-sparkline--empty"></div>`;

  const unavailable = ind.value === null || ind.value === undefined;
  const descText    = unavailable && ind.id === "interest_rate"
    ? "Central bank rate unavailable for this country"
    : (ind.description || "");

  card.innerHTML = `
    <div class="stat-card-top">
      <span class="stat-name">${ind.name}</span>
      <span class="stat-year">${ind.year ?? "—"}</span>
    </div>
    <div class="stat-main">
      <span class="stat-value stat-value--${status}">${numStr}</span><span class="stat-unit">${_shortUnit(unitStr)}</span>
    </div>
    ${trendHtml}
    ${sparkHtml}
    <p class="stat-description">${descText}</p>`;

  return card;
}

function createSparkline(canvas, data, status) {
  const color = DASH_STATUS_COLOR[status] || DASH_STATUS_COLOR.neutral;
  return new Chart(canvas, {
    type: "line",
    data: {
      labels:   data.map(p => p.year),
      datasets: [{
        data:            data.map(p => p.value),
        borderColor:     color,
        backgroundColor: color + "22",
        borderWidth:     1.5,
        pointRadius:     0,
        tension:         0.4,
        fill:            true,
        spanGaps:        true,
      }],
    },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      animation:           { duration: 700, easing: "easeOutQuart" },
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales:  { x: { display: false }, y: { display: false } },
    },
  });
}


/* ==========================================================================
   TIER 2 — gauge dial cards
   ========================================================================== */
function renderTier2(indicators) {
  const grid = document.getElementById("dash-tier2");
  if (!grid) return;
  grid.innerHTML = "";

  indicators.forEach((ind, i) => {
    const card = buildGaugeCard(ind, i);
    grid.appendChild(card);

    if (ind.value !== null) {
      const canvas = card.querySelector(".gauge-canvas");
      if (canvas) {
        const id = `gauge-${ind.id}`;
        canvas.id = id;
        _gaugeCharts[id] = createGauge(canvas, ind.value, ind.gauge_max || 100, ind.status);
      }
    }
  });
}

function buildGaugeCard(ind, index) {
  const status = ind.status || "neutral";
  const card   = document.createElement("div");
  card.className = `gauge-card gauge-card--${status}`;
  card.style.animationDelay = `${(index + 6) * 70}ms`;
  card.dataset.indicatorId   = ind.id;
  card.dataset.indicatorName = ind.name;

  const valueDisplay = ind.value !== null
    ? _dashFmtNumber(ind.value) + _shortUnit(ind.unit || "")
    : "N/A";

  card.innerHTML = `
    <div class="gauge-sizer">
      <canvas class="gauge-canvas"></canvas>
    </div>
    <div class="gauge-center-value">
      <span class="gauge-value gauge-value--${status}">${valueDisplay}</span>
      <span class="gauge-year">${ind.year ?? ""}</span>
    </div>
    <div class="gauge-name">${ind.name}</div>
    <div class="gauge-desc">${ind.description || ""}</div>`;

  return card;
}

function createGauge(canvas, value, maxValue, status) {
  const color  = DASH_STATUS_COLOR[status] || DASH_STATUS_COLOR.neutral;
  const filled = Math.min(Math.max(value, 0), maxValue);
  const rest   = Math.max(maxValue - filled, 0);

  return new Chart(canvas, {
    type: "doughnut",
    data: {
      datasets: [{
        data:            [filled, rest],
        backgroundColor: [color, "rgba(255,255,255,0.06)"],
        borderWidth:     0,
        hoverOffset:     0,
      }],
    },
    options: {
      circumference:       180,   // semi-circle
      rotation:            -90,   // start at 9 o'clock (left)
      cutout:              "72%",
      responsive:          true,
      maintainAspectRatio: false,
      animation:           { duration: 900, easing: "easeOutQuart" },
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
    },
  });
}


/* ==========================================================================
   FORMATTING HELPERS
   ========================================================================== */

/** Format a numeric value to max 1 decimal place, suppressing trailing .0 */
function _dashFmtNumber(value) {
  if (value === null || value === undefined) return "—";
  const rounded = Math.round(value * 10) / 10;
  return rounded % 1 === 0 ? rounded.toFixed(0) : rounded.toFixed(1);
}

/** Shorten long unit strings for the big-number display */
function _shortUnit(unit) {
  if (!unit) return "";
  if (unit === "% of GDP" || unit === "% GDP") return "%";
  return unit;
}


/* ==========================================================================
   BOOT
   ========================================================================== */
initDashboard();
