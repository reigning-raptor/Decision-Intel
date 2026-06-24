# Workstation Demonstration Scripts

This document provides three demonstration scripts (3-minute, 5-minute, and 10-minute versions) designed for presenting the Decision Intelligence Platform to Kaggle capstone judges.

---

## 1. The 3-Minute Speed Run

* **Goal:** Present the core observation logging, agent pipeline, and continuous improvement loops.
* **Target Audience:** Kaggle Capstone Judges.

### Timeline & Clicks

| Timestamp | Visual Location | Actions & Clicks | Speaking Script |
| :--- | :--- | :--- | :--- |
| **00:00 - 00:30** | **Dashboard View** | Start on the Dashboard. Point to the KPI cards and charts. | *"Welcome, judges. Here is the dashboard of the Decision Intelligence Platform. It displays total patterns, candidate/verified counts, and the current knowledge base version. Our advanced metrics calculate expectancy and win rates dynamically, identifying the best pattern and largest risk pattern."* |
| **00:30 - 01:30** | **Log Observation** | Click **Log Observation** in the sidebar. Type in the observation box: <br>`"Chased the breakout high and entered late. FOMO decision, stopped out."`<br>Set R-Multiple to `-1.0`. Click **Execute Pipeline**. | *"Let's log an observation. I will enter a log entry containing an execution error: chasing a breakout high due to FOMO. I set the R-multiple to -1.0. As I run the pipeline, watch the multi-agent sequencer: Agent 1 classifies the observation, Agent 2 recalculates expectancy, Agent 3 refines the rules, and Agent 4 handles versioning. The terminal displays the execution logs, and the comparison table shows knowledge base updates in real time."* |
| **01:30 - 02:15** | **Continuous Improvement** | Click **Continuous Improvement** in the sidebar. Point to the new drill. | *"Let's navigate to Continuous Improvement. The system has detected the FOMO risk we logged. It warns us about its expectancy cost and adds a 'Breakout Pullback Ingestion Drill' to our queue. We can click 'Start Training' to activate it, closing the loop between the decision-maker and the system."* |
| **02:15 - 03:00** | **Knowledge Base** | Click **Knowledge Base** in the sidebar. Expand a verified card. | *"Finally, we check our Knowledge Base. Here we see our refined rulesets. Expanding a card shows descriptions, initiation/termination criteria, and risk controls. The workstation turns raw observation entries into version-controlled rules. Thank you."* |

---

## 2. The 5-Minute Walkthrough

* **Goal:** Present the core workflow, hypothesis testing, settings validation, and asset checks.

### Timeline & Clicks

* **00:00 - 00:45 (Dashboard):** Start on the Dashboard. Point to the KPI cards, win rate charts, and recent updates. Explain how the workstation bridges discretionary logging and systematic feedback.
* **00:45 - 02:15 (Observation Ingestion):** Click **Log Observation**. Enter the FOMO observation entry: *"Chased the breakout high and entered late. FOMO decision, stopped out."* Set R-Multiple to `-1.0` and click **Execute Pipeline**. Explain the multi-agent execution pipeline (Classifier, Discovery, Builder, Evolution). Walk through the terminal logs and the knowledge base comparison table.
* **02:15 - 03:00 (Continuous Improvement):** Click **Continuous Improvement**. Explain how the system maps logged risks to training drills. Point out the warning banner showing the risk's expectancy cost. Click **Start Training** to activate the drill.
* **03:00 - 04:00 (Research Center):** Click **Research Center**. Enter a research observation: *"Consolidation breakout has outstanding win rate during morning sessions."* Click **Submit Observation Note**. Show the narrative timeline steps completing and a new card appearing in the Kanban board.
* **04:00 - 04:30 (Settings & Validation):** Click **Settings**. Set Candidate Occurrences to 5 and Verified Occurrences to 4. Click **Save Configurations**. Show the browser alert blocking submission: *"Validation Error: Candidate threshold must be strictly less than Verified threshold."* Explain how client-side validations protect system configurations.
* **04:30 - 05:00 (Conclusion):** Click **Knowledge Base**. Summarize how the workstation automates the ruleset lifecycle and versioning.

---

## 3. The 10-Minute Deep-Dive

* **Goal:** A comprehensive walkthrough covering the front-end interface, API responses, configuration validation, database resets, and backend code.

### Timeline & Clicks

* **00:00 - 01:30 (Dashboard Deep-Dive):** Start on the Dashboard. Explain the Outfit/Inter typography, responsive sidebar, and layout structure. Walk through the expectancy charts and explains the advanced KPI equations.
* **01:30 - 03:30 (Observation Ingestion & API Response):** Navigate to **Log Observation**. Submit an observation entry: *"Consolidation breakout at support. Strong positive reversal. Target hit at 3R."* Set R-Multiple to `3.0`. Open browser DevTools, click **Execute Pipeline**, and inspect the API payload response. Explain the `pipeline_meta` object (agent start/end times and execution durations).
* **03:30 - 04:30 (Knowledge Base and Evolution):** Navigate to the **Knowledge Base** and **Knowledge Evolution**. Show the new version tag (e.g., `v1.2.0`) and explains how the version was bumped. Point out the parsed ISO UTC timestamp of the update.
* **04:30 - 05:45 (Continuous Improvement & Analytics):** Navigate to **Continuous Improvement**. Review the risk analytics, expectancy costs, and the risk frequency distribution graph.
* **05:45 - 07:15 (Research Ingestion & Kanban):** Navigate to **Research Center**. Submit research. Explain the keyword-based theme extraction (e.g., Sector Relative Performance vs. Consolidation breakout) and the Kanban board columns.
* **07:15 - 08:30 (Settings Validation & Rollbacks):** Navigate to **Settings**. Set Candidate Occurrences to 5 and Verified Occurrences to 4. Submit and show the client-side validation alert. Submit a mock invalid request using a script to show the backend's `400 Bad Request` validation response and atomic rollback protection (verifying that invalid updates do not overwrite settings).
* **08:30 - 09:15 (Database Maintenance & Reset):** Click **Reset Database System**. Accept the confirmation. Show the system redirect to the Dashboard and verify the pre-seeded stats are restored.
* **09:15 - 10:00 (Code Review & Conclusion):** Review the thread lock and atomic file write code in [storage.py](file:///e:/Capstone%20Project/backend/storage.py) and the validation constraints in [config.py](file:///e:/Capstone%20Project/backend/config.py). Conclude by highlighting the workstation's readiness for submission freeze.
