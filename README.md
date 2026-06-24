# Decision Intelligence Workstation

An advanced, closed-loop quantitative decision intelligence workstation that automates the extraction, optimization, and evolution of decision knowledge bases from unstructured observation log notes.

---

## 1. Project Overview

### Problem Statement
Discretionary decision-makers face significant challenges in achieving consistency:
1. **Rule Inconsistency:** Action plans are often bypassed due to emotional factors like fear and FOMO (Fear Of Missing Out).
2. **Lack of Systematic Feedback:** Unstructured observation log entries are rarely converted into statistically sound, quantitative rules.
3. **Open-Loop Practicing:** Decision-makers struggle to systematically address recurring execution errors, failing to translate execution weaknesses into structured improvement plans.

The **Decision Intelligence Workstation** solves this by closing the feedback loop between the user and the system. It uses a multi-agent AI pipeline to parse observation logs, calculate rolling statistical expectancies, refine rulesets, version knowledge base updates, and generate custom continuous improvement drills tailored to the user's costliest risk patterns.

### Decision Framework Alignment
The workstation is tailored to a generic **Quantitative Decision-Making** framework:
* **Environments:** Standardizes classifications into *Strong Positive Trend*, *Strong Negative Trend*, *Stable Range*, and *Transitional Environment*.
* **Decision Patterns:** Automates classification of key setups (e.g. *Momentum Continuation*, *Trend Reversal*, *Consolidation Breakout*, *Support Confirmation*).
* **Execution Metrics:** Tracks specific triggers, such as support level bounces, confirmation signals, and breakout metrics.
* **Risk Controls:** Enforces strict risk sizing rules and adjustments to maintain positive overall expectancy.

---

## 2. Architecture Diagram

The workstation operates as a client-server application. The frontend is a Single Page Application (SPA) designed as a financial trading dashboard, and the backend is a FastAPI microservice orchestrating a cooperative multi-agent execution pipeline.

```mermaid
graph TD
    A[Frontend Dashboard SPA] -->|HTTP Requests| B[FastAPI Web Server]
    B -->|Thread Locks| C[Storage Engine: storage.py]
    B -->|Orchestrates| D[Multi-Agent pipeline: app.py]
    
    subgraph Multi-Agent Engine
        D --> E[1. Pattern Classification Agent]
        E --> F[2. Insight Discovery Agent]
        F --> G[3. Knowledge Builder Agent]
        G --> H[4. Knowledge Evolution Agent]
    end
    
    C -->|Reads/Writes| I[(JSON Databases)]
    I -->|trades.json| E
    I -->|patterns.json| F
    I -->|playbook.json| G
    I -->|evolution.json| H
```

---

## 3. Agent Workflow

The core multi-agent engine uses four specialized, cooperating agents to manage the decision lifecycle:

```
[ Unstructured Observation Text + R-Multiple ]
                     |
                     v
   +------------------------------------+
   | Agent 1: Pattern Classification    |
   | - Identifies Pattern & Signal Type |
   +------------------------------------+
                     |
                     v PatternAnalysis
   +------------------------------------+
   | Agent 2: Insight Discovery         |
   | - Computes Win Rates & Expectancy  |
   +------------------------------------+
                     |
                     v DiscoveredPattern list
   +------------------------------------+
   | Agent 3: Knowledge Builder         |
   | - Promotes Patterns & Drafts Rules |
   +------------------------------------+
                     |
                     v Refined KnowledgePattern list
   +------------------------------------+
   | Agent 4: Knowledge Evolution       |
   | - Manages Versioning & Timestamps  |
   +------------------------------------+
```

1. **Pattern Classification Agent (Gemini 1.5 Flash / Heuristics):** Ingests raw text logs (e.g., *"Chased breakout high, late FOMO entry"*), extracting market structure, setup type, entry signals, execution quality, and mistakes.
2. **Insight Discovery Agent:** Loads the full log database to calculate rolling statistics for each pattern:
   $$\text{Expectancy} = (\text{Win Rate} \times \text{Avg Win R}) - (\text{Loss Rate} \times \text{Avg Loss R})$$
3. **Knowledge Builder Agent:** Compares rolling metrics against validation thresholds (e.g., minimum occurrences, positive expectancy) to dynamically promote rulesets from *Draft* $\rightarrow$ *Candidate* $\rightarrow$ *Verified*.
4. **Knowledge Evolution Agent:** Identifies differences between old and new rulesets, increments version numbers (SemVer compliance), compiles markdown changelog rationales, and assigns ISO UTC timestamps.

---

## 4. Installation

### Prerequisites
* Python 3.10 or higher
* Pip (Python package installer)

### Setup Steps
1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-repo/decision-intelligence-platform.git
   cd decision-intelligence-platform
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows (CMD/PowerShell)
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```
   *(Backend dependencies: fastapi, uvicorn, pydantic, python-dotenv, google-generativeai)*

4. **Configure environment variables:**
   Create a `.env` file in the root directory:
   ```env
   SIMULATION_MODE=true
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   DATA_DIR=data
   ```

---

## 5. Running the Application

### Running Backend
Start the FastAPI server via Uvicorn:
```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
Verify backend health by navigating to [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) in your browser. It should return:
```json
{"status": "ok"}
```

### Running Frontend
In a separate terminal, host the static frontend workspace using Python's built-in server:
```bash
python -m http.server 8080 --directory frontend
```
Navigate to [http://127.0.0.1:8080](http://127.0.0.1:8080) to access the client dashboard.

---

## 6. API Documentation

All API endpoints are served by the backend at `http://127.0.0.1:8000`.

### Health & Maintenance
* **`GET /health`**
  - Description: Returns server health status.
  - Response: `{"status": "ok"}`
* **`POST /api/reset`**
  - Description: Resets all database logs (`trades.json`, `playbook.json`, etc.) back to pre-seeded demonstration data.
  - Response: A map of restored record counts.

### Dashboard Stats
* **`GET /api/dashboard`**
  - Description: Gathers aggregated summary metrics (total logs, setup status counts, version tag, recent updates, top setups, recurring mistakes) for UI rendering.

### Trade Ingestion
* **`GET /api/trades`**
  - Description: Retrieves all logs and classified entries.
* **`POST /api/trades`**
  - Description: Ingests unstructured journal text and R-multiple, executing the 4-agent pipeline.
  - Request Body (JSON):
    ```json
    {
      "journal_text": "Chased breakout, FOMO entry, stopped out.",
      "r_multiple": -1.0
    }
    ```
  - Response: Aggregated pipeline execution logs and updated ruleset schemas.

### Ruleset & Evolution Library
* **`GET /api/playbook`**
  - Description: Fetches all playbook rulesets, optionally filtered by `status` query parameter (*Draft*, *Candidate*, *Verified*).
* **`GET /api/evolution`**
  - Description: Fetches the chronological versioned changelogs and update history.

### Hypotheses & Research
* **`GET /api/hypotheses`**
  - Description: Fetches all research hypotheses.
* **`POST /api/hypotheses`**
  - Description: Formulates a structured hypothesis from raw observations using the Research Synthesizer Agent.

### Runtime Configuration
* **`GET /api/settings`**
  - Description: Retrieves current runtime thresholds.
* **`POST /api/settings`**
  - Description: Dynamically adjusts thresholds. Enforces strict input validation and atomic rollbacks.

---

## 7. Screenshots Placeholder

*Dashboard Interface Mockups:*
```
+--------------------------------------------------------------------------+
|  [Dashboard]   [Log Observation]   [Knowledge Base]   [Research Center]  |
+--------------------------------------------------------------------------+
|  Total Trades: 10   |  Expectancy: +0.42R  |  Current Version: v1.1.2    |
+--------------------------------------------------------------------------+
|                                                                          |
|     [Chart: Rolling Win Rates]          [List: Top Performing Setups]    |
|     +-------------------------+         - Consolidation Breakout         |
|     |                         |         - Support Level Bounce           |
|     +-------------------------+                                          |
|                                                                          |
+--------------------------------------------------------------------------+
```
*(Screenshot path: `/artifacts/dashboard_view.png`)*

---

## 8. Verification and Tests

To run programmatic verification tests:
1. **Backend & E2E Validation Tests:**
   ```bash
   python verify_backend.py
   ```
   Runs 36 validation checks covering API health, ingestion pipeline, expectancy arithmetic, validations, and settings rollbacks.
2. **Frontend Asset Verification:**
   ```bash
   python verify_dashboard.py
   ```
   Verifies that all 18 CSS, JS, and HTML assets load correctly with HTTP 200.
3. **Hardening Checks:**
   ```bash
   python verify_fixes.py
   ```
   Validates database thread-safety locks and race conditions.

---

## 9. Future Roadmap

### Short-Term (Phase 5 Enhancements)
* Transition from hardcoded frontend dates to rendering database-generated UTC timestamps.
* Expand frontend settings form validation to support inline warnings.
* Implement complete HTML5 drag-and-drop on the Research Kanban board.

### Long-Term (Phase 6 Architecture)
* Migrate storage layer from JSON flat-files to a persistent SQLite/PostgreSQL relational database.
* Implement JWT-based user authentication and multi-tenant session isolation.
* Deploy an interactive RAG Coach Chatbot allowing users to query their historical logs.
