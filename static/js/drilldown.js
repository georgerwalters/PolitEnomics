/**
 * drilldown.js — Country Dashboard card drill-down panel
 *
 * Clicking any stat-card or gauge-card opens a full-width panel that shows:
 *   1. 30-year historical trend line chart with annotated global events
 *   2. Composition breakdown (pie/bar) or contextual stat tiles
 *   3. 10-country comparison horizontal bar chart
 *
 * Depends on: Chart.js, dashboard.js (shares _currentCountry + DASH_COUNTRIES)
 */

/* ==========================================================================
   CONSTANTS
   ========================================================================== */
const DRILL_PALETTE = [
  "#3B82F6", "#22C55E", "#F59E0B", "#EC4899",
  "#8B5CF6", "#14B8A6", "#F97316", "#94A3B8",
];

const DRILL_GRID_COLOR  = "rgba(255,255,255,0.05)";
const DRILL_TICK_COLOR  = "#64748B";
const DRILL_LINE_COLOR  = "#94A3B8";


/* ==========================================================================
   ANNOTATION PLUGIN
   Draws vertical dashed lines on the trend chart for global events.
   Registered globally so all Chart instances can opt-in via plugin options.
   ========================================================================== */
const _drillAnnoPlugin = {
  id: "drillAnnotations",
  afterDraw(chart, _args, opts) {
    if (!opts?.items?.length) return;
    const { ctx, scales, chartArea } = chart;
    const xScale = scales.x;
    if (!xScale) return;

    ctx.save();
    opts.items.forEach(({ year, label }) => {
      const x = xScale.getPixelForValue(year);
      if (x == null || x < chartArea.left || x > chartArea.right) return;

      // Dashed vertical line
      ctx.beginPath();
      ctx.strokeStyle = "rgba(148,163,184,0.28)";
      ctx.lineWidth   = 1;
      ctx.setLineDash([3, 4]);
      ctx.moveTo(x, chartArea.top);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();
      ctx.setLineDash([]);

      // Small circle at the top of the line
      ctx.beginPath();
      ctx.fillStyle = "rgba(148,163,184,0.45)";
      ctx.arc(x, chartArea.top + 5, 2.5, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  },
};

Chart.register(_drillAnnoPlugin);


/* ==========================================================================
   STATE
   ========================================================================== */
let _drillTrendChart      = null;
let _drillBreakdownChart  = null;
let _drillComparisonChart = null;
let _activeCard           = null;


/* ==========================================================================
   INIT
   ========================================================================== */
function initDrilldown() {
  const tier1    = document.getElementById("dash-tier1");
  const tier2    = document.getElementById("dash-tier2");
  const closeBtn = document.getElementById("drill-close-btn");

  // Event delegation — works even as cards are rebuilt on country switch
  tier1?.addEventListener("click", e => {
    const card = e.target.closest(".stat-card[data-indicator-id]");
    if (card) _openPanel(card);
  });
  tier2?.addEventListener("click", e => {
    const card = e.target.closest(".gauge-card[data-indicator-id]");
    if (card) _openPanel(card);
  });

  closeBtn?.addEventListener("click", closeDrillPanel);
}


/* ==========================================================================
   OPEN / CLOSE
   ========================================================================== */
function _openPanel(cardEl) {
  // Clicking the active card again toggles the panel off
  if (_activeCard === cardEl) {
    closeDrillPanel();
    return;
  }

  // Highlight selected card
  if (_activeCard) _activeCard.classList.remove("card--active");
  _activeCard = cardEl;
  cardEl.classList.add("card--active");

  const indicatorId   = cardEl.dataset.indicatorId;
  const indicatorName = cardEl.dataset.indicatorName;

  // Update panel header
  document.getElementById("drill-title").textContent = indicatorName || "—";
  const badge = document.getElementById("drill-country-badge");
  if (badge) badge.textContent = _countryName(_currentCountry);

  // Show panel and enter loading state
  const panel = document.getElementById("drill-panel");
  panel.removeAttribute("hidden");
  _setDrillState("loading");

  // Smooth scroll to panel
  setTimeout(() => panel.scrollIntoView({ behavior: "smooth", block: "nearest" }), 60);

  // Destroy previous charts
  _destroyCharts();

  // Fetch from API
  fetch(`/api/drilldown?country=${_currentCountry}&indicator=${indicatorId}`)
    .then(r => {
      if (!r.ok) return r.json().catch(() => ({})).then(b =>
        Promise.reject(new Error(b.error || `HTTP ${r.status}`))
      );
      return r.json();
    })
    .then(data => {
      _renderPanel(data);
      _setDrillState("content");
    })
    .catch(err => {
      console.error("[drilldown]", err);
      const msgEl = document.getElementById("drill-error-msg");
      if (msgEl) msgEl.textContent = `Could not load data: ${err.message}`;
      _setDrillState("error");
    });
}

function closeDrillPanel() {
  if (_activeCard) {
    _activeCard.classList.remove("card--active");
    _activeCard = null;
  }
  document.getElementById("drill-panel")?.setAttribute("hidden", "");
  _destroyCharts();
}

function _setDrillState(state) {
  const loading = document.getElementById("drill-loading");
  const error   = document.getElementById("drill-error");
  const content = document.getElementById("drill-content");
  [loading, error, content].forEach(el => el?.setAttribute("hidden", ""));
  if (state === "loading") loading?.removeAttribute("hidden");
  if (state === "error")   error?.removeAttribute("hidden");
  if (state === "content") content?.removeAttribute("hidden");
}

function _destroyCharts() {
  _drillTrendChart?.destroy();
  _drillBreakdownChart?.destroy();
  _drillComparisonChart?.destroy();
  _drillTrendChart = _drillBreakdownChart = _drillComparisonChart = null;
}


/* ==========================================================================
   RENDER PANEL
   ========================================================================== */
function _renderPanel(data) {
  // ── Trend chart ──────────────────────────────────────────────────────────
  const trendCanvas = document.getElementById("drill-trend-canvas");
  if (trendCanvas && data.trend?.length > 1) {
    _drillTrendChart = _buildTrendChart(trendCanvas, data.trend, data.annotations || [], data.unit || "");
  } else if (trendCanvas) {
    trendCanvas.parentElement.innerHTML =
      `<div class="drill-unavailable">Historical data unavailable for this indicator.</div>`;
  }

  // Annotation legend chips below the trend chart
  const annoLegend = document.getElementById("drill-anno-legend");
  if (annoLegend) {
    const chips = (data.annotations || [])
      .map(a => `<span class="drill-anno-chip"><strong>${a.year}</strong> ${a.label}</span>`)
      .join("");
    annoLegend.innerHTML = chips
      ? `<div class="drill-anno-chips">${chips}</div>`
      : "";
  }

  // ── Breakdown ────────────────────────────────────────────────────────────
  const breakdownArea = document.getElementById("drill-breakdown-area");
  if (breakdownArea) {
    _renderBreakdown(breakdownArea, data.breakdown, data.country, data.unit || "");
  }

  // ── Comparison chart ─────────────────────────────────────────────────────
  const compCanvas = document.getElementById("drill-comparison-canvas");
  if (compCanvas && data.comparison?.some(c => c.value !== null)) {
    _drillComparisonChart = _buildComparisonChart(compCanvas, data.comparison, data.country, data.unit || "");
  } else if (compCanvas) {
    compCanvas.parentElement.innerHTML =
      `<div class="drill-unavailable">Comparison data unavailable.</div>`;
  }
}


/* ==========================================================================
   TREND CHART
   ========================================================================== */
function _buildTrendChart(canvas, trend, annotations, unit) {
  const color = "#3B82F6";
  return new Chart(canvas, {
    type: "line",
    data: {
      labels:   trend.map(p => p.year),
      datasets: [{
        data:             trend.map(p => p.value),
        borderColor:      color,
        backgroundColor:  "rgba(59,130,246,0.08)",
        borderWidth:      2,
        pointRadius:      0,
        pointHoverRadius: 4,
        pointHoverBackgroundColor: color,
        tension:          0.3,
        fill:             true,
        spanGaps:         true,
      }],
    },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      animation:           { duration: 700, easing: "easeOutQuart" },
      interaction:         { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(6,13,31,0.92)",
          borderColor:     "rgba(255,255,255,0.1)",
          borderWidth:     1,
          titleColor:      "#94A3B8",
          bodyColor:       "#F1F5F9",
          callbacks: {
            label: ctx => ` ${ctx.parsed.y != null ? ctx.parsed.y.toFixed(1) : "N/A"}${unit ? " " + unit : ""}`,
          },
        },
        drillAnnotations: { items: annotations },
      },
      scales: {
        x: {
          grid:  { color: DRILL_GRID_COLOR },
          ticks: { color: DRILL_TICK_COLOR, maxTicksLimit: 8, font: { size: 11 } },
        },
        y: {
          grid:  { color: DRILL_GRID_COLOR },
          ticks: {
            color:    DRILL_TICK_COLOR,
            font:     { size: 11 },
            callback: v => `${v}${unit ? " " + unit : ""}`,
          },
        },
      },
    },
  });
}


/* ==========================================================================
   BREAKDOWN
   ========================================================================== */
function _renderBreakdown(container, breakdown, country, unit) {
  container.innerHTML = "";

  if (!breakdown || breakdown.type === "unavailable") {
    container.innerHTML = `<div class="drill-unavailable">${breakdown?.message || "No breakdown available."}</div>`;
    return;
  }

  if (breakdown.type === "composition") {
    if (!breakdown.available) {
      container.innerHTML = `<div class="drill-unavailable">${breakdown.unavailable_msg || "Breakdown data unavailable."}</div>`;
      return;
    }

    // Filter to components that have data
    const comps  = breakdown.components.filter(c => c.value !== null);
    const labels = comps.map(c => c.label);
    const values = comps.map(c => c.value);
    const colors = DRILL_PALETTE.slice(0, comps.length);

    const wrap   = document.createElement("div");
    wrap.className = "drill-breakdown-chart-wrap";
    const canvas = document.createElement("canvas");
    wrap.appendChild(canvas);
    container.appendChild(wrap);

    const bUnit = breakdown.unit || unit;

    if (breakdown.chart === "pie") {
      _drillBreakdownChart = new Chart(canvas, {
        type: "doughnut",
        data: {
          labels,
          datasets: [{
            data:            values,
            backgroundColor: colors,
            borderColor:     "#060D1F",
            borderWidth:     2,
            hoverOffset:     6,
          }],
        },
        options: {
          responsive:          true,
          maintainAspectRatio: false,
          animation:           { duration: 600 },
          plugins: {
            legend: {
              display:  true,
              position: "bottom",
              labels: {
                color:     DRILL_LINE_COLOR,
                font:      { size: 11 },
                padding:   10,
                boxWidth:  12,
                boxHeight: 12,
              },
            },
            tooltip: {
              callbacks: {
                label: ctx => ` ${ctx.label}: ${ctx.parsed.toFixed(1)}${bUnit ? " " + bUnit : ""}`,
              },
            },
            drillAnnotations: { items: [] },
          },
        },
      });

    } else {
      // Horizontal bar
      _drillBreakdownChart = new Chart(canvas, {
        type: "bar",
        data: {
          labels,
          datasets: [{
            data:            values,
            backgroundColor: colors,
            borderRadius:    4,
            borderWidth:     0,
          }],
        },
        options: {
          indexAxis:           "y",
          responsive:          true,
          maintainAspectRatio: false,
          animation:           { duration: 600 },
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: ctx => ` ${ctx.parsed.x.toFixed(1)}${bUnit ? " " + bUnit : ""}`,
              },
            },
            drillAnnotations: { items: [] },
          },
          scales: {
            x: {
              grid:  { color: DRILL_GRID_COLOR },
              ticks: { color: DRILL_TICK_COLOR, font: { size: 11 } },
            },
            y: {
              grid:  { display: false },
              ticks: { color: DRILL_LINE_COLOR, font: { size: 11 } },
            },
          },
        },
      });
    }

    if (breakdown.note) {
      const note = document.createElement("p");
      note.className = "drill-note";
      note.textContent = breakdown.note;
      container.appendChild(note);
    }
    return;
  }

  if (breakdown.type === "contextual") {
    const grid = document.createElement("div");
    grid.className = "drill-context-grid";

    (breakdown.stats || []).forEach(stat => {
      const val = stat.value != null ? stat.value.toFixed(1) : "—";
      const tile = document.createElement("div");
      tile.className = "drill-stat-tile";
      tile.innerHTML = `
        <div class="drill-tile-label">${stat.label}</div>
        <div class="drill-tile-value">${val}<span class="drill-tile-unit">${stat.unit || ""}</span></div>
        ${stat.year ? `<div class="drill-tile-year">${stat.year}</div>` : ""}`;
      grid.appendChild(tile);
    });

    container.appendChild(grid);

    if (breakdown.note) {
      const note = document.createElement("p");
      note.className = "drill-note";
      note.textContent = breakdown.note;
      container.appendChild(note);
    }
    return;
  }

  container.innerHTML = `<div class="drill-unavailable">No breakdown available.</div>`;
}


/* ==========================================================================
   COMPARISON CHART
   ========================================================================== */
function _buildComparisonChart(canvas, comparison, selectedCountry, unit) {
  // Sort descending by value; nulls go to end
  const sorted = [...comparison].sort((a, b) => {
    if (a.value === null) return 1;
    if (b.value === null) return -1;
    return b.value - a.value;
  });

  const labels = sorted.map(c => c.name);
  const values = sorted.map(c => c.value);
  const colors = sorted.map(c =>
    c.country === selectedCountry
      ? "#3B82F6"
      : "rgba(148,163,184,0.18)"
  );
  const borders = sorted.map(c =>
    c.country === selectedCountry
      ? "#3B82F6"
      : "rgba(148,163,184,0.3)"
  );

  return new Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        data:            values,
        backgroundColor: colors,
        borderColor:     borders,
        borderWidth:     1,
        borderRadius:    4,
      }],
    },
    options: {
      indexAxis:           "y",
      responsive:          true,
      maintainAspectRatio: false,
      animation:           { duration: 700, easing: "easeOutQuart" },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => ctx.parsed.x != null
              ? ` ${ctx.parsed.x.toFixed(1)}${unit ? " " + unit : ""}`
              : " N/A",
          },
        },
        drillAnnotations: { items: [] },
      },
      scales: {
        x: {
          grid:  { color: DRILL_GRID_COLOR },
          ticks: { color: DRILL_TICK_COLOR, font: { size: 11 } },
        },
        y: {
          grid:  { display: false },
          ticks: { color: DRILL_LINE_COLOR, font: { size: 11 } },
        },
      },
    },
  });
}


/* ==========================================================================
   HELPERS
   ========================================================================== */
function _countryName(code) {
  const entry = DASH_COUNTRIES.find(([c]) => c === code);
  return entry ? entry[1] : code;
}


/* ==========================================================================
   BOOT
   ========================================================================== */
initDrilldown();
