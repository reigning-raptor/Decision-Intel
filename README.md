# Decision Intelligence Workstation

An advanced, closed-loop quantitative decision intelligence workstation that automates the extraction, optimization, and evolution of decision knowledge bases from unstructured observation log notes.

---

## 1. Problem Statement

Discretionary decision-makers face significant challenges in achieving consistency:
1. **Rule Inconsistency:** Action plans are often bypassed due to emotional factors like fear and FOMO (Fear Of Missing Out).
2. **Lack of Systematic Feedback:** Unstructured observation log entries are rarely converted into statistically sound, quantitative rules.
3. **Open-Loop Practicing:** Decision-makers struggle to systematically address recurring execution errors, failing to translate execution weaknesses into structured improvement plans.

The **Decision Intelligence Workstation** solves this by closing the feedback loop between the user and the system. It uses a multi-agent AI pipeline to parse observation logs, calculate rolling statistical expectancies, refine rulesets, version knowledge base updates, and generate custom continuous improvement drills tailored to the user's costliest risk patterns.

---

## 2. Decision Framework Alignment

The workstation is tailored to a generic **Quantitative Decision-Making** framework:
* **Environments:** Standardizes classifications into *Strong Positive Trend*, *Strong Negative Trend*, *Stable Range*, and *Transitional Environment*.
* **Decision Patterns:** Automates classification of key setups (e.g. *Momentum Continuation*, *Trend Reversal*, *Consolidation Breakout*, *Support Confirmation*).
* **Execution Metrics:** Tracks specific triggers, such as support level bounces, confirmation signals, and breakout metrics.
* **Risk controls:** Enforces strict risk sizing rules and adjustments to maintain positive overall expectancy.

---

## 3. Multi-Agent Architecture

The workstation utilizes a cooperative four-agent pipeline:

```
[ Unstructured Observation Text + R-Multiple ]
                    |
                    v
  +------------------------------------+
  | Agent 1: Pattern Classification Agent |
  | - Identifies Pattern & Signal Type |
  +------------------------------------+
                    |
                    v PatternAnalysis
  +------------------------------------+
  | Agent 2: Insight Discovery Agent   |
  | - Computes Win Rates & Expectancy |
  +------------------------------------+
                    |
                    v DiscoveredPattern list
  +------------------------------------+
  | Agent 3: Knowledge Builder Agent   |
  | - Promotes Patterns & Drafts Rules |
  +------------------------------------+
                    |
                    v Refined KnowledgePattern list
  +------------------------------------+
  | Agent 4: Knowledge Evolution Agent |
  | - Manages Versioning & Timestamps |
  +------------------------------------+
```

1. **Pattern Classification Agent (Gemini 1.5 Flash / Local Heuristics):** Parses observations to extract environments, entry signals, execution strengths, and errors.
2. **Insight Discovery Agent:** Processes historical logs to calculate expectancy: $Expectancy = (WinRate \times AvgWinR) - (LossRate \times AvgLossR)$.
3. **Knowledge Builder Agent:** Evaluates candidate and verified thresholds to promote rulesets, and excludes unprofitable risk patterns.
4. **Knowledge Evolution Agent:** Detects changes, generates semver-compliant version increments, writes rationales, and assigns ISO UTC timestamps.

---

## 4. Installation & Setup

### Prerequisites
* Python 3.10 or higher
* Pip (Python package installer)

### Installation Steps
1. Clone the repository to your local workspace:
   ```bash
   git clone https://github.com/your-repo/decision-intelligence-platform.git
   cd decision-intelligence-platform
   ```
2. Install the required dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
   *(Requirements include: fastapi, uvicorn, pydantic, requests, google-generativeai, python-dotenv)*

3. Configure environment variables in a `.env` file in the root directory:
   ```env
   SIMULATION_MODE=true
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   DATA_DIR=data
   ```

---

## 5. Running the Application

### Step 1: Start the Backend API Server
Launch the FastAPI server using Uvicorn:
```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
Verify the server is running by visiting the health check in your browser: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

### Step 2: Start the Frontend HTTP Server
In a separate terminal, serve the frontend assets:
```bash
python -m http.server 8080 --directory frontend
```
Open your web browser and navigate to the workstation dashboard: [http://127.0.0.1:8080](http://127.0.0.1:8080).

---

## 6. Verification and Tests

To certify the installation and run all programmatic verification tests:

1. **Backend & E2E Validation Tests:**
   ```bash
   python verify_backend.py
   ```
   This runs 36 validation checks covering API health, database resets, observation ingestion, expectancy math, Pydantic validations, settings boundaries, and atomic settings rollback.

2. **Frontend Assets Verification:**
   ```bash
   python verify_dashboard.py
   ```
   This verifies that the frontend server is responsive and that all 18 CSS and JS assets serve correctly with HTTP 200.

---

## 7. Guided Demonstration Workflow

1. **Review Dashboard:** Open [http://127.0.0.1:8080](http://127.0.0.1:8080) to inspect the pre-seeded stats (10 logs, 3 knowledge base patterns).
2. **Log an Observation:** Navigate to **Log Observation**. Enter a log containing a mistake, e.g., *"Chased the breakout high and entered late. FOMO entry, stopped out."* Set R-Multiple to `-1.0` and click **Execute Pipeline**.
3. **Observe Agent Execution:** Watch the progress bar advance, the sequential step cards activate, and logs stream to the terminal. Note the old vs. new knowledge base impact parameters.
4. **Inspect Continuous Improvement:** Navigate to **Continuous Improvement**. Verify that the system has detected your FOMO mistake and added a new "Breakout Pullback Ingestion Drill" to your queue.
5. **Submit Hypothesis:** Navigate to **Research Center**. Enter an observation: *"Consolidation breakout has outstanding win rate during morning sessions."* Submit and verify that the Kanban board updates in real time.
