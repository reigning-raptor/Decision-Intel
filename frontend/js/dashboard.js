import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";
import { renderDashboardCharts } from "./charts.js";

/**
 * Loads the Dashboard page view.
 * Fetches dashboard details and knowledge base lists, computes aggregate metrics,
 * and delegates chart rendering.
 */
async function loadDashboardView() {
  const skeleton = document.getElementById("dashboard-skeleton");
  const errorContainer = document.getElementById("dashboard-error-container");
  const content = document.getElementById("dashboard-content");

  // 1. Show skeleton and hide actual content/errors
  skeleton.style.display = "flex";
  errorContainer.style.display = "none";
  content.style.display = "none";
  appState.setLoading("dashboard", true);

  try {
    // 2. Fetch dashboard data and knowledge base entries concurrently
    const [dashboardData, playbookEntries] = await Promise.all([
      api.fetchDashboard(),
      api.fetchPlaybook()
    ]);

    // 3. Cache data in global state
    appState.set("dashboardData", dashboardData);
    appState.set("playbook", playbookEntries);
    appState.set("errorMessage", null); // Reset errors

    // 4. Populate Core KPIs
    document.getElementById("dashboard-total-trades").textContent = dashboardData.total_trades;
    document.getElementById("dashboard-total-setups").textContent = dashboardData.total_setups;
    document.getElementById("dashboard-verified-setups").textContent = dashboardData.verified_setups;
    document.getElementById("dashboard-candidate-setups").textContent = dashboardData.candidate_setups;
    document.getElementById("dashboard-hypotheses").textContent = dashboardData.hypotheses_count;
    document.getElementById("dashboard-version").textContent = dashboardData.current_version;

    // 5. Compute and Populate Advanced KPIs
    // Filter setups that have at least 1 trade occurrence
    const activeSetups = playbookEntries.filter(e => e.metrics && e.metrics.occurrence_count > 0);
    
    let avgWinRate = "N/A";
    let avgExpectancy = "N/A";
    let bestSetupName = "N/A";
    let largestMistakeName = "N/A";

    if (activeSetups.length > 0) {
      // Calculate average win rate
      const winRateSum = activeSetups.reduce((sum, e) => sum + e.metrics.win_rate, 0);
      avgWinRate = `${Math.round((winRateSum / activeSetups.length) * 100)}%`;

      // Calculate average expectancy
      const expectancySum = activeSetups.reduce((sum, e) => sum + e.metrics.expectancy, 0);
      avgExpectancy = `${(expectancySum / activeSetups.length).toFixed(2)}R`;

      // Find best performing setup by expectancy
      const sortedByExp = [...activeSetups].sort((a, b) => b.metrics.expectancy - a.metrics.expectancy);
      if (sortedByExp[0].metrics.expectancy > 0) {
        bestSetupName = `${sortedByExp[0].setup_name} (${sortedByExp[0].metrics.expectancy.toFixed(2)}R)`;
      }
    }

    // Find largest risk pattern (the one with the lowest/most negative expectancy)
    const mistakes = dashboardData.recurring_mistakes || [];
    if (mistakes.length > 0) {
      const sortedMistakes = [...mistakes].sort((a, b) => a.expectancy - b.expectancy);
      largestMistakeName = `${sortedMistakes[0].pattern_name} (${sortedMistakes[0].expectancy.toFixed(2)}R)`;
    }

    document.getElementById("dashboard-avg-expectancy").textContent = avgExpectancy;
    document.getElementById("dashboard-avg-winrate").textContent = avgWinRate;
    document.getElementById("dashboard-best-setup").textContent = bestSetupName;
    document.getElementById("dashboard-largest-mistake").textContent = largestMistakeName;

    // 6. Bind Charts
    renderDashboardCharts(playbookEntries);

    // 7. Render Recent Agent Activity Feed
    renderActivityFeed(dashboardData.recent_updates);

    // 8. Toggle view displays
    skeleton.style.display = "none";
    content.style.display = "block";

  } catch (error) {
    console.error("Dashboard view failed to load:", error);
    // Hide skeleton and show error retry card
    skeleton.style.display = "none";
    errorContainer.style.display = "flex";
  } finally {
    appState.setLoading("dashboard", false);
  }
}

/**
 * Formats knowledge base evolution logs into chronological feed items.
 * @param {Array} recentUpdates - List of PlaybookUpdate objects
 */
function renderActivityFeed(recentUpdates) {
  const feedList = document.getElementById("dashboard-feed-list");
  const feedEmpty = document.getElementById("dashboard-feed-empty");

  feedList.innerHTML = "";

  if (!recentUpdates || recentUpdates.length === 0) {
    feedEmpty.style.display = "flex";
    return;
  }

  feedEmpty.style.display = "none";

  // Ingest version history updates
  recentUpdates.forEach(update => {
    // Create Evolution Bump Event
    const liVersion = document.createElement("li");
    liVersion.className = "feed-item";
    liVersion.innerHTML = `
      <span class="feed-time">Knowledge Evolution Agent</span>
      <span class="feed-text">Incremented knowledge base version to <strong>${update.version}</strong>.<br><span style="font-size: 0.85rem; color: var(--text-secondary);">Rationale: ${update.rationale}</span></span>
    `;
    feedList.appendChild(liVersion);

    // Create change-specific events
    update.changes.forEach(change => {
      const liChange = document.createElement("li");
      liChange.className = "feed-item";
      
      let agentName = "Knowledge Builder Agent";
      if (change.toLowerCase().includes("promoted")) {
        agentName = "Knowledge Builder Agent";
      } else if (change.toLowerCase().includes("added")) {
        agentName = "Insight Discovery Agent";
      }

      liChange.innerHTML = `
        <span class="feed-time">${agentName}</span>
        <span class="feed-text">${change}</span>
      `;
      feedList.appendChild(liChange);
    });
  });
}

// Register initialization trigger with the SPA Router
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("dashboard", loadDashboardView);

  // Bind retry button trigger
  const retryBtn = document.getElementById("dashboard-retry-btn");
  if (retryBtn) {
    retryBtn.addEventListener("click", loadDashboardView);
  }
});
