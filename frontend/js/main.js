let lastResults = [];
let lastQuery = {};

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`tab-${tab.dataset.tab}`).classList.add("active");
  });
});

const toleranceSlider = document.getElementById("tolerance-slider");
const toleranceValue = document.getElementById("tolerance-value");
toleranceSlider.addEventListener("input", () => {
  toleranceValue.textContent = parseFloat(toleranceSlider.value).toFixed(1);
});

function addRow(containerId, className) {
  const container = document.getElementById(containerId);
  const row = document.createElement("div");
  row.className = className;
  row.innerHTML = `
    <input type="number" class="${className.includes("peak") ? "peak-mass" : "frag-mass"}" step="0.1" placeholder="Mass (Da)">
    <input type="number" class="${className.includes("peak") ? "peak-intensity" : "frag-intensity"}" step="0.1" placeholder="Intensity" value="100">
    <button type="button" class="${className.includes("peak") ? "remove-row" : "remove-frag"}" aria-label="Remove">&times;</button>
  `;
  container.appendChild(row);
  row.querySelector("button").addEventListener("click", () => row.remove());
}

document.getElementById("add-peak-row").addEventListener("click", () => addRow("peak-rows", "peak-row"));
document.getElementById("add-fragment-row").addEventListener("click", () => addRow("fragment-rows", "fragment-row"));
document.querySelectorAll(".remove-row, .remove-frag").forEach((btn) => {
  btn.addEventListener("click", () => btn.closest(".peak-row, .fragment-row").remove());
});

function getOrganisms() {
  return [...document.querySelectorAll(".organism:checked")].map((el) => parseInt(el.value, 10));
}

function collectPeaks(selector) {
  const rows = document.querySelectorAll(selector);
  const peaks = [];
  rows.forEach((row) => {
    const mass = parseFloat(row.querySelector('[class*="mass"]')?.value);
    const intensity = parseFloat(row.querySelector('[class*="intensity"]')?.value) || 100;
    if (!Number.isNaN(mass)) {
      peaks.push({ mass, intensity });
    }
  });
  return peaks;
}

function showError(msg) {
  const el = document.getElementById("error-message");
  el.textContent = msg;
  el.classList.remove("hidden");
}

function hideError() {
  document.getElementById("error-message").classList.add("hidden");
}

function showWarnings(warnings) {
  const el = document.getElementById("warning-message");
  if (warnings && warnings.length) {
    el.textContent = warnings.join(" ");
    el.classList.remove("hidden");
  } else {
    el.classList.add("hidden");
  }
}

function renderResults(data) {
  lastResults = data.results || [];
  lastQuery = data.query || {};
  const section = document.getElementById("results-section");
  const list = document.getElementById("results-list");
  const summary = document.getElementById("results-summary");

  if (!lastResults.length) {
    section.classList.remove("hidden");
    summary.textContent = data.message || "No results found.";
    list.innerHTML = "";
    return;
  }

  section.classList.remove("hidden");
  summary.textContent = `${lastResults.length} result(s) found, ranked by match score (${data.search_time_ms} ms, mode: ${data.mode || "unknown"})`;

  list.innerHTML = lastResults.map((r) => {
    const badges = [
      `<span class="badge ${r.confidence}">${r.confidence} confidence</span>`,
      r.confirmed_in_propolis ? '<span class="badge confirmed">Confirmed in propolis</span>' : "",
    ].join("");
    return `
      <article class="result-card">
        <h3>#${r.rank} ${escapeHtml(r.name)}</h3>
        <div class="badges">${badges}</div>
        <div class="meta">
          <span><strong>Type:</strong> ${escapeHtml(r.type)}</span>
          <span><strong>Organism:</strong> ${escapeHtml(r.organism || "—")}</span>
          <span><strong>Mass:</strong> ${r.mass_da?.toFixed?.(2) ?? r.mass_da} Da</span>
          <span><strong>Match score:</strong> ${r.fragment_score?.toFixed?.(1) ?? r.fragment_score}%</span>
          <span><strong>Database:</strong> ${escapeHtml(r.database)} (${escapeHtml(r.accession)})</span>
          ${r.function ? `<span><strong>Function:</strong> ${escapeHtml(r.function)}</span>` : ""}
        </div>
      </article>
    `;
  }).join("");
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

async function runSearch() {
  hideError();
  showWarnings([]);
  const btn = document.getElementById("search-btn");
  btn.disabled = true;
  btn.textContent = "Searching…";

  const activeTab = document.querySelector(".tab.active").dataset.tab;
  const tolerance = parseFloat(toleranceSlider.value);
  const organisms = getOrganisms();
  const searchProteins = document.getElementById("search-proteins").checked;
  const searchCompounds = document.getElementById("search-compounds").checked;
  const manualFragments = collectPeaks(".fragment-row");

  try {
    if (activeTab === "spectrum") {
      const fileInput = document.getElementById("spectrum-file");
      if (!fileInput.files.length) {
        showError("Please select a spectrum file.");
        return;
      }
      const formData = new FormData();
      formData.append("file", fileInput.files[0]);
      formData.append("tolerance", tolerance);
      organisms.forEach((o) => formData.append("organisms", o));
      formData.append("search_proteins", searchProteins);
      formData.append("search_compounds", searchCompounds);
      formData.append("input_mode", "spectrum");
      if (manualFragments.length) {
        formData.append("fragments", JSON.stringify(manualFragments));
      }
      const response = await fetch("/api/search/spectrum", { method: "POST", body: formData });
      const data = await response.json();
      if (data.error && !data.results?.length) showError(data.error);
      showWarnings(data.warnings);
      renderResults(data);
    } else {
      let mass = null;
      let fragments = [];

      if (activeTab === "mass") {
        mass = parseFloat(document.getElementById("mass-input").value);
        if (Number.isNaN(mass)) {
          showError("Please enter a valid mass.");
          return;
        }
        fragments = manualFragments;
      } else {
        fragments = collectPeaks(".peak-row");
        if (fragments.length < 2) {
          showError("PMF search requires at least 2 peptide masses.");
          return;
        }
        const parentMass = parseFloat(document.getElementById("pmf-parent-mass").value);
        mass = Number.isNaN(parentMass) ? null : parentMass;
      }

      const payload = {
        mass,
        tolerance,
        organisms,
        search_proteins: searchProteins,
        search_compounds: searchCompounds,
        fragments: fragments.length ? fragments : undefined,
        input_mode: activeTab,
      };

      const response = await fetch("/api/search/mass", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (data.error && !data.results?.length) showError(data.error);
      showWarnings(data.warnings);
      renderResults(data);
    }
  } catch (err) {
    showError("Search failed. Check your connection and try again.");
  } finally {
    btn.disabled = false;
    btn.textContent = "Search";
  }
}

document.getElementById("search-btn").addEventListener("click", runSearch);

document.getElementById("export-csv").addEventListener("click", async () => {
  if (!lastResults.length) return;
  const response = await fetch("/api/export/csv", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ results: lastResults, query: lastQuery }),
  });
  if (!response.ok) return;
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "propolis_search.csv";
  a.click();
  URL.revokeObjectURL(url);
});
