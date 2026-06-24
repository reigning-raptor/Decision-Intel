import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

let playbookEntries = [];
let dashboardData = null;
let hypothesesList = [];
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
 * Form submit handler to update threshold settings.
 */
async function handleSettingsSubmit(e) {
  e.preventDefault();

  const simMode = document.getElementById("setting-simulation-mode").value;
  const provider = document.getElementById("setting-llm-provider").value;
  const candThreshold = document.getElementById("setting-candidate-threshold").value;
  const verThreshold = document.getElementById("setting-verified-threshold").value;

  const candVal = parseInt(candThreshold, 10);
  const verVal = parseInt(verThreshold, 10);

  // Client-side validations
  if (isNaN(candVal) || candVal <= 0 || isNaN(verVal) || verVal <= 0) {
    alert("Validation Error: Occurrences thresholds must be positive integers.");
    return;
  }

  if (candVal >= verVal) {
    alert("Validation Error: Candidate threshold must be strictly less than Verified threshold.");
    return;
  }

  const saveBtn = document.getElementById("save-settings-btn");
  saveBtn.disabled = true;

  try {
    const response = await api.updateSettings({
      simulation_mode: simMode === "true",
      llm_provider: provider,
      threshold_candidate_occurrences: candVal,
      threshold_verified_occurrences: verVal
    });

    if (response && response.status === "success") {
      alert("System configurations updated successfully!");
    }
  } catch (error) {
    console.error("Failed to update system configurations:", error);
    appState.set("errorMessage", `Failed to save configurations: ${error.message || error}`);
  } finally {
    saveBtn.disabled = false;
  }
}

/**
 * Maintenance reset handler to wipe database and seed Decision Intelligence baseline data.
 */
async function handleDatabaseReset() {
  if (!confirm("Are you sure you want to reset the database? This will clear all custom logs and restore seeded baseline data.")) {
    return;
  }

  const resetBtn = document.getElementById("reset-db-btn");
  resetBtn.disabled = true;

  try {
    const response = await api.resetDatabase();
    
    if (response && response.status === "success") {
      alert("Database system reset successfully! Seeding baseline restored.");
      
      // Update central state and redirect to dashboard
      appState.set("playbook", []);
      appState.set("dashboardData", null);
      appState.set("evolution", []);
      appState.set("trades", []);
      appState.set("hypotheses", []);
      
      appState.set("currentView", "dashboard");
    }
  } catch (error) {
    console.error("Database reset failed:", error);
    alert(`Database reset failed: ${error.message || error}`);
  } finally {
    resetBtn.disabled = false;
  }
}

/**
 * Bind form submissions and button triggers once.
 */
function initSettingsBindings() {
  if (isInitialized) return;

  const form = document.getElementById("settings-form");
  if (form) {
    form.addEventListener("submit", handleSettingsSubmit);
  }

  const resetBtn = document.getElementById("reset-db-btn");
  if (resetBtn) {
    resetBtn.addEventListener("click", handleDatabaseReset);
  }

  isInitialized = true;
}

/**
 * Mount Controller hook.
 */
async function loadSettingsView() {
  appState.setLoading("settings", true);

  try {
    // Concurrent fetch config settings along with other stats for header
    const [config, playbook, dashboard, hypotheses] = await Promise.all([
      api.fetchSettings(),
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

    // Bind event triggers
    initSettingsBindings();

    // Populate configuration input fields
    document.getElementById("setting-simulation-mode").value = config.simulation_mode ? "true" : "false";
    document.getElementById("setting-llm-provider").value = config.llm_provider;
    document.getElementById("setting-candidate-threshold").value = config.threshold_candidate_occurrences;
    document.getElementById("setting-verified-threshold").value = config.threshold_verified_occurrences;

  } catch (error) {
    console.error("Failed to load configurations page:", error);
  } finally {
    appState.setLoading("settings", false);
  }
}

// Binds route callbacks on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("settings", loadSettingsView);
});
