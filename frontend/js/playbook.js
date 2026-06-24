import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

// Page state variables
let playbookEntries = [];
let dashboardData = null;
let hypothesesList = [];

let currentSearch = "";
let currentStatus = "all";
let currentConf = "all";
let isInitialized = false;

/**
 * Shared utility to update the Global Intelligence Summary Header on Phase 4 views.
 */
function updateGlobalIntelHeader() {
  const totalTrades = dashboardData ? dashboardData.total_trades : 0;
  const totalSetups = dashboardData ? dashboardData.total_setups : 0;
  const verifiedSetups = dashboardData ? dashboardData.verified_setups : 0;
  const totalHyp = hypothesesList ? hypothesesList.length : (dashboardData ? dashboardData.hypotheses_count : 0);
  const verifiedHyp = hypothesesList ? hypothesesList.filter(h => h.status === "Verified").length : 0;
  const currentVersion = dashboardData ? dashboardData.current_version : "v1.0.0";

  // Calculate average expectancy across active setups
  const activeSetups = playbookEntries.filter(e => e.metrics && e.metrics.occurrence_count > 0);
  let avgExpectancy = "N/A";
  if (activeSetups.length > 0) {
    const expectancySum = activeSetups.reduce((sum, e) => sum + e.metrics.expectancy, 0);
    avgExpectancy = `${(expectancySum / activeSetups.length).toFixed(2)}R`;
  }

  // Update DOM selectors
  document.querySelectorAll(".intel-stat-value.total-trades").forEach(el => el.textContent = totalTrades);
  document.querySelectorAll(".intel-stat-value.total-setups").forEach(el => el.textContent = totalSetups);
  document.querySelectorAll(".intel-stat-value.verified-setups").forEach(el => el.textContent = verifiedSetups);
  document.querySelectorAll(".intel-stat-value.total-hypotheses").forEach(el => el.textContent = totalHyp);
  document.querySelectorAll(".intel-stat-value.verified-hypotheses").forEach(el => el.textContent = verifiedHyp);
  document.querySelectorAll(".intel-stat-value.current-version").forEach(el => el.textContent = currentVersion);
  document.querySelectorAll(".intel-stat-value.avg-expectancy").forEach(el => el.textContent = avgExpectancy);
}

/**
 * Renders the filtered knowledge base pattern cards.
 */
function renderFilteredPlaybook() {
  const listContainer = document.getElementById("playbook-list");
  const emptyState = document.getElementById("playbook-empty-state");

  if (!listContainer) return;

  // Filter knowledge base entries
  const filtered = playbookEntries.filter(entry => {
    // 1. Text Search Filter
    const searchLower = currentSearch.toLowerCase();
    const matchesSearch = 
      entry.setup_name.toLowerCase().includes(searchLower) ||
      entry.description.toLowerCase().includes(searchLower);

    // 2. Status Filter
    const matchesStatus = 
      currentStatus === "all" ||
      entry.status.toLowerCase() === currentStatus;

    // 3. Confidence Filter
    const matchesConf = 
      currentConf === "all" ||
      (entry.metrics && entry.metrics.confidence_level.toLowerCase() === currentConf);

    return matchesSearch && matchesStatus && matchesConf;
  });

  // Render logic
  listContainer.innerHTML = "";

  if (filtered.length === 0) {
    emptyState.style.display = "flex";
    listContainer.style.display = "none";
    return;
  }

  emptyState.style.display = "none";
  listContainer.style.display = "flex";

  filtered.forEach(entry => {
    const card = document.createElement("div");
    const statusClass = entry.status.toLowerCase();
    const confClass = entry.metrics.confidence_level.toLowerCase().replace(" ", "-");
    
    card.className = `playbook-setup-card ${statusClass} playbook-card-collapsed`;
    
    // Formatting variables
    const winRate = entry.metrics ? `${Math.round(entry.metrics.win_rate * 100)}%` : "--";
    const expectancy = entry.metrics ? `${entry.metrics.expectancy.toFixed(2)}R` : "--";
    const confidenceLevel = entry.metrics ? entry.metrics.confidence_level : "Low";

    // Rules markup lists
    const marketCond = entry.market_conditions.map(rule => `<li>${rule}</li>`).join("");
    const entryRules = entry.entry_rules.map(rule => `<li>${rule}</li>`).join("");
    const exitRules = entry.exit_rules.map(rule => `<li>${rule}</li>`).join("");
    const riskRules = entry.risk_management_rules.map(rule => `<li>${rule}</li>`).join("");
    
    // Trade evidence tags markup
    const examples = entry.examples && entry.examples.length > 0 ? 
      entry.examples.map(ex => `<span class="example-tag">${ex}</span>`).join("") :
      `<span style="font-size: 0.8rem; color: var(--text-muted);">No evidence logged yet.</span>`;

    card.innerHTML = `
      <div class="playbook-card-header">
        <div class="playbook-card-left">
          <span class="playbook-setup-title">${entry.setup_name}</span>
          <span class="badge-status ${statusClass}">${entry.status}</span>
          <span class="badge-conf ${confClass}">${confidenceLevel} Confidence</span>
        </div>
        <div class="playbook-card-right">
          <div class="playbook-quick-metrics">
            <div class="quick-metric">
              <span class="quick-label">Occurrences</span>
              <span class="quick-val">${entry.metrics.occurrence_count}</span>
            </div>
            <div class="quick-metric">
              <span class="quick-label">Win Rate</span>
              <span class="quick-val">${winRate}</span>
            </div>
            <div class="quick-metric">
              <span class="quick-label">Expectancy</span>
              <span class="quick-val green">${expectancy}</span>
            </div>
          </div>
          <svg class="arrow-toggle" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>
        </div>
      </div>
      <div class="playbook-card-body">
        <div style="font-size: 0.9rem; color: var(--text-secondary); line-height: 1.5; margin-bottom: 8px;">
          <strong>Description:</strong> ${entry.description}
        </div>
        <div class="playbook-details-grid">
          <div class="detail-col">
            <span class="form-label" style="font-weight: var(--weight-bold); border-bottom: 1px solid rgba(255, 255, 255, 0.05); padding-bottom: 4px; display: block;">Target Environments</span>
            <ul class="rules-list">${marketCond || "<li>No specific conditions configured</li>"}</ul>
          </div>
          <div class="detail-col">
            <span class="form-label" style="font-weight: var(--weight-bold); border-bottom: 1px solid rgba(255, 255, 255, 0.05); padding-bottom: 4px; display: block;">Initiation Rules</span>
            <ul class="rules-list">${entryRules || "<li>No specific entry rules configured</li>"}</ul>
          </div>
          <div class="detail-col">
            <span class="form-label" style="font-weight: var(--weight-bold); border-bottom: 1px solid rgba(255, 255, 255, 0.05); padding-bottom: 4px; display: block;">Termination Rules</span>
            <ul class="rules-list">${exitRules || "<li>No specific exit rules configured</li>"}</ul>
          </div>
          <div class="detail-col">
            <span class="form-label" style="font-weight: var(--weight-bold); border-bottom: 1px solid rgba(255, 255, 255, 0.05); padding-bottom: 4px; display: block;">Risk Controls</span>
            <ul class="rules-list">${riskRules || "<li>No specific risk rules configured</li>"}</ul>
          </div>
        </div>
        <div class="examples-row">
          <span class="form-label" style="margin-bottom: 0;">Historical Evidence:</span>
          <div style="display: flex; gap: 8px; flex-wrap: wrap;">${examples}</div>
        </div>
      </div>
    `;

    // Collapsible click event
    const header = card.querySelector(".playbook-card-header");
    header.addEventListener("click", () => {
      card.classList.toggle("playbook-card-collapsed");
    });

    listContainer.appendChild(card);
  });
}

/**
 * Initializes filter inputs and buttons once.
 */
function initFilterBindings() {
  if (isInitialized) return;

  const searchInput = document.getElementById("playbook-search");
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      currentSearch = e.target.value;
      renderFilteredPlaybook();
    });
  }

  // Status Filter Buttons
  const statusButtons = document.querySelectorAll("#playbook-status-filters .btn-filter");
  statusButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      statusButtons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentStatus = btn.getAttribute("data-status");
      renderFilteredPlaybook();
    });
  });

  // Confidence Filter Buttons
  const confButtons = document.querySelectorAll("#playbook-conf-filters .btn-filter");
  confButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      confButtons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentConf = btn.getAttribute("data-conf");
      renderFilteredPlaybook();
    });
  });

  isInitialized = true;
}

/**
 * Mount Controller hook triggered by SPA router.
 */
async function loadPlaybookView() {
  const skeleton = document.getElementById("playbook-skeleton");
  const listContainer = document.getElementById("playbook-list");
  const emptyState = document.getElementById("playbook-empty-state");

  // Show loading skeletal state
  if (skeleton) skeleton.style.display = "block";
  if (listContainer) listContainer.style.display = "none";
  if (emptyState) emptyState.style.display = "none";

  appState.setLoading("playbook", true);

  try {
    // 1. Fetch details
    const [playbook, dashboard, hypotheses] = await Promise.all([
      api.fetchPlaybook(),
      api.fetchDashboard(),
      api.fetchHypotheses()
    ]);

    // 2. Cache in central state
    playbookEntries = playbook;
    dashboardData = dashboard;
    hypothesesList = hypotheses;

    appState.set("playbook", playbook);
    appState.set("dashboardData", dashboard);
    appState.set("hypotheses", hypotheses);
    appState.set("errorMessage", null);

    // 3. Update global header stats
    updateGlobalIntelHeader();

    // 4. Bind filters and render cards
    initFilterBindings();
    renderFilteredPlaybook();

  } catch (error) {
    console.error("Knowledge base view failed to load data:", error);
  } finally {
    if (skeleton) skeleton.style.display = "none";
    appState.setLoading("playbook", false);
  }
}

// Binds route callbacks on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("playbook", loadPlaybookView);
});
