/**
 * app.js — PolitEconomics
 *
 * Main controller:
 *  1. Load countries and indicators from Flask on page load
 *  2. Manage country tag-input selector and category dropdown
 *  3. On Compare: fetch ALL indicators in category in parallel, render chart grid
 *  4. Each chart card has its own canvas, data table, and explainer
 *
 * Requires Flask running at http://localhost:5000
 */


/* ==========================================================================
   ELEMENT REFS
   ========================================================================== */
const categorySelect = document.getElementById("category-select");
const compareBtn     = document.getElementById("compare-btn");


/* ==========================================================================
   STATE
   ========================================================================== */
const indicatorsByCategory = {};  // populated from /api/indicators
const chartInstances = new Map(); // indicator id → Chart instance


/* ==========================================================================
   COUNTRY SELECTOR
   ========================================================================== */
const countrySelector = new CountrySelector({
  inputId:    "country-input",
  boxId:      "tag-input-box",
  dropdownId: "country-dropdown",
  onChange:   checkCompareReady,
});


/* ==========================================================================
   INIT
   ========================================================================== */
async function init() {
  showState("empty");
  await Promise.all([loadCountries(), loadIndicators()]);
}

async function loadCountries() {
  try {
    const res  = await fetch("/api/countries");
    if (!res.ok) throw new Error(`Status ${res.status}`);
    const json = await res.json();

    const list = Object.entries(json.countries)
      .map(([code, c]) => ({ code, name: c.name }))
      .sort((a, b) => a.name.localeCompare(b.name));

    countrySelector.setCountries(list);
  } catch (err) {
    console.error("[app.js] Could not load countries:", err);
  }
}

async function loadIndicators() {
  try {
    const res  = await fetch("/api/indicators");
    if (!res.ok) throw new Error(`Status ${res.status}`);
    const json = await res.json();

    json.indicators.forEach(ind => {
      if (!indicatorsByCategory[ind.category]) indicatorsByCategory[ind.category] = [];
      indicatorsByCategory[ind.category].push(ind);
    });

    categorySelect.innerHTML = '<option value="">Select a category…</option>';
    json.categories.forEach(cat => {
      const opt       = document.createElement("option");
      opt.value       = cat.id;
      opt.textContent = cat.name;
      categorySelect.appendChild(opt);
    });

  } catch (err) {
    console.error("[app.js] Could not load indicators:", err);
    categorySelect.innerHTML =
      '<option value="">⚠ Cannot connect — is python app.py running?</option>';
  }
}


/* ==========================================================================
   COMPARE BUTTON READINESS
   ========================================================================== */
categorySelect.addEventListener("change", checkCompareReady);

function checkCompareReady() {
  const ok = countrySelector.getSelected().length > 0 && !!categorySelect.value;
  compareBtn.disabled = !ok;
}

compareBtn.addEventListener("click", fetchAndRenderAll);


/* ==========================================================================
   FETCH + RENDER ALL INDICATORS IN CATEGORY
   ========================================================================== */
async function fetchAndRenderAll() {
  const countries  = countrySelector.getSelected();
  const catId      = categorySelect.value;
  if (!countries.length || !catId) return;

  const indicators = indicatorsByCategory[catId] || [];
  if (!indicators.length) {
    showError("No indicators found for this category.");
    return;
  }

  // Destroy existing charts
  chartInstances.forEach(chart => chart.destroy());
  chartInstances.clear();

  showState("loading");

  const { view, years } = getActiveView();

  try {
    // Build empty cards immediately so the grid is visible before data arrives
    const grid = document.getElementById("chart-grid");
    grid.innerHTML = "";
    indicators.forEach((ind, i) => grid.appendChild(buildChartCard(ind, i)));

    // Fetch all indicators in parallel
    const results = await Promise.all(
      indicators.map(ind => fetchIndicator(countries, ind, view, years))
    );

    // Populate each card with its data
    let anyData = false;
    results.forEach((result, i) => {
      const ind  = indicators[i];
      const card = grid.querySelector(`[data-indicator="${ind.id}"]`);
      if (!card) return;

      if (result.ok) {
        anyData = true;
        populateCard(card, result.api, view, years);
      } else {
        showCardError(card, result.error);
      }
    });

    showState("results");

    if (!anyData) {
      showError("No data found for this combination. Try a different indicator or country selection.");
    }

  } catch (err) {
    console.error("[app.js] Unexpected error:", err);
    showError("An unexpected error occurred. Check the console for details.");
  }
}

async function fetchIndicator(countries, indicator, view, years) {
  try {
    const params = new URLSearchParams({
      countries: countries.join(","),
      indicator: indicator.id,
      view,
      years: years.toString(),
    });
    const res = await fetch(`/api/data?${params}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      return { ok: false, error: err.error || `HTTP ${res.status}` };
    }
    return { ok: true, api: await res.json() };
  } catch (err) {
    return { ok: false, error: err.message };
  }
}


/* ==========================================================================
   CHART CARD BUILDER
   ========================================================================== */
function buildChartCard(indicator, index = 0) {
  const card = document.createElement("div");
  card.className = "chart-card";
  card.dataset.indicator = indicator.id;
  card.style.animationDelay = `${index * 75}ms`;

  const sourceLabels = { world_bank: "World Bank", fred: "FRED", oecd: "OECD" };
  const sourceLabel  = sourceLabels[indicator.source] || indicator.source;

  card.innerHTML = `
    <div class="card-header">
      <div>
        <h3 class="card-title">${indicator.name}</h3>
        <p class="card-subtitle">
          <span class="card-source">${sourceLabel}</span>
          <span class="card-note" hidden></span>
        </p>
      </div>
    </div>

    <div class="card-chart-wrap">
      <canvas class="card-canvas"></canvas>
    </div>

    ${indicator.explainer ? `
    <details class="card-explainer">
      <summary class="card-explainer-toggle">What is this?</summary>
      <div class="card-explainer-body">${indicator.explainer}</div>
    </details>` : ""}

    <div class="card-table-wrap">
      <table class="card-table">
        <thead class="card-table-head"></thead>
        <tbody class="card-table-body"></tbody>
      </table>
    </div>`;

  return card;
}

function populateCard(card, api, view, years) {
  const { indicator, data } = api;

  const canvas = card.querySelector(".card-canvas");
  const chart  = renderChartOnCanvas(canvas, data, view, indicator);
  chartInstances.set(indicator.id, chart);

  renderCardTable(card, data, indicator, view);
  maybeShowCardNote(card, data, view, years);
}

function showCardError(card, message) {
  const wrap = card.querySelector(".card-chart-wrap");
  if (wrap) wrap.innerHTML = `<p class="card-error-msg">⚠ ${message}</p>`;
}


/* ==========================================================================
   DATA AVAILABILITY NOTE (per card)
   ========================================================================== */
function maybeShowCardNote(card, data, view, years) {
  if (view === "snapshot") return;

  const DATA_END_YEAR  = 2024;
  const requestedStart = DATA_END_YEAR - years + 1;

  const allYears = Object.values(data).flatMap(d => (d.data || []).map(p => p.year));
  if (!allYears.length) return;

  const earliestFound = Math.min(...allYears);
  if (earliestFound > requestedStart + 2) {
    const noteEl = card.querySelector(".card-note");
    if (noteEl) {
      noteEl.textContent = `Data from ${earliestFound}`;
      noteEl.removeAttribute("hidden");
    }
  }
}


/* ==========================================================================
   START
   ========================================================================== */
init();
