import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

let playbookEntries = [];
let dashboardData = null;
let hypothesesList = [];

// Track which drills have been marked active during the session
const activeDrillIds = new Set();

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
 * Maps mistake names to custom practice drills.
 */
function getDrillForMistake(mistakeName, expectancy) {
  const nameLower = mistakeName.toLowerCase();
  
  if (nameLower.includes("fomo") || nameLower.includes("chase") || nameLower.includes("chaser")) {
    return {
      drillName: "Breakout Pullback Ingestion Drill",
      description: "FOMO decisions are highly unprofitable. Review 20 historical pullbacks before your next session. Set entry orders strictly based on planned levels. Wait for observations to complete before executing decisions.",
      target: "FOMO chaser entries",
      priority: "High"
    };
  }
  
  if (nameLower.includes("shorted strong") || nameLower.includes("trend breakout") || nameLower.includes("against trend")) {
    return {
      drillName: "Trend Alignment Discipline Drill",
      description: "Counter-trend decisions during strong breakouts result in severe losses. Load 20 historical logs showing strong positive trends. Commit to never executing counter-trend decisions while the strong trend remains active.",
      target: "Shorted strong positive trend breakout",
      priority: "High"
    };
  }

  // Default mapper for generic mistakes
  return {
    drillName: `Practice: ${mistakeName} Resolution`,
    description: `Review your observation logs associated with ${mistakeName}. Identify the knowledge base ruleset that was bypassed. Formulate an adjustments plan to reduce position sizing by 50% on subsequent logs of this type.`,
    target: mistakeName,
    priority: Math.abs(expectancy) >= 1.0 ? "High" : "Medium"
  };
}

/**
 * Render Continuous Improvement dashboard details.
 */
function renderPracticeDashboard() {
  const drillsList = document.getElementById("drills-cards-list");
  const freqList = document.getElementById("mistake-frequency-list");
  const banner = document.getElementById("practice-coaching-banner");
  
  const titleVal = document.getElementById("coaching-warning-title");
  const bodyVal = document.getElementById("coaching-warning-body");
  const costVal = document.getElementById("coaching-cost-display");

  const costlyName = document.getElementById("costly-mistake-name");
  const costlyExp = document.getElementById("costly-mistake-expectancy");

  if (!drillsList || !freqList) return;

  const mistakes = dashboardData ? (dashboardData.recurring_mistakes || []) : [];

  if (mistakes.length === 0) {
    // Render default coaching guidance and fallback drills so the page is never blank
    banner.className = "coaching-alert-card";
    costVal.textContent = "Cost: 0.00R expectancy";
    titleVal.textContent = "No significant execution weaknesses detected.";
    bodyVal.textContent = "Excellent work! The system has not detected recurring errors in your database logs. Maintain strict rules discipline to keep metrics positive.";

    costlyName.textContent = "None";
    costlyExp.textContent = "0.00R";

    // Seed default discipline drills
    const defaultDrills = [
      {
        drillName: "Verified Rules Ingestion Review",
        description: "Consistency is maintained through daily study. Spend 10 minutes reviewing Verified patterns in the Knowledge Base. Mentally simulate entries and exits for each ruleset before starting.",
        target: "General Discipline",
        priority: "Medium"
      },
      {
        drillName: "Position Size Limit Drill",
        description: "Maintain risk standards. Before committing capital on Momentum Continuation / Trend Reversal patterns, verify that stop loss settings correspond to the planned risk maximum.",
        target: "Risk Management",
        priority: "Medium"
      }
    ];

    drillsList.innerHTML = "";
    defaultDrills.forEach((drill, idx) => {
      drillsList.appendChild(createDrillCard(drill, `default_${idx}`));
    });

    freqList.innerHTML = `<span style="font-size: 0.85rem; color: var(--text-muted);">No risk patterns logged in observation logs history.</span>`;
    return;
  }

  // 1. Sort mistakes by expectancy ascending (lowest expectancy = worst mistake)
  const sortedMistakes = [...mistakes].sort((a, b) => a.expectancy - b.expectancy);
  const worstMistake = sortedMistakes[0];

  // 2. Populate Warning Banner
  banner.className = "coaching-alert-card warning-active";
  costVal.textContent = `Cost: ${worstMistake.expectancy.toFixed(2)}R expectancy`;
  titleVal.textContent = `⚠️ WARNING: '${worstMistake.pattern_name}' is costing you ${worstMistake.expectancy.toFixed(2)}R`;
  
  // Custom warning description
  const worstNameLower = worstMistake.pattern_name.toLowerCase();
  if (worstNameLower.includes("fomo") || worstNameLower.includes("chase")) {
    bodyVal.textContent = "Coaching Advice: Stop counter-trend breakout chasing. Confirm that you wait for a completed observation. Set entry orders strictly based on planned levels. Sizing must be reduced.";
  } else if (worstNameLower.includes("shorted strong") || worstNameLower.includes("trend breakout")) {
    bodyVal.textContent = "Coaching Advice: Never execute counter-trend decisions against a strong positive trend breakout. Wait for the environment to transition to a stable range first. Support levels will stop out counter-trend decisions.";
  } else {
    bodyVal.textContent = `Coaching Advice: A recurring risk pattern '${worstMistake.pattern_name}' has been identified in your observation logs. Review the ruleset in the Knowledge Base and adjust sizing parameters.`;
  }

  // 3. Populate costly statistics cards
  costlyName.textContent = worstMistake.pattern_name;
  costlyExp.textContent = `${worstMistake.expectancy.toFixed(2)}R`;

  // 4. Render Mistake Frequency Distribution Bars
  freqList.innerHTML = "";
  const totalOccurrences = mistakes.reduce((sum, m) => sum + m.occurrences, 0);

  mistakes.forEach(m => {
    const item = document.createElement("div");
    item.className = "frequency-item";
    
    const percentage = totalOccurrences > 0 ? (m.occurrences / totalOccurrences) * 100 : 0;

    item.innerHTML = `
      <div class="frequency-header">
        <span class="freq-name">${m.pattern_name}</span>
        <span class="freq-val">${m.occurrences} (${Math.round(percentage)}%)</span>
      </div>
      <div class="freq-bar-track">
        <div class="freq-bar-fill" style="width: ${percentage}%;"></div>
      </div>
    `;
    freqList.appendChild(item);
  });

  // 5. Render Practice Drills Cards
  drillsList.innerHTML = "";
  mistakes.forEach((m, idx) => {
    const drillInfo = getDrillForMistake(m.pattern_name, m.expectancy);
    const cardEl = createDrillCard(drillInfo, `mistake_${idx}`);
    drillsList.appendChild(cardEl);
  });
}

/**
 * Creates a drill card DOM node.
 */
function createDrillCard(drill, drillId) {
  const card = document.createElement("div");
  const isCurrentlyActive = activeDrillIds.has(drillId);
  
  card.className = `drill-card${isCurrentlyActive ? " active" : ""}`;
  
  const priorityClass = drill.priority.toLowerCase();
  const btnText = isCurrentlyActive ? "Training Active" : "Start Training";
  const btnClass = isCurrentlyActive ? "btn btn-drill-start active" : "btn btn-drill-start btn-primary";
  const disabledAttr = isCurrentlyActive ? "disabled" : "";

  card.innerHTML = `
    <div class="drill-card-header">
      <span class="drill-title">${drill.drillName}</span>
      <span class="drill-priority ${priorityClass}">${drill.priority} Priority</span>
    </div>
    <div class="drill-description">${drill.description}</div>
    <div class="drill-meta">
      <span class="drill-target">Target Risk Pattern: <strong>${drill.target}</strong></span>
      <button class="${btnClass}" ${disabledAttr}>${btnText}</button>
    </div>
  `;

  // Start Training Button click handler
  const btn = card.querySelector(".btn-drill-start");
  btn.addEventListener("click", () => {
    if (activeDrillIds.has(drillId)) return;

    activeDrillIds.add(drillId);
    card.classList.add("active");
    btn.textContent = "Training Active";
    btn.className = "btn btn-drill-start active";
    btn.disabled = true;

    // In a full application, this would dispatch training state,
    // but in MVP it acts as an interactive simulation block.
  });

  return card;
}

/**
 * Mount Controller hook.
 */
async function loadPracticeView() {
  appState.setLoading("practice", true);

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

    // Render dashboard components
    renderPracticeDashboard();

  } catch (error) {
    console.error("Practice view failed to load:", error);
  } finally {
    appState.setLoading("practice", false);
  }
}

// Binds route callbacks on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  router.registerRoute("practice", loadPracticeView);
});
