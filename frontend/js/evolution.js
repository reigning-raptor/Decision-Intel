import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

// Baseline timestamp mappings for pre-seeded version releases
const baselineDates = {
  "v1.0.0": "June 23, 2026 18:00:00",
  "v1.0.1": "June 23, 2026 19:40:00",
  "v1.1.0": "June 23, 2026 22:30:00"
};

/**
 * Utility to get release timestamp dynamically.
 */
function getVersionTimestamp(update) {
  if (update && update.created_at) {
    try {
      const d = new Date(update.created_at);
      if (!isNaN(d.getTime())) {
        return d.toLocaleString();
      }
    } catch (e) {
      console.warn("Failed to parse update.created_at:", e);
    }
  }
  const version = update ? update.version : "";
  if (baselineDates[version]) {
    return baselineDates[version];
  }
  // Return current time for dynamic version bumps
  return new Date().toLocaleString();
}

/**
 * Shared utility to update the Global Intelligence Summary Header on Phase 4 views.
 */
function updateGlobalIntelHeader(dashboardData, playbookEntries, hypothesesList) {
  const totalTrades = dashboardData ? dashboardData.total_trades : 0;
  const totalSetups = dashboardData ? dashboardData.total_setups : 0;
  const verifiedSetups = dashboardData ? dashboardData.verified_setups : 0;
  const totalHyp = hypothesesList ? hypothesesList.length : (dashboardData ? dashboardData.hypotheses_count : 0);
  const verifiedHyp = hypothesesList ? hypothesesList.filter(h => h.status === "Verified").length : 0;
  const currentVersion = dashboardData ? dashboardData.current_version : "v1.0.0";

  // Calculate average expectancy across active setups
  const activeSetups = playbookEntries ? playbookEntries.filter(e => e.metrics && e.metrics.occurrence_count > 0) : [];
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
 * Render Evolution timeline logs and Version growth metrics.
 */
function renderEvolutionLogs(evolution, playbook) {
  const listContainer = document.getElementById("timeline-nodes-list");
  const emptyState = document.getElementById("evolution-empty-state");
  const container = document.getElementById("evolution-timeline-container");

  if (!listContainer) return;

  if (!evolution || evolution.length === 0) {
    emptyState.style.display = "flex";
    container.style.display = "none";
    return;
  }

  emptyState.style.display = "none";
  container.style.display = "block";
  listContainer.innerHTML = "";

  // 1. Calculate Version Growth Metrics
  const totalReleases = evolution.length;
  
  // Setup promotions (changes containing "promoted" or "promotion" or "status updated")
  const promotionsCount = evolution.reduce((count, update) => {
    return count + update.changes.filter(change => 
      change.toLowerCase().includes("promoted") || 
      change.toLowerCase().includes("status") ||
      change.toLowerCase().includes("promotion")
    ).length;
  }, 0);

  // New patterns added
  const additionsCount = evolution.reduce((count, update) => {
    return count + update.changes.filter(change => 
      change.toLowerCase().includes("added") || 
      change.toLowerCase().includes("new pattern") ||
      change.toLowerCase().includes("initial")
    ).length;
  }, 0);

  // Verified patterns currently in the knowledge base
  const verifiedCount = playbook.filter(e => e.status === "Verified").length;

  document.getElementById("evo-metric-releases").textContent = totalReleases;
  document.getElementById("evo-metric-promotions").textContent = promotionsCount;
  document.getElementById("evo-metric-additions").textContent = additionsCount;
  document.getElementById("evo-metric-verified").textContent = verifiedCount;

  // 2. Render chronological nodes (latest on top)
  const reversedLogs = [...evolution].reverse();
  
  reversedLogs.forEach(update => {
    const node = document.createElement("div");
    node.className = "timeline-node";
    
    const timestamp = getVersionTimestamp(update);
    const changesList = update.changes.map(ch => `<li>${ch}</li>`).join("");
    
    // Rationale release title
    let releaseTitle = "Changelog Knowledge Update";
    if (update.version === "v1.0.0") releaseTitle = "Initial baseline Version Release";
    else if (update.changes.some(c => c.toLowerCase().includes("promoted"))) releaseTitle = "Ruleset Promotion Version Bump";

    node.innerHTML = `
      <div class="timeline-marker"></div>
      <div class="timeline-node-header">
        <div class="timeline-node-left">
          <span class="timeline-version-tag">${update.version}</span>
          <span class="timeline-title-txt">${releaseTitle}</span>
        </div>
        <span class="timeline-date">${timestamp}</span>
      </div>
      <div class="timeline-node-body">
        <ul class="timeline-changes-list">${changesList}</ul>
        <div class="timeline-rationale-box">
          <strong>Evolution Rationale:</strong> ${update.rationale}
        </div>
        <div class="timeline-evidence-box">
          <strong>Supporting Evidence:</strong> ${update.supporting_evidence}
        </div>
      </div>
    `;

    listContainer.appendChild(node);
  });
}

/**
 * Mount Controller hook.
 */
async function loadEvolutionView() {
  appState.setLoading("evolution", true);

  try {
    // Concurrent fetch
    const [evolution, playbook, dashboard, hypotheses] = await Promise.all([
      api.fetchEvolution(),
      api.fetchPlaybook(),
      api.fetchDashboard(),
      api.fetchHypotheses()
    ]);

    appState.set("evolution", evolution);
    appState.set("playbook", playbook);
    appState.set("dashboardData", dashboard);
    appState.set("hypotheses", hypotheses);

    // Sync global header
    updateGlobalIntelHeader(dashboard, playbook, hypotheses);

    // Render evolution log
    renderEvolutionLogs(evolution, playbook);

  } catch (error) {
    console.error("Evolution view failed to load:", error);
  } finally {
    appState.setLoading("evolution", false);
  }
}

// Binds route callbacks on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("evolution", loadEvolutionView);
});
