import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

let hypothesesList = [];
let playbookEntries = [];
let dashboardData = null;

let currentColumnFilter = "all";
let isInitialized = false;

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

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
 * Renders hypotheses cards inside the Kanban columns.
 */
function renderKanbanColumns() {
  const colHypothesis = document.getElementById("list-hypothesis");
  const colCandidate = document.getElementById("list-candidate");
  const colVerified = document.getElementById("list-verified");
  const kanbanEmpty = document.getElementById("kanban-empty-state");

  if (!colHypothesis || !colCandidate || !colVerified) return;

  colHypothesis.innerHTML = "";
  colCandidate.innerHTML = "";
  colVerified.innerHTML = "";

  if (!hypothesesList || hypothesesList.length === 0) {
    kanbanEmpty.style.display = "flex";
    document.querySelectorAll(".kanban-column").forEach(el => el.style.display = "none");
    return;
  }

  kanbanEmpty.style.display = "none";
  
  // Restore column display based on the active mobile column filter
  toggleColumnVisibility(currentColumnFilter);

  // Group hypotheses by status
  const grouped = {
    hypothesis: [],
    candidate: [],
    verified: []
  };

  hypothesesList.forEach(item => {
    const status = item.status.toLowerCase();
    if (grouped[status]) {
      grouped[status].push(item);
    } else {
      grouped.hypothesis.push(item); // Fallback
    }
  });

  // Update badges
  document.getElementById("badge-count-hypothesis").textContent = grouped.hypothesis.length;
  document.getElementById("badge-count-candidate").textContent = grouped.candidate.length;
  document.getElementById("badge-count-verified").textContent = grouped.verified.length;

  // Render cards helper
  const createCardEl = (item) => {
    const card = document.createElement("div");
    card.className = "kanban-card";
    
    // Format timestamp
    const dateStr = item.created_at ? new Date(item.created_at).toLocaleDateString() : "2026-06-23";

    card.innerHTML = `
      <span class="kanban-card-theme">${item.theme}</span>
      <div class="kanban-card-text"><strong>Hypothesis:</strong> ${item.hypothesis_text}</div>
      <div class="kanban-card-obs">Observed: "${item.observation}"</div>
      <div class="kanban-card-footer">
        <span>Evidence Count: ${item.evidence_count}</span>
        <span>${dateStr}</span>
      </div>
    `;
    return card;
  };

  grouped.hypothesis.forEach(item => colHypothesis.appendChild(createCardEl(item)));
  grouped.candidate.forEach(item => colCandidate.appendChild(createCardEl(item)));
  grouped.verified.forEach(item => colVerified.appendChild(createCardEl(item)));
}

/**
 * Handles column visibility toggling on smaller screen/mobile filter views.
 */
function toggleColumnVisibility(filter) {
  const colHyp = document.getElementById("kanban-col-hypothesis");
  const colCand = document.getElementById("kanban-col-candidate");
  const colVer = document.getElementById("kanban-col-verified");

  if (!colHyp || !colCand || !colVer) return;

  if (filter === "all") {
    colHyp.style.display = "flex";
    colCand.style.display = "flex";
    colVer.style.display = "flex";
  } else if (filter === "hypothesis") {
    colHyp.style.display = "flex";
    colCand.style.display = "none";
    colVer.style.display = "none";
  } else if (filter === "candidate") {
    colHyp.style.display = "none";
    colCand.style.display = "flex";
    colVer.style.display = "none";
  } else if (filter === "verified") {
    colHyp.style.display = "none";
    colCand.style.display = "none";
    colVer.style.display = "flex";
  }
}

/**
 * Animate the AI Synthesis timeline steps.
 */
async function runNarrativeAnimation() {
  const timeline = document.getElementById("synthesis-timeline");
  if (!timeline) return;

  timeline.style.display = "flex";

  // Reset steps
  const steps = ["syn-step-1", "syn-step-2", "syn-step-3", "syn-step-4"];
  steps.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.className = "synthesis-step";
  });

  // Step 1: Active
  document.getElementById("syn-step-1").className = "synthesis-step active";
  await delay(600);
  document.getElementById("syn-step-1").className = "synthesis-step completed";

  // Step 2: Active
  document.getElementById("syn-step-2").className = "synthesis-step active";
  await delay(600);
  document.getElementById("syn-step-2").className = "synthesis-step completed";

  // Step 3: Active
  document.getElementById("syn-step-3").className = "synthesis-step active";
  await delay(600);
  document.getElementById("syn-step-3").className = "synthesis-step completed";

  // Step 4: Active
  document.getElementById("syn-step-4").className = "synthesis-step active";
  await delay(600);
  document.getElementById("syn-step-4").className = "synthesis-step completed";

  await delay(400);
  timeline.style.display = "none";
}

/**
 * Ingestion Form submission handler.
 */
async function handleResearchSubmit(e) {
  e.preventDefault();

  const obsInput = document.getElementById("hypothesis-observations-input");
  const submitBtn = document.getElementById("submit-hypothesis-btn");

  const observation = obsInput.value.trim();
  if (!observation) return;

  // Disable inputs
  obsInput.disabled = true;
  submitBtn.disabled = true;
  appState.set("errorMessage", null);

  try {
    // 1. Submit to API concurrently with narrative animation
    const submitPromise = api.submitHypothesis(observation);
    await runNarrativeAnimation();

    const response = await submitPromise;

    // 2. Clear input
    obsInput.value = "";

    // 3. Reload hypotheses list and re-render Kanban
    const freshHypotheses = await api.fetchHypotheses();
    hypothesesList = freshHypotheses;
    appState.set("hypotheses", freshHypotheses);

    // Sync header
    updateGlobalIntelHeader();

    // Re-render kanban
    renderKanbanColumns();

  } catch (error) {
    console.error("Failed to submit research observation:", error);
    appState.set("errorMessage", `Research Ingestion failed: ${error.message || error}`);
  } finally {
    obsInput.disabled = false;
    submitBtn.disabled = false;
  }
}

/**
 * Initializes listeners for Kanban mobile filters and submission forms.
 */
function initHypothesesBindings() {
  if (isInitialized) return;

  // Form submit binding
  const form = document.getElementById("hypothesis-ingestion-form");
  if (form) {
    form.addEventListener("submit", handleResearchSubmit);
  }

  // Kanban Mobile filters binding
  const filterButtons = document.querySelectorAll("#kanban-column-filters .btn-filter");
  filterButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      filterButtons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentColumnFilter = btn.getAttribute("data-kanban-filter");
      
      toggleColumnVisibility(currentColumnFilter);
    });
  });

  isInitialized = true;
}

/**
 * Mount Controller hook.
 */
async function loadHypothesesView() {
  appState.setLoading("hypotheses", true);

  try {
    // Concurrent fetch
    const [playbook, dashboard, hypotheses] = await Promise.all([
      api.fetchPlaybook(),
      api.fetchDashboard(),
      api.fetchHypotheses()
    ]);

    playbookEntries = playbook;
    dashboardData = dashboard;
    hypothesesList = hypotheses;

    appState.set("playbook", playbook);
    appState.set("dashboardData", dashboard);
    appState.set("hypotheses", hypotheses);

    // Sync global stats header
    updateGlobalIntelHeader();

    // Bind filters and render Columns
    initHypothesesBindings();
    renderKanbanColumns();

  } catch (error) {
    console.error("Hypotheses view failed to load:", error);
  } finally {
    appState.setLoading("hypotheses", false);
  }
}

// Binds route callbacks on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("hypotheses", loadHypothesesView);
});
