/**
 * ui.js — PolitEconomics
 *
 * - CountrySelector: tag-input with chips + searchable dropdown
 * - Navbar: frosted-glass scroll effect
 * - Scroll reveal: Intersection Observer for .reveal elements
 * - showState() / showError()
 * - getActiveView()
 * - formatValue() / formatAxisValue()
 */


/* ==========================================================================
   FIXED COUNTRY → COLOR MAP
   One stable color per ISO code so Germany is always green across all cards.
   ========================================================================== */
const COUNTRY_COLOR_MAP = {
  US: "#2563EB",  // bold blue
  CN: "#DC2626",  // vivid red
  DE: "#16A34A",  // rich green
  JP: "#D97706",  // warm amber
  IN: "#7C3AED",  // deep violet
  GB: "#0891B2",  // bright cyan
  FR: "#DB2777",  // hot pink
  IT: "#EA580C",  // strong orange
  BR: "#65A30D",  // lime green
  CA: "#0D9488",  // teal
};

const FALLBACK_COLORS = [
  "#2563EB","#DC2626","#16A34A","#D97706","#7C3AED",
  "#0891B2","#DB2777","#EA580C","#65A30D","#0D9488",
];
let _fallbackIdx = 0;

function getCountryColor(code) {
  if (!COUNTRY_COLOR_MAP[code]) {
    COUNTRY_COLOR_MAP[code] = FALLBACK_COLORS[_fallbackIdx++ % FALLBACK_COLORS.length];
  }
  return COUNTRY_COLOR_MAP[code];
}

window.COUNTRY_COLOR_MAP = COUNTRY_COLOR_MAP;
window.getCountryColor   = getCountryColor;


/* ==========================================================================
   NAVBAR — frosted-glass scroll effect
   ========================================================================== */
(function initNavbar() {
  const navbar = document.getElementById("navbar");
  if (!navbar) return;

  function onScroll() {
    navbar.classList.toggle("scrolled", window.scrollY > 48);
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll(); // run once on load
})();


/* ==========================================================================
   SCROLL REVEAL — Intersection Observer
   ========================================================================== */
(function initScrollReveal() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add("revealed");
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1, rootMargin: "0px 0px -60px 0px" });

  document.querySelectorAll(".reveal").forEach(el => observer.observe(el));
})();


/* ==========================================================================
   COUNTRY SELECTOR — tag-input with searchable dropdown
   ========================================================================== */
class CountrySelector {
  /**
   * @param {object} opts
   * @param {string}   opts.inputId    — id of the <input> element
   * @param {string}   opts.boxId      — id of the .tag-input-box container
   * @param {string}   opts.dropdownId — id of the .country-dropdown container
   * @param {Function} opts.onChange   — called whenever selection changes
   */
  constructor({ inputId, boxId, dropdownId, onChange }) {
    this.input    = document.getElementById(inputId);
    this.box      = document.getElementById(boxId);
    this.dropdown = document.getElementById(dropdownId);
    this.onChange = onChange || (() => {});

    this._selected     = new Map(); // code → name
    this._allCountries = [];        // [{ code, name }]

    this._bindEvents();
  }

  setCountries(list) {
    this._allCountries = list;
  }

  getSelected() {
    return Array.from(this._selected.keys());
  }

  _bindEvents() {
    this.input.addEventListener("focus", () => this._showDropdown());
    this.input.addEventListener("input", () => this._showDropdown());

    document.addEventListener("click", e => {
      if (!this.box.closest(".country-selector").contains(e.target)) {
        this._hideDropdown();
      }
    });

    this.input.addEventListener("keydown", e => {
      if (e.key === "Backspace" && this.input.value === "") {
        const codes = this.getSelected();
        if (codes.length) this._remove(codes[codes.length - 1]);
      }
    });
  }

  _showDropdown() {
    const q = this.input.value.trim().toLowerCase();
    const items = this._allCountries.filter(c =>
      !this._selected.has(c.code) &&
      (q === "" || c.name.toLowerCase().includes(q) || c.code.toLowerCase().includes(q))
    );

    if (!items.length) { this._hideDropdown(); return; }

    this.dropdown.innerHTML = "";
    items.forEach(c => {
      const div = document.createElement("div");
      div.className = "c-option";
      div.dataset.code = c.code;
      div.innerHTML = `
        <span class="c-dot" style="background:${getCountryColor(c.code)}"></span>
        <span class="c-name">${c.name}</span>
        <span class="c-code">${c.code}</span>`;
      div.addEventListener("mousedown", e => {
        e.preventDefault();
        this._add(c.code, c.name);
      });
      this.dropdown.appendChild(div);
    });

    this.dropdown.removeAttribute("hidden");
  }

  _hideDropdown() {
    this.dropdown.setAttribute("hidden", "");
    this.dropdown.innerHTML = "";
  }

  _add(code, name) {
    if (this._selected.has(code)) return;
    this._selected.set(code, name);
    this.input.value = "";
    this._renderChips();
    this._hideDropdown();
    this.onChange();
  }

  _remove(code) {
    this._selected.delete(code);
    this._renderChips();
    this.onChange();
  }

  _renderChips() {
    this.box.querySelectorAll(".ctag").forEach(el => el.remove());

    this._selected.forEach((name, code) => {
      const chip = document.createElement("span");
      chip.className = "ctag";
      chip.style.background = getCountryColor(code);
      chip.innerHTML = `${name}<button class="ctag-remove" aria-label="Remove ${name}" data-code="${code}">×</button>`;
      chip.querySelector(".ctag-remove").addEventListener("click", () => this._remove(code));
      this.box.insertBefore(chip, this.input);
    });
  }
}


/* ==========================================================================
   STATE SWITCHING
   ========================================================================== */
function showState(state) {
  ["state-empty", "state-loading", "state-error", "chart-grid"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.setAttribute("hidden", "");
  });

  const targetId = state === "results" ? "chart-grid" : `state-${state}`;
  const target   = document.getElementById(targetId);
  if (target) target.removeAttribute("hidden");
}

function showError(message) {
  const el = document.getElementById("error-message");
  if (el) el.textContent = message;
  showState("error");
}


/* ==========================================================================
   VIEW TOGGLE — period pills
   ========================================================================== */
document.getElementById("view-toggle").addEventListener("click", e => {
  const pill = e.target.closest(".pill");
  if (!pill) return;
  document.querySelectorAll("#view-toggle .pill").forEach(b => b.classList.remove("pill--active"));
  pill.classList.add("pill--active");
});

function getActiveView() {
  const active = document.querySelector("#view-toggle .pill--active");
  if (!active) return { view: "snapshot", years: 0 };
  return {
    view:  active.dataset.view,
    years: parseInt(active.dataset.years, 10),
  };
}


/* ==========================================================================
   NUMBER FORMATTING
   ========================================================================== */
function formatValue(value, format, unit) {
  if (value === null || value === undefined || isNaN(value)) return "—";
  switch (format) {
    case "currency": return "$" + Math.round(value).toLocaleString("en-US");
    case "percent":  return value.toFixed(1) + "%";
    case "number":   return value.toFixed(1);
    default:         return value.toFixed(2) + (unit ? " " + unit : "");
  }
}

function formatAxisValue(value, format) {
  if (value === null || value === undefined || isNaN(value)) return "";
  switch (format) {
    case "currency":
      if (Math.abs(value) >= 1_000_000) return "$" + (value / 1_000_000).toFixed(1) + "M";
      if (Math.abs(value) >= 1_000)     return "$" + (value / 1_000).toFixed(0) + "k";
      return "$" + value.toFixed(0);
    case "percent": return value.toFixed(1) + "%";
    case "number":  return value.toFixed(1);
    default:        return value.toFixed(1);
  }
}
