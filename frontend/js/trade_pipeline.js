import { appState } from "./state.js";
import { api } from "./api.js";
import { router } from "./router.js";

// Keep track of pre-submission data loaded from backend
let preSubmissionPlaybook = [];
let preSubmissionDashboard = null;

/**
 * Helper delay function.
 */
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Parse statistical expectancy and occurrences from execution logs if pipeline_meta is absent.
 */
function parseDiscoveryFromLogs(logs, setupName) {
  const escapedSetup = setupName.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&');
  const pattern = new RegExp(`Expectancy for '${escapedSetup}' updated to ([-\\d.]+)R over (\\d+) occurrences`);
  for (const log of logs) {
    const match = log.match(pattern);
    if (match) {
      return {
        expectancy: parseFloat(match[1]),
        occurrences: parseInt(match[2], 10)
      };
    }
  }
  return null;
}

/**
 * Parse promoted/retained ruleset status from execution logs if pipeline_meta is absent.
 */
function parseNewStatusFromLogs(logs, setupName) {
  const escapedSetup = setupName.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&');
  const patternPromo = new RegExp(`Setup Status Promotion: '${escapedSetup}' status updated from \\w+ to (\\w+)`);
  const patternRemains = new RegExp(`Ruleset metrics updated for '${escapedSetup}'\\. Status remains: (\\w+)`);
  for (const log of logs) {
    let match = log.match(patternPromo);
    if (match) return match[1];
    match = log.match(patternRemains);
    if (match) return match[1];
  }
  return null;
}

/**
 * Parse version bumps from execution logs if pipeline_meta is absent.
 */
function parseEvolutionFromLogs(logs) {
  const patternBump = /Knowledge Base Version Bumped to '([^']+)'/;
  for (const log of logs) {
    const match = log.match(patternBump);
    if (match) {
      return { version_bumped: true, new_version: match[1] };
    }
  }
  return { version_bumped: false };
}

/**
 * Format confidence score into a custom monospace bar chart.
 */
function getConfidenceBar(score) {
  const totalBlocks = 10;
  const filledBlocks = Math.min(totalBlocks, Math.max(0, Math.round(score / 10)));
  const filled = "█".repeat(filledBlocks);
  const empty = "░".repeat(totalBlocks - filledBlocks);
  return `${filled}${empty} ${score}%`;
}

/**
 * Appends a line of log text with timestamp to the terminal body.
 */
function appendTerminalLine(text, type = "info") {
  const terminal = document.getElementById("pipeline-terminal-body");
  if (!terminal) return;

  // Clear idle state placeholder on first write
  if (terminal.innerHTML.includes("[System Idle]")) {
    terminal.innerHTML = "";
  }

  const timestamp = new Date().toLocaleTimeString();
  const line = document.createElement("div");
  line.className = "terminal-line";
  
  let typeClass = "";
  if (type === "success") typeClass = " success";
  else if (type === "error") typeClass = " error";
  else if (type === "info") typeClass = " info";

  line.innerHTML = `<span class="terminal-line timestamp">[${timestamp}]</span> <span class="${typeClass}">${text}</span>`;
  terminal.appendChild(line);
  terminal.scrollTop = terminal.scrollHeight; // Auto-scroll
}

/**
 * Reset pipeline card UI states.
 */
function resetPipelineUI() {
  const badge = document.getElementById("pipeline-status-badge");
  if (badge) {
    badge.textContent = "Idle";
    badge.className = "pipeline-status-badge idle";
  }

  const progressBar = document.getElementById("pipeline-progress-bar");
  if (progressBar) {
    progressBar.style.width = "0%";
  }

  // Reset steps
  const steps = ["classifier", "discovery", "builder", "evolution"];
  steps.forEach(step => {
    const card = document.getElementById(`agent-card-${step}`);
    if (card) {
      card.className = "agent-card waiting collapsed";
      const stateTxt = card.querySelector(".agent-state-txt");
      if (stateTxt) stateTxt.textContent = "Waiting";
      const durTxt = document.getElementById(`agent-dur-${step}`);
      if (durTxt) durTxt.textContent = "-- ms";
    }
  });

  // Reset Classifier values
  document.getElementById("agent-out-setup-type").textContent = "--";
  document.getElementById("agent-out-market-structure").textContent = "--";
  document.getElementById("agent-out-classifier-confidence").textContent = "--";
  document.getElementById("agent-out-classifier-bar").textContent = "░░░░░░░░░░ 0%";

  // Reset Discovery values
  document.getElementById("agent-out-occurrences").textContent = "--";
  document.getElementById("agent-out-winrate").textContent = "--";
  document.getElementById("agent-out-win-loss-r").textContent = "--";
  document.getElementById("agent-out-expectancy").textContent = "--";

  // Reset Builder values
  document.getElementById("agent-out-old-status").textContent = "--";
  document.getElementById("agent-out-new-status").textContent = "--";
  document.getElementById("agent-out-builder-score").textContent = "--";
  document.getElementById("agent-out-builder-level").textContent = "--";

  // Reset Evolution values
  document.getElementById("agent-out-old-version").textContent = "--";
  document.getElementById("agent-out-new-version").textContent = "--";
  document.getElementById("agent-out-bumped").textContent = "--";

  // Hide summary card
  const summaryCard = document.getElementById("completion-summary-card");
  if (summaryCard) {
    summaryCard.style.display = "none";
  }

  // Reset Impact Table values
  const tableCells = [
    "impact-status-old", "impact-status-new",
    "impact-count-old", "impact-count-new",
    "impact-win-old", "impact-win-new",
    "impact-expectancy-old", "impact-expectancy-new",
    "impact-version-old", "impact-version-new"
  ];
  tableCells.forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.textContent = "--";
      el.className = el.id.includes("-old") ? "impact-value-old" : "impact-value-new";
    }
  });

  // Reset Terminal
  const terminal = document.getElementById("pipeline-terminal-body");
  if (terminal) {
    terminal.innerHTML = '<div class="terminal-line timestamp">[System Idle] Awaiting observation log input...</div>';
  }
}

/**
 * Initialize Trade Ingestion page.
 * Loads pre-submission state baselines.
 */
async function initTradesPage() {
  resetPipelineUI();
  
  // Reset character counts
  const charCounter = document.getElementById("char-counter");
  const charWarning = document.getElementById("char-warning");
  if (charCounter) charCounter.textContent = "0 characters";
  if (charWarning) charWarning.style.display = "none";

  try {
    appState.setLoading("trades", true);
    
    // Fetch playbook and dashboard pre-submission data concurrently
    const [playbook, dashboard] = await Promise.all([
      api.fetchPlaybook(),
      api.fetchDashboard()
    ]);
    
    preSubmissionPlaybook = playbook;
    preSubmissionDashboard = dashboard;
    
    // Cache in state
    appState.set("playbook", playbook);
    appState.set("dashboardData", dashboard);

    // Seed the old playbook version in the impact table immediately
    const versionOld = document.getElementById("impact-version-old");
    if (versionOld) versionOld.textContent = dashboard.current_version;

  } catch (error) {
    console.error("Failed to load pre-submission baseline caches:", error);
  } finally {
    appState.setLoading("trades", false);
  }
}

/**
 * Sequential Pipeline Animation Engine.
 */
async function runSequentialAnimation(response) {
  const badge = document.getElementById("pipeline-status-badge");
  const progressBar = document.getElementById("pipeline-progress-bar");
  
  if (badge) {
    badge.textContent = "Running";
    badge.className = "pipeline-status-badge running";
  }

  const meta = response.pipeline_meta;
  const executionLogs = response.execution_logs || [];

  // Extract / parse fallbacks if pipeline_meta is not present
  const classifierData = meta?.classifier || {
    duration_ms: "Execution metadata unavailable",
    setup_type: response.trade_analysis?.setup_type || "Unknown Setup",
    market_structure: response.trade_analysis?.market_structure || "Unknown Structure",
    confidence_score: response.trade_analysis?.confidence_score || 0
  };

  const parsedDiscovery = parseDiscoveryFromLogs(executionLogs, classifierData.setup_type);
  const discoveryData = meta?.discovery || {
    duration_ms: "Execution metadata unavailable",
    occurrences: parsedDiscovery?.occurrences ?? "--",
    win_rate: undefined,
    average_win_r: undefined,
    average_loss_r: undefined,
    expectancy: parsedDiscovery?.expectancy ?? 0.0
  };

  const parsedNewStatus = parseNewStatusFromLogs(executionLogs, classifierData.setup_type);
  const oldStatusFromCache = preSubmissionPlaybook.find(e => e.setup_name === classifierData.setup_type)?.status || "None";
  const builderData = meta?.builder || {
    duration_ms: "Execution metadata unavailable",
    old_status: oldStatusFromCache,
    new_status: parsedNewStatus || oldStatusFromCache,
    confidence_score: 0.0,
    confidence_level: "--"
  };

  const parsedEvolution = parseEvolutionFromLogs(executionLogs);
  const evolutionData = meta?.evolution || {
    duration_ms: "Execution metadata unavailable",
    old_version: preSubmissionDashboard?.current_version || "v1.0.0",
    new_version: parsedEvolution.version_bumped ? parsedEvolution.new_version : (response.playbook_update?.version || preSubmissionDashboard?.current_version || "v1.0.0"),
    version_bumped: parsedEvolution.version_bumped
  };

  // ----------------------------------------------------
  // STAGE 1: Pattern Classification Agent
  // ----------------------------------------------------
  appendTerminalLine("====================================================");
  appendTerminalLine("[Stage 1/4] Starting Pattern Classification Agent...", "info");
  
  const cardClassifier = document.getElementById("agent-card-classifier");
  if (cardClassifier) {
    cardClassifier.className = "agent-card running";
    const stateTxt = cardClassifier.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Running";
  }
  if (progressBar) progressBar.style.width = "25%";

  await delay(1000);

  // Extract stage 1 logs
  const stage1Logs = executionLogs.filter(log => log.includes("Stage 1") || log.includes("[Classifier]") || log.includes("[Storage] Saved trade"));
  stage1Logs.forEach(log => appendTerminalLine(log, "info"));

  // Update Classifier details
  const durClassifier = document.getElementById("agent-dur-classifier");
  if (durClassifier) {
    durClassifier.textContent = typeof classifierData.duration_ms === 'number' ? `${classifierData.duration_ms} ms` : classifierData.duration_ms;
  }
  const outSetupType = document.getElementById("agent-out-setup-type");
  if (outSetupType) outSetupType.textContent = classifierData.setup_type;
  
  const outMarketStr = document.getElementById("agent-out-market-structure");
  if (outMarketStr) outMarketStr.textContent = classifierData.market_structure;

  const outClassifierConf = document.getElementById("agent-out-classifier-confidence");
  if (outClassifierConf) outClassifierConf.textContent = `${classifierData.confidence_score}%`;
  
  const isHighConf = classifierData.confidence_score >= 80;
  const barClass = isHighConf ? "confidence-bar-visual success" : "confidence-bar-visual warning";
  const confBar = document.getElementById("agent-out-classifier-bar");
  if (confBar) {
    confBar.className = barClass;
    confBar.textContent = getConfidenceBar(classifierData.confidence_score);
  }

  if (cardClassifier) {
    cardClassifier.className = "agent-card success";
    const stateTxt = cardClassifier.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Success";
  }
  appendTerminalLine(`[Classifier] Pattern identified: '${classifierData.setup_type}' with confidence ${classifierData.confidence_score}%.`, "success");

  // Populate Pre-Submission values for the identified setup name
  const setupName = classifierData.setup_type;
  const oldEntry = preSubmissionPlaybook.find(e => e.setup_name === setupName);
  
  const statusOld = document.getElementById("impact-status-old");
  const countOld = document.getElementById("impact-count-old");
  const winOld = document.getElementById("impact-win-old");
  const expectancyOld = document.getElementById("impact-expectancy-old");

  if (oldEntry) {
    if (statusOld) statusOld.textContent = oldEntry.status;
    if (countOld) countOld.textContent = oldEntry.metrics.occurrence_count;
    if (winOld) winOld.textContent = `${Math.round(oldEntry.metrics.win_rate * 100)}%`;
    if (expectancyOld) expectancyOld.textContent = `${oldEntry.metrics.expectancy.toFixed(2)}R`;
  } else {
    if (statusOld) statusOld.textContent = "None";
    if (countOld) countOld.textContent = "0";
    if (winOld) winOld.textContent = "0%";
    if (expectancyOld) expectancyOld.textContent = "0.00R";
  }

  await delay(600);

  // ----------------------------------------------------
  // STAGE 2: Insight Discovery Agent
  // ----------------------------------------------------
  appendTerminalLine("----------------------------------------------------");
  appendTerminalLine("[Stage 2/4] Executing Insight Discovery Agent...", "info");
  
  const cardDiscovery = document.getElementById("agent-card-discovery");
  if (cardDiscovery) {
    cardDiscovery.className = "agent-card running";
    const stateTxt = cardDiscovery.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Running";
  }
  if (progressBar) progressBar.style.width = "50%";

  await delay(1000);

  const stage2Logs = executionLogs.filter(log => log.includes("Stage 2") || log.includes("[Discovery]"));
  stage2Logs.forEach(log => appendTerminalLine(log, "info"));

  // Update Discovery details
  const durDiscovery = document.getElementById("agent-dur-discovery");
  if (durDiscovery) {
    durDiscovery.textContent = typeof discoveryData.duration_ms === 'number' ? `${discoveryData.duration_ms} ms` : discoveryData.duration_ms;
  }
  const outOccurrences = document.getElementById("agent-out-occurrences");
  if (outOccurrences) outOccurrences.textContent = discoveryData.occurrences;

  const outWinrate = document.getElementById("agent-out-winrate");
  if (outWinrate) {
    outWinrate.textContent = typeof discoveryData.win_rate === 'number' ? `${Math.round(discoveryData.win_rate * 100)}%` : "--";
  }
  
  const outWinLossR = document.getElementById("agent-out-win-loss-r");
  if (outWinLossR) {
    outWinLossR.textContent = (typeof discoveryData.average_win_r === 'number' && typeof discoveryData.average_loss_r === 'number') ?
      `${discoveryData.average_win_r.toFixed(1)}W / ${discoveryData.average_loss_r.toFixed(1)}L` : "--";
  }

  const outExpectancy = document.getElementById("agent-out-expectancy");
  if (outExpectancy) {
    outExpectancy.textContent = typeof discoveryData.expectancy === 'number' ? `${discoveryData.expectancy.toFixed(2)}R` : "--";
  }

  if (cardDiscovery) {
    cardDiscovery.className = "agent-card success";
    const stateTxt = cardDiscovery.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Success";
  }
  const dispExpectancy = typeof discoveryData.expectancy === 'number' ? discoveryData.expectancy.toFixed(2) : "--";
  appendTerminalLine(`[Discovery] Patterns updated. Statistical expectancy is ${dispExpectancy}R.`, "success");

  await delay(600);

  // ----------------------------------------------------
  // STAGE 3: Knowledge Builder Agent
  // ----------------------------------------------------
  appendTerminalLine("----------------------------------------------------");
  appendTerminalLine("[Stage 3/4] Triggering Knowledge Builder Agent...", "info");
  
  const cardBuilder = document.getElementById("agent-card-builder");
  if (cardBuilder) {
    cardBuilder.className = "agent-card running";
    const stateTxt = cardBuilder.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Running";
  }
  if (progressBar) progressBar.style.width = "75%";

  await delay(1000);

  const stage3Logs = executionLogs.filter(log => log.includes("Stage 3") || log.includes("[Generator]"));
  stage3Logs.forEach(log => appendTerminalLine(log, "info"));

  // Update Builder details
  const durBuilder = document.getElementById("agent-dur-builder");
  if (durBuilder) {
    durBuilder.textContent = typeof builderData.duration_ms === 'number' ? `${builderData.duration_ms} ms` : builderData.duration_ms;
  }
  const outOldStatus = document.getElementById("agent-out-old-status");
  if (outOldStatus) outOldStatus.textContent = builderData.old_status;
  
  const newStatusVal = document.getElementById("agent-out-new-status");
  if (newStatusVal) {
    newStatusVal.textContent = builderData.new_status;
    if (builderData.old_status !== builderData.new_status && builderData.new_status !== "None") {
      newStatusVal.className = "detail-value success";
    } else {
      newStatusVal.className = "detail-value";
    }
  }

  const outBuilderScore = document.getElementById("agent-out-builder-score");
  if (outBuilderScore) {
    outBuilderScore.textContent = typeof builderData.confidence_score === 'number' ? builderData.confidence_score.toFixed(1) : "--";
  }

  const outBuilderLevel = document.getElementById("agent-out-builder-level");
  if (outBuilderLevel) outBuilderLevel.textContent = builderData.confidence_level;

  if (cardBuilder) {
    cardBuilder.className = "agent-card success";
    const stateTxt = cardBuilder.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Success";
  }
  const dispScore = typeof builderData.confidence_score === 'number' ? builderData.confidence_score.toFixed(1) : "--";
  appendTerminalLine(`[Generator] Pattern status is now '${builderData.new_status}' with ruleset score ${dispScore}.`, "success");

  await delay(600);

  // ----------------------------------------------------
  // STAGE 4: Knowledge Evolution Agent
  // ----------------------------------------------------
  appendTerminalLine("----------------------------------------------------");
  appendTerminalLine("[Stage 4/4] Activating Knowledge Evolution Agent...", "info");
  
  const cardEvolution = document.getElementById("agent-card-evolution");
  if (cardEvolution) {
    cardEvolution.className = "agent-card running";
    const stateTxt = cardEvolution.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Running";
  }
  if (progressBar) progressBar.style.width = "100%";

  await delay(1000);

  const stage4Logs = executionLogs.filter(log => log.includes("Stage 4") || log.includes("[Evolution]"));
  stage4Logs.forEach(log => appendTerminalLine(log, "info"));

  // Update Evolution details
  const durEvolution = document.getElementById("agent-dur-evolution");
  if (durEvolution) {
    durEvolution.textContent = typeof evolutionData.duration_ms === 'number' ? `${evolutionData.duration_ms} ms` : evolutionData.duration_ms;
  }
  const outOldVersion = document.getElementById("agent-out-old-version");
  if (outOldVersion) outOldVersion.textContent = evolutionData.old_version;

  const outNewVersion = document.getElementById("agent-out-new-version");
  if (outNewVersion) outNewVersion.textContent = evolutionData.new_version;

  const outBumped = document.getElementById("agent-out-bumped");
  if (outBumped) outBumped.textContent = evolutionData.version_bumped ? "Yes (Bumped)" : "No";

  if (cardEvolution) {
    cardEvolution.className = "agent-card success";
    const stateTxt = cardEvolution.querySelector(".agent-state-txt");
    if (stateTxt) stateTxt.textContent = "Success";
  }
  
  if (evolutionData.version_bumped) {
    appendTerminalLine(`[Evolution] Knowledge Base version bumped to '${evolutionData.new_version}' due to ruleset promotion.`, "success");
  } else {
    appendTerminalLine("[Evolution] Knowledge Base remains unchanged. Version remains constant.", "info");
  }

  appendTerminalLine("[Storage] Committed refined knowledge base patterns to playbook.json.", "info");
  appendTerminalLine("====================================================");
  appendTerminalLine("[System Idle] Pipeline execution completed successfully.", "success");

  // ----------------------------------------------------
  // IMPACT SUMMARY TABLE POPULATION
  // ----------------------------------------------------
  const statusNew = document.getElementById("impact-status-new");
  const countNew = document.getElementById("impact-count-new");
  const winNew = document.getElementById("impact-win-new");
  const expectancyNew = document.getElementById("impact-expectancy-new");
  const versionNew = document.getElementById("impact-version-new");

  if (statusNew) {
    statusNew.textContent = builderData.new_status;
    if (builderData.old_status !== builderData.new_status) {
      statusNew.className = "impact-value-new promoted";
    }
  }
  if (countNew) countNew.textContent = discoveryData.occurrences;
  if (winNew) {
    winNew.textContent = typeof discoveryData.win_rate === 'number' ? `${Math.round(discoveryData.win_rate * 100)}%` : "--";
  }
  if (expectancyNew) {
    expectancyNew.textContent = typeof discoveryData.expectancy === 'number' ? `${discoveryData.expectancy.toFixed(2)}R` : "--";
  }
  
  if (versionNew) {
    versionNew.textContent = evolutionData.new_version;
    if (evolutionData.version_bumped) {
      versionNew.className = "impact-value-new bumped";
    }
  }

  // ----------------------------------------------------
  // FINAL COMPLETION CARD POPULATION
  // ----------------------------------------------------
  const sumTradeId = document.getElementById("summary-trade-id");
  if (sumTradeId) sumTradeId.textContent = response.trade_id;
  
  const statusTransition = builderData.old_status === builderData.new_status ? 
    builderData.new_status : `${builderData.old_status} ➔ ${builderData.new_status}`;
  const sumStatusTrans = document.getElementById("summary-status-transition");
  if (sumStatusTrans) sumStatusTrans.textContent = statusTransition;
  
  const sumPlaybookVer = document.getElementById("summary-playbook-version");
  if (sumPlaybookVer) sumPlaybookVer.textContent = evolutionData.new_version;

  const totalDur = (typeof classifierData.duration_ms === 'number' &&
                    typeof discoveryData.duration_ms === 'number' &&
                    typeof builderData.duration_ms === 'number' &&
                    typeof evolutionData.duration_ms === 'number') ?
    `${classifierData.duration_ms + discoveryData.duration_ms + builderData.duration_ms + evolutionData.duration_ms} ms` :
    "Execution metadata unavailable";
  const sumExecTime = document.getElementById("summary-execution-time");
  if (sumExecTime) sumExecTime.textContent = totalDur;

  const summaryCard = document.getElementById("completion-summary-card");
  if (summaryCard) {
    summaryCard.style.display = "flex";
  }

  if (badge) {
    badge.textContent = "Success";
    badge.className = "pipeline-status-badge success";
  }

  // ----------------------------------------------------
  // SYNC STATE & UPDATE SIDEBAR BADGE
  // ----------------------------------------------------
  const versionDisplay = document.getElementById("version-display");
  if (versionDisplay) {
    versionDisplay.textContent = evolutionData.new_version;
  }

  // Trigger state refreshes in the background so that navigating
  // to other views shows updated charts and KPIs instantly.
  try {
    const [dashboardData, playbookEntries, evolutionTimeline, tradesList] = await Promise.all([
      api.fetchDashboard(),
      api.fetchPlaybook(),
      api.fetchEvolution(),
      api.fetchTrades()
    ]);
    
    appState.set("dashboardData", dashboardData);
    appState.set("playbook", playbookEntries);
    appState.set("evolution", evolutionTimeline);
    appState.set("trades", tradesList);
  } catch (err) {
    console.error("Failed to sync store post-ingestion:", err);
  }
}

/**
 * Failure handler when pipeline api breaks.
 */
function handlePipelineFailure(error) {
  const badge = document.getElementById("pipeline-status-badge");
  if (badge) {
    badge.textContent = "Error";
    badge.className = "pipeline-status-badge error";
  }

  appendTerminalLine("====================================================");
  appendTerminalLine(`[Error] Ingestion failed: ${error.message || error}`, "error");
  appendTerminalLine("====================================================");
  appendTerminalLine("[System Idle] Pipeline execution halted due to error.", "error");

  // Determine where it failed and highlight it
  const activeCards = document.querySelectorAll(".agent-card.running");
  activeCards.forEach(card => {
    card.className = "agent-card error";
    card.querySelector(".agent-state-txt").textContent = "Error";
  });

  const waitingCards = document.querySelectorAll(".agent-card.waiting");
  if (activeCards.length === 0 && waitingCards.length > 0) {
    // If we failed before any stage started, highlight first stage as error
    const firstCard = waitingCards[0];
    firstCard.className = "agent-card error";
    firstCard.querySelector(".agent-state-txt").textContent = "Error";
  }
}

/**
 * Handle submit event on the trade ingestion form.
 */
async function handleFormSubmit(e) {
  e.preventDefault();

  const journalInput = document.getElementById("journal-input");
  const rMultipleInput = document.getElementById("r-multiple-input");
  const submitBtn = document.getElementById("submit-trade-btn");
  const resetBtn = document.getElementById("reset-trade-form-btn");

  const journalText = journalInput.value.trim();
  const rMultiple = rMultipleInput.value.trim();

  // Basic validations
  if (!journalText) {
    appState.set("errorMessage", "Journal observations input cannot be empty.");
    return;
  }

  if (rMultiple === "" || isNaN(parseFloat(rMultiple))) {
    appState.set("errorMessage", "Execution R-Multiple must be a valid number.");
    return;
  }

  // 1. Disable form inputs and buttons to prevent double click
  journalInput.disabled = true;
  rMultipleInput.disabled = true;
  submitBtn.disabled = true;
  resetBtn.disabled = true;

  // 2. Reset UI
  resetPipelineUI();
  
  // 3. Clear errors
  appState.set("errorMessage", null);

  // 4. Trigger sequential pipeline animation
  try {
    // Trigger API request immediately
    const responsePromise = api.submitTrade(journalText, parseFloat(rMultiple));
    
    const badge = document.getElementById("pipeline-status-badge");
    if (badge) {
      badge.textContent = "Running";
      badge.className = "pipeline-status-badge running";
    }

    appendTerminalLine("====================================================");
    appendTerminalLine("[System Active] Launching multi-agent trade analysis pipeline...", "info");
    appendTerminalLine("Sending post request to POST /api/trades...", "info");

    const response = await responsePromise;
    await runSequentialAnimation(response);

    // Reset Form inputs upon success so user can write next entry
    journalInput.value = "";
    rMultipleInput.value = "";
    const charCounter = document.getElementById("char-counter");
    if (charCounter) charCounter.textContent = "0 characters";

  } catch (error) {
    handlePipelineFailure(error);
  } finally {
    // Re-enable form
    journalInput.disabled = false;
    rMultipleInput.disabled = false;
    submitBtn.disabled = false;
    resetBtn.disabled = false;
  }
}

/**
 * Handle reset form button click.
 */
function handleFormReset() {
  const journalInput = document.getElementById("journal-input");
  const rMultipleInput = document.getElementById("r-multiple-input");
  
  if (journalInput) journalInput.value = "";
  if (rMultipleInput) rMultipleInput.value = "";

  const charCounter = document.getElementById("char-counter");
  const charWarning = document.getElementById("char-warning");
  if (charCounter) charCounter.textContent = "0 characters";
  if (charWarning) charWarning.style.display = "none";

  resetPipelineUI();
  appState.set("errorMessage", null);
}

/**
 * Setup character counter listeners.
 */
function setupCharCounter() {
  const journalInput = document.getElementById("journal-input");
  const charCounter = document.getElementById("char-counter");
  const charWarning = document.getElementById("char-warning");

  if (!journalInput || !charCounter) return;

  journalInput.addEventListener("input", () => {
    const len = journalInput.value.length;
    charCounter.textContent = `${len} characters`;

    if (len > 0 && len < 20) {
      if (charWarning) charWarning.style.display = "inline";
      charCounter.className = "char-counter-text warning";
    } else {
      if (charWarning) charWarning.style.display = "none";
      charCounter.className = "char-counter-text";
    }
  });
}

// Binds event listeners on document load
document.addEventListener("DOMContentLoaded", () => {
  // Register view activation hook with router
  router.registerRoute("trades", initTradesPage);

  // Setup form submit handlers
  const form = document.getElementById("trade-ingestion-form");
  if (form) {
    form.addEventListener("submit", handleFormSubmit);
  }

  // Setup form reset handlers
  const resetBtn = document.getElementById("reset-trade-form-btn");
  if (resetBtn) {
    resetBtn.addEventListener("click", handleFormReset);
  }

  // Setup char counter
  setupCharCounter();
});
