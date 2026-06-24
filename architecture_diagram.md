# System Architecture and Flow Diagrams

This document contains Mermaid diagrams illustrating the architecture, agent workflow, data flow, and ruleset evolution lifecycle of the Decision Intelligence Workstation.

---

## 1. Frontend/Backend Architecture

This diagram shows the relationship between the vanilla javascript frontend Single Page Application (SPA) components and the FastAPI backend service:

```mermaid
graph TB
    %% Frontend SPA
    subgraph Frontend SPA [Browser - localhost:8080]
        Index[index.html] --> Router[router.js]
        Router --> Views[Page Views]
        Views --> DB[Dashboard]
        Views --> LT[Log Observation]
        Views --> PL[Knowledge Base]
        Views --> HL[Research Center]
        Views --> EV[Knowledge Evolution]
        Views --> DP[Continuous Improvement]
        Views --> ST[Settings & Maintenance]
        
        State[state.js - Pub/Sub Store] <--> Views
        API_Wrapper[api.js] <--> Views
        Charts[charts.js] --> DB
    end

    %% Backend API
    subgraph FastAPI Backend [Uvicorn Server - localhost:8000]
        API_Wrapper <--> App[app.py - API Endpoints]
        App <--> Config[config.py - Config & Validations]
        App <--> Agents[Multi-Agent orchestrations]
        App <--> Storage[storage.py - Thread Locks & Fsync]
    end

    %% Database Storage
    subgraph Storage Files [JSON Filesystem Database]
        Storage <--> DB_Trades[(trades.json)]
        Storage <--> DB_Playbook[(playbook.json)]
        Storage <--> DB_Evolution[(evolution.json)]
        Storage <--> DB_Hypotheses[(hypotheses.json)]
        Storage <--> DB_Patterns[(patterns.json)]
        Storage <--> DB_Settings[(settings.json)]
    end
```

---

## 2. Multi-Agent Workflow Sequence

This diagram shows the sequential execution of the four agents in the pipeline when a new observation is submitted:

```mermaid
sequenceDiagram
    autonumber
    actor User as Decision Maker
    participant App as FastAPI Server (app.py)
    participant Classifier as Agent 1: Pattern Classification Agent
    participant Discovery as Agent 2: Insight Discovery Agent
    participant Builder as Agent 3: Knowledge Builder Agent
    participant Evolution as Agent 4: Knowledge Evolution Agent
    participant Storage as Storage Engine (storage.py)

    User->{}_App: POST /api/trades (Observation text, R-Multiple)
    Note over App: Acquire pipeline_lock (Thread Safe)
    
    %% Stage 1
    App->>Classifier: classify_trade(Observation text, R-Multiple)
    alt Simulation Mode = True
        Classifier->>Classifier: Extract features via local keyword heuristics
    else Simulation Mode = False
        Classifier->>Classifier: Prompt Gemini API for structured JSON
    end
    Classifier-->>App: Return PatternAnalysis
    App->>Storage: save_trades()

    %% Stage 2
    App->>Discovery: discover_patterns(All Logs)
    Note over Discovery: Recalculate Expectancies & Win Rates
    Discovery-->>App: Return DiscoveredPattern list
    App->>Storage: save_patterns()

    %% Stage 3
    App->>Builder: generate_playbook(Patterns, Trades, Current Knowledge Base)
    Note over Builder: Filter out Risk Pattern categories
    Note over Builder: Evaluate status threshold values
    Builder-->>App: Return updated KnowledgePattern list

    %% Stage 4
    App->>Evolution: track_evolution(Old Knowledge Base, New Knowledge Base)
    alt Changes detected
        Note over Evolution: Increment Semver version
        Note over Evolution: Generate Rationale and Evidence
        Note over Evolution: Auto-populate created_at ISO timestamp
        Evolution-->>App: Return KnowledgeBaseUpdate
        App->>Storage: save_evolution(KnowledgeBaseUpdate)
    else No changes
        Evolution-->>App: Return None
    end
    
    App->>Storage: save_playbook(New Knowledge Base)
    Note over App: Release pipeline_lock
    App-->>User: Return Pipeline Response (JSON metadata)
```

---

## 3. Data Flow Diagram

This diagram shows the flow of data from observation log submission through validation and storage updates:

```mermaid
graph TD
    %% Source
    In[Raw User Submission: journal_text, r_multiple] --> API[POST /api/trades]
    
    %% Validator
    API --> Validate{Pydantic Validation}
    
    Validate -- Invalid --> Err[HTTP 422 Validation Error]
    Validate -- Valid --> Process[Process Pipeline Agents]
    
    %% Storage Flow
    Process --> Write[Write Transactions]
    Write --> FileLock[Acquire _storage_lock]
    FileLock --> TempFile[Write to temp file filename.tmp]
    TempFile --> Fsync[Flush and os.fsync]
    Fsync --> Replace[Atomic os.replace to filename.json]
    Replace --> ReleaseLock[Release _storage_lock]
    
    ReleaseLock --> DB[(JSON Database Files)]
```

---

## 4. Knowledge Evolution Lifecycle

This diagram illustrates the lifecycle of a decision ruleset pattern (Draft $\rightarrow$ Candidate $\rightarrow$ Verified) and how risk patterns are filtered:

```mermaid
stateDiagram-v2
    [*] --> DiscoveredPattern : Ingest Observation Logs
    
    state DiscoveredPattern {
        [*] --> CategoryCheck
        CategoryCheck --> Mistake : pattern_category == "Mistake"
        CategoryCheck --> Setup : pattern_category == "Setup"
        
        Mistake --> ContinuousImprovement : Excluded from Knowledge Base, maps to practice drills
        Setup --> KnowledgeEvaluation : Evaluated for ruleset promotion
    }

    state KnowledgeEvaluation {
        [*] --> Draft : Occurrences < Candidate Threshold
        Draft --> Candidate : Occurrences >= Candidate Threshold (Default: 3)
        
        Candidate --> Verified : Occurrences >= Verified Threshold (Default: 5)<br>AND Expectancy >= 0.0<br>AND Avg Win R >= 1.0
        
        Verified --> Candidate : Metrics degrade below thresholds
        Candidate --> Draft : Metrics degrade below thresholds
    }
    
    state EvolutionTimeline {
        Draft --> UpdateLog : Rules modified
        Candidate --> UpdateLog : Status promoted
        Verified --> UpdateLog : Rules updated / Promoted
        
        UpdateLog --> vX.Y.Z : Bump version, add timestamp
    }
```
