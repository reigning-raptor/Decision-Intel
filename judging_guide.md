# Kaggle Capstone Judging Guide

This guide helps Kaggle capstone judges evaluate the Decision Intelligence Platform. Follow the recommended click path to review the multi-agent pipeline, quantitative metrics, continuous improvement loop, and software hardening features.

---

## 1. Recommended Click Path

### Step 1: Dashboard Review (Start)
1. Navigate to the workstation: [http://127.0.0.1:8080](http://127.0.0.1:8080).
2. Point out the dashboard KPIs (10 Observations, 3 Patterns, 1 Verified, 1 Candidate, 1 Draft).
3. Review the **Pattern Frequency** and **Statistical Expectancy** charts.
4. Verify the version tag display (`v1.1.0`) in the top status bar and sidebar.

### Step 2: Log an Observation (The Core Loop)
1. Click **Log Observation** in the sidebar.
2. In the observation entry box, copy and paste this entry:
   `"Chased the breakout high and entered late. FOMO decision, stopped out."`
3. Set **R-Multiple** to `-1.0`.
4. Click **Execute Agent Pipeline**.
5. Watch the progress bar advance, the sequential step cards activate, and the terminal logs stream.
6. Verify the **Knowledge Base Impact** table updates (showing the risk pattern log).

### Step 3: Continuous Improvement (The Feedback Loop)
1. Click **Continuous Improvement** in the sidebar.
2. Point out the yellow warning banner:
   `⚠️ WARNING: 'FOMO chaser entry' has cost you -1.00R expectancy.`
3. Verify that the system generated a new **Breakout Pullback Ingestion Drill** under Active Drills.
4. Click **Start Training** and verify the drill status changes to Active.

### Step 4: Research Center (The Research Ingestion)
1. Click **Research Center** in the sidebar.
2. In the observation form, enter:
   `"Consolidation breakout has outstanding win rate during morning sessions."`
3. Click **Submit Observation Note**.
4. Watch the narrative timeline steps activate (Observation Submitted $\rightarrow$ Theme Extracted $\rightarrow$ Hypothesis Generated).
5. Verify that a new hypothesis card appears in the Kanban board under the **Hypothesis** column.

### Step 5: Knowledge Base
1. Click **Knowledge Base** in the sidebar.
2. Type `Momentum` in the search bar to filter the patterns list.
3. Click the status buttons (**Verified** or **Candidate**) to filter patterns.
4. Click **Momentum Continuation** to expand the card and review descriptions, initiation/termination criteria, and risk controls.

### Step 6: Settings & Validation (Hardening)
1. Click **Settings** in the sidebar.
2. Set Candidate Occurrences to `5` and Verified Occurrences to `4` (an invalid configuration).
3. Click **Save Configurations**.
4. Verify that the frontend blocks submission and displays an alert:
   `"Validation Error: Candidate threshold must be strictly less than Verified threshold."`

---

## 2. Features to Evaluate

1. **Multi-Agent Orchestration:** Processes observation logs sequentially using four cooperating agents.
2. **Quantitative Expectancy Math:** Automatically updates win rates and expectancy metrics.
3. **Closed-Loop Practice Mapping:** Translates execution mistakes into training drills.
4. **Explainable AI:** Displays step-by-step console logs and parameter comparison tables.
5. **Software Hardening:** Implements thread-safe concurrency locks, atomic file replacements, settings validation boundaries, and settings rollback protection.

---

## 3. Expected Outputs

* **Console Logs:** Logging an observation streams parsed execution logs to the console terminal.
* **API Payload Metadata:** `POST /api/trades` returns a `pipeline_meta` object containing agent start/end times and execution durations.
* **JSON File Storage:** Verification data is persisted to `.json` files in the data directory.
* **Atomic Rollbacks:** Submitting an invalid setting (e.g., candidate occurrences $\ge$ verified occurrences) leaves all existing configurations unchanged.

---

## 4. Validation Checklist

* `[ ]` Run `python verify_backend.py` and confirm all 36 E2E backend checks pass.
* `[ ]` Run `python verify_dashboard.py` and confirm all 18 frontend assets serve with HTTP 200.
* `[ ]` Confirm that no JavaScript errors are printed in the browser developer tools console.
* `[ ]` Confirm that database resets restore the 10 seeded decision logs.
