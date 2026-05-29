/**
 * charts.js — PolitEconomics
 *
 * Chart.js rendering for snapshot (horizontal bar) and trend (line) views.
 * Colors come from COUNTRY_COLOR_MAP in ui.js (loaded first).
 * All palette values are tuned for the dark-navy page background.
 *
 * Public API:
 *   renderChartOnCanvas(canvas, apiData, view, indicator) → Chart instance
 *   renderCardTable(card, apiData, indicator, view)
 */

/* Dark-theme chart palette constants */
const GRID_COLOR   = "rgba(255,255,255,0.06)";
const BORDER_COLOR = "rgba(255,255,255,0.08)";
const TICK_COLOR   = "#94A3B8";
const LABEL_COLOR  = "#CBD5E1";   // country name labels (snapshot y-axis, legend)


/* ==========================================================================
   MAIN ENTRY POINT
   ========================================================================== */
function renderChartOnCanvas(canvas, apiData, view, indicator) {
  const countryCount = Object.keys(apiData).length;

  if (view === "snapshot") {
    canvas.parentElement.style.height = Math.max(200, countryCount * 46 + 52) + "px";
    return _renderSnapshotChart(canvas, apiData, indicator);
  } else {
    canvas.parentElement.style.height = "320px";
    return _renderTrendChart(canvas, apiData, indicator);
  }
}


/* ==========================================================================
   SNAPSHOT — horizontal bar chart
   ========================================================================== */
function _renderSnapshotChart(canvas, data, indicator) {
  const countries = Object.entries(data)
    .filter(([, d]) => d.latest_value !== null)
    .sort((a, b) => b[1].latest_value - a[1].latest_value);

  const labels = countries.map(([, d]) => d.name);
  const values = countries.map(([, d]) => d.latest_value);
  const colors = countries.map(([code]) => getCountryColor(code));

  return new Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        data:                 values,
        backgroundColor:      colors,
        hoverBackgroundColor: colors.map(c => c + "CC"),
        borderWidth:          0,
        borderRadius:         4,
      }],
    },
    options: {
      indexAxis:           "y",
      responsive:          true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => "  " + formatValue(ctx.raw, indicator.format, indicator.unit),
          },
          backgroundColor: "#050B18",
          titleColor:      LABEL_COLOR,
          bodyColor:       LABEL_COLOR,
          titleFont: { size: 13, weight: "700", family: "'Inter', sans-serif" },
          bodyFont:  { size: 12, family: "'Inter', sans-serif" },
          padding:   12,
          cornerRadius: 8,
          borderColor: BORDER_COLOR,
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          grid:   { color: GRID_COLOR },
          ticks:  { color: TICK_COLOR, font: { size: 11 }, callback: v => formatAxisValue(v, indicator.format) },
          border: { color: BORDER_COLOR },
        },
        y: {
          grid:   { display: false },
          ticks:  { color: LABEL_COLOR, font: { size: 12, weight: "600" } },
          border: { color: BORDER_COLOR },
        },
      },
      animation: { duration: 420, easing: "easeOutQuart" },
    },
  });
}


/* ==========================================================================
   TREND — line chart
   ========================================================================== */
function _renderTrendChart(canvas, data, indicator) {
  const allYears = new Set();
  Object.values(data).forEach(d => (d.data || []).forEach(p => allYears.add(p.year)));
  const years = Array.from(allYears).sort((a, b) => a - b);

  const sorted = Object.entries(data).sort((a, b) => a[1].name.localeCompare(b[1].name));

  const datasets = sorted.map(([code, d]) => {
    const color = getCountryColor(code);
    const yMap  = {};
    (d.data || []).forEach(p => { yMap[p.year] = p.value; });

    return {
      label:                d.name,
      data:                 years.map(y => yMap[y] ?? null),
      borderColor:          color,
      backgroundColor:      color + "18",
      borderWidth:          2.5,
      pointRadius:          3,
      pointHoverRadius:     7,
      pointBackgroundColor: color,
      pointBorderColor:     "#0C1526",
      pointBorderWidth:     2,
      tension:              0.3,
      spanGaps:             true,
    };
  });

  return new Chart(canvas, {
    type: "line",
    data: { labels: years, datasets },
    options: {
      responsive:          true,
      maintainAspectRatio: false,
      interaction:         { mode: "index", intersect: false },
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            usePointStyle: true,
            pointStyle:    "circle",
            padding:       18,
            font:          { size: 12, weight: "500" },
            color:         LABEL_COLOR,
          },
        },
        tooltip: {
          callbacks: {
            label: ctx => {
              if (ctx.raw === null) return null;
              return `  ${ctx.dataset.label}: ${formatValue(ctx.raw, indicator.format, indicator.unit)}`;
            },
          },
          filter:          item => item.raw !== null,
          backgroundColor: "#050B18",
          titleColor:      LABEL_COLOR,
          bodyColor:       LABEL_COLOR,
          titleFont: { size: 13, weight: "700" },
          bodyFont:  { size: 12 },
          padding:   12,
          cornerRadius: 8,
          borderColor: BORDER_COLOR,
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          grid:   { color: GRID_COLOR },
          ticks:  { color: TICK_COLOR, font: { size: 11 } },
          border: { color: BORDER_COLOR },
        },
        y: {
          grid:   { color: GRID_COLOR },
          ticks:  { color: TICK_COLOR, font: { size: 11 }, callback: v => formatAxisValue(v, indicator.format) },
          border: { color: BORDER_COLOR },
        },
      },
      animation: { duration: 480, easing: "easeOutQuart" },
    },
  });
}


/* ==========================================================================
   TABLE RENDERING — writes into a card's own <thead> and <tbody>
   ========================================================================== */
function renderCardTable(card, apiData, indicator, view) {
  const thead = card.querySelector(".card-table-head");
  const tbody = card.querySelector(".card-table-body");
  if (!thead || !tbody) return;

  if (view === "snapshot") {
    _renderSnapshotTable(thead, tbody, apiData, indicator);
  } else {
    _renderTrendTable(thead, tbody, apiData, indicator);
  }
}

function _renderSnapshotTable(thead, tbody, data, indicator) {
  thead.innerHTML = `<tr>
    <th>Country</th>
    <th class="num-col">${indicator.unit || "Value"}</th>
    <th class="num-col">Year</th>
  </tr>`;

  const rows = Object.entries(data)
    .filter(([, d]) => d.latest_value !== null)
    .sort((a, b) => b[1].latest_value - a[1].latest_value);

  tbody.innerHTML = "";
  rows.forEach(([code, d]) => {
    const color = getCountryColor(code);
    const tr    = document.createElement("tr");
    tr.innerHTML = `
      <td class="country-cell">
        <span class="color-dot" style="background:${color}"></span>${d.name}
      </td>
      <td class="num-col">${formatValue(d.latest_value, indicator.format, indicator.unit)}</td>
      <td class="num-col">${d.latest_year ?? "—"}</td>`;
    tbody.appendChild(tr);
  });
}

function _renderTrendTable(thead, tbody, data, indicator) {
  const allYears = new Set();
  Object.values(data).forEach(d => (d.data || []).forEach(p => allYears.add(p.year)));
  const years = Array.from(allYears).sort((a, b) => a - b);

  thead.innerHTML = `<tr>
    <th>Country</th>
    ${years.map(y => `<th class="num-col">${y}</th>`).join("")}
  </tr>`;

  tbody.innerHTML = "";
  Object.entries(data)
    .sort((a, b) => a[1].name.localeCompare(b[1].name))
    .forEach(([code, d]) => {
      const color = getCountryColor(code);
      const yMap  = {};
      (d.data || []).forEach(p => { yMap[p.year] = p.value; });

      const cells = years.map(y =>
        yMap[y] !== undefined
          ? `<td class="num-col">${formatValue(yMap[y], indicator.format, indicator.unit)}</td>`
          : `<td class="num-col num-col--missing">—</td>`
      ).join("");

      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="country-cell">
          <span class="color-dot" style="background:${color}"></span>${d.name}
        </td>${cells}`;
      tbody.appendChild(tr);
    });
}
