from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
import threading
import time

from backend.config import Config
from backend.storage import StorageEngine
from backend.models import (
    TradeAnalysis, DiscoveredPattern, PlaybookEntry, 
    PlaybookUpdate, Hypothesis, PlaybookMetrics
)
from backend.agents.classifier import SetupClassifierAgent
from backend.agents.discovery import PatternDiscoveryAgent
from backend.agents.builder import PlaybookGeneratorAgent
from backend.agents.evolution import PlaybookEvolutionManager
from backend.agents.synthesizer import ResearchSynthesizerAgent

# 1. Initialize FastAPI Application
app = FastAPI(
    title="Decision Intelligence Platform API",
    description="Decision Knowledge Extraction and Evolution System",
    version="1.0.0"
)

# Global lock to synchronize parallel trade analysis requests and avoid race conditions
pipeline_lock = threading.Lock()

# 2. Add CORS Middleware support
# Standard CORS rules: allow_credentials must be False when allow_origins matches wildcard "*"
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Startup Database Seeding
@app.on_event("startup")
def startup_event():
    """Trigger database initialization on server startup."""
    StorageEngine.initialize_database()

# ==========================================
# HEALTH & MAINTENANCE ENDPOINTS
# ==========================================
@app.get("/health", tags=["Health"])
def health_check() -> Dict[str, str]:
    """Basic health check endpoint."""
    return {"status": "ok"}

# ==========================================
# DASHBOARD ENDPOINT
# ==========================================
@app.get("/api/dashboard", tags=["Dashboard"])
def get_dashboard_summary() -> Dict[str, Any]:
    """
    Gathers aggregated knowledge base statistics for the main insights dashboard.
    Returns serialized dictionaries for consistency.
    """
    trades = StorageEngine.load_trades()
    playbook = StorageEngine.load_playbook()
    evolution = StorageEngine.load_evolution()
    hypotheses = StorageEngine.load_hypotheses()
    patterns = StorageEngine.load_patterns()

    total_trades = len(trades)
    total_setups = len(playbook)
    
    verified_count = sum(1 for e in playbook if e.status == "Verified")
    candidate_count = sum(1 for e in playbook if e.status == "Candidate")
    draft_count = sum(1 for e in playbook if e.status == "Draft")

    current_version = evolution[-1].version if evolution else "v1.0.0"
    
    # Convert updates to dicts explicitly using model_dump()
    recent_updates = [u.model_dump() for u in evolution[-5:][::-1]]

    # Top setups sorted by occurrences
    top_setups = sorted(
        [entry.model_dump() for entry in playbook], 
        key=lambda e: (-e["metrics"]["occurrence_count"], -e["metrics"]["expectancy"])
    )[:3]

    # Extract recurring mistakes (unprofitable mistake category patterns)
    recurring_mistakes = [
        p.model_dump() for p in patterns 
        if p.pattern_category == "Mistake"
    ]

    return {
        "total_trades": total_trades,
        "total_setups": total_setups,
        "verified_setups": verified_count,
        "candidate_setups": candidate_count,
        "draft_setups": draft_count,
        "current_version": current_version,
        "recent_updates": recent_updates,
        "top_setups": top_setups,
        "recurring_mistakes": recurring_mistakes,
        "hypotheses_count": len(hypotheses)
    }

# ==========================================
# TRADE MANAGEMENT ENDPOINTS
# ==========================================
@app.get("/api/trades", tags=["Trades"])
def list_trades() -> List[Dict[str, Any]]:
    """Returns a list of all logged and classified trade entries."""
    return [trade.model_dump() for trade in StorageEngine.load_trades()]

@app.post("/api/trades", tags=["Trades"])
def process_new_trade(
    journal_text: str = Body(..., embed=True, description="Raw observation log text."),
    r_multiple: float = Body(..., embed=True, description="R-multiple achieved on the trade.")
) -> Dict[str, Any]:
    """
    Triggers the multi-stage agentic workflow:
    1. Pattern Classification Agent: Categorizes decision patterns and creates PatternAnalysis.
    2. Insight Discovery Agent: Updates rolling expectancy metrics.
    3. Knowledge Builder Agent: Evaluates thresholds to promote knowledge pattern status.
    4. Knowledge Evolution Agent: Increments version and logs changelogs.
    """
    with pipeline_lock:
        execution_logs: List[str] = []
        
        # --- STAGE 1: Pattern Classification Agent ---
        execution_logs.append("[Stage 1/4] Starting Pattern Classification Agent...")
        t1_start = time.time()
        try:
            trade_analysis = SetupClassifierAgent.classify_trade(journal_text, r_multiple)
            execution_logs.append(
                f"[Classifier] Success: Identified pattern '{trade_analysis.setup_type}' "
                f"in '{trade_analysis.market_structure}' market structure. (Confidence Score: {trade_analysis.confidence_score})"
            )
        except Exception as e:
            execution_logs.append(f"[Classifier] Error: Pattern Classification Agent failed: {e}")
            raise HTTPException(status_code=500, detail="Pattern Classification Agent failed to analyze observations.")
        t1_end = time.time()
    
        # Save new trade
        trades = StorageEngine.load_trades()
        trades.append(trade_analysis)
        StorageEngine.save_trades(trades)
        execution_logs.append(f"[Storage] Saved trade '{trade_analysis.trade_id}' to trades.json.")
    
        # --- STAGE 2: Insight Discovery Agent ---
        execution_logs.append("[Stage 2/4] Executing Insight Discovery Agent...")
        t2_start = time.time()
        try:
            patterns = PatternDiscoveryAgent.discover_patterns(trades)
            StorageEngine.save_patterns(patterns)
            
            # Locate matching pattern stats for logging
            matched_pattern = next((p for p in patterns if p.pattern_name == trade_analysis.setup_type), None)
            if matched_pattern:
                execution_logs.append(
                    f"[Discovery] Re-calculated patterns. Expectancy for '{trade_analysis.setup_type}' "
                    f"updated to {matched_pattern.expectancy}R over {matched_pattern.occurrences} occurrences."
                )
        except Exception as e:
            execution_logs.append(f"[Discovery] Error: Insight Discovery Agent failed: {e}")
            raise HTTPException(status_code=500, detail="Insight Discovery Agent failed to aggregate statistics.")
        t2_end = time.time()
    
        # --- STAGE 3: Knowledge Builder Agent ---
        execution_logs.append("[Stage 3/4] Triggering Knowledge Builder Agent...")
        t3_start = time.time()
        try:
            old_playbook = StorageEngine.load_playbook()
            new_playbook = PlaybookGeneratorAgent.generate_playbook(patterns, trades, old_playbook)
            
            # Find entry status for logging
            new_entry = next((e for e in new_playbook if e.setup_name == trade_analysis.setup_type), None)
            old_entry = next((e for e in old_playbook if e.setup_name == trade_analysis.setup_type), None)
            if new_entry:
                old_status = old_entry.status if old_entry else "None"
                if old_status != new_entry.status:
                    execution_logs.append(
                        f"[Generator] Setup Status Promotion: '{trade_analysis.setup_type}' status "
                        f"updated from {old_status} to {new_entry.status}."
                    )
                else:
                    execution_logs.append(f"[Generator] Ruleset metrics updated for '{trade_analysis.setup_type}'. Status remains: {new_entry.status}.")
        except Exception as e:
            execution_logs.append(f"[Generator] Error: Knowledge Builder Agent failed: {e}")
            raise HTTPException(status_code=500, detail="Knowledge Builder Agent failed to evaluate setup rules.")
        t3_end = time.time()
    
        # --- STAGE 4: Knowledge Evolution Agent ---
        execution_logs.append("[Stage 4/4] Activating Knowledge Evolution Agent...")
        t4_start = time.time()
        old_version = PlaybookEvolutionManager._get_current_version()
        try:
            playbook_update = PlaybookEvolutionManager.track_evolution(old_playbook, new_playbook)
            if playbook_update:
                # Append update to log
                history = StorageEngine.load_evolution()
                history.append(playbook_update)
                StorageEngine.save_evolution(history)
                
                execution_logs.append(
                    f"[Evolution] Knowledge Base Version Bumped to '{playbook_update.version}' due to: {playbook_update.changes[0]}"
                )
                new_version = playbook_update.version
                version_bumped = True
            else:
                playbook_update = None
                execution_logs.append("[Evolution] Knowledge Base remains unchanged. Version remains constant.")
                new_version = old_version
                version_bumped = False
        except Exception as e:
            execution_logs.append(f"[Evolution] Error: Knowledge Evolution Agent failed: {e}")
            raise HTTPException(status_code=500, detail="Knowledge Evolution Agent failed to version knowledge base changes.")
        t4_end = time.time()
    
        # Save new playbook state
        StorageEngine.save_playbook(new_playbook)
        execution_logs.append("[Storage] Committed refined knowledge base patterns to playbook.json.")
        
        # Compile pattern stats
        discovery_meta = {
            "start_time": time.strftime("%H:%M:%S", time.localtime(t2_start)),
            "end_time": time.strftime("%H:%M:%S", time.localtime(t2_end)),
            "duration_ms": max(1, int((t2_end - t2_start) * 1000)),
            "occurrences": matched_pattern.occurrences if matched_pattern else 0,
            "win_rate": matched_pattern.win_rate if matched_pattern else 0.0,
            "average_win_r": matched_pattern.average_win_r if matched_pattern else 0.0,
            "average_loss_r": matched_pattern.average_loss_r if matched_pattern else 0.0,
            "expectancy": matched_pattern.expectancy if matched_pattern else 0.0
        }
        
        # Compile builder stats
        builder_meta = {
            "start_time": time.strftime("%H:%M:%S", time.localtime(t3_start)),
            "end_time": time.strftime("%H:%M:%S", time.localtime(t3_end)),
            "duration_ms": max(1, int((t3_end - t3_start) * 1000)),
            "old_status": old_entry.status if old_entry else "None",
            "new_status": new_entry.status if new_entry else "None",
            "confidence_level": new_entry.metrics.confidence_level if new_entry else "Low",
            "confidence_score": new_entry.metrics.confidence_score if new_entry else 0.0
        }
        
        # Compile evolution stats
        evolution_meta = {
            "start_time": time.strftime("%H:%M:%S", time.localtime(t4_start)),
            "end_time": time.strftime("%H:%M:%S", time.localtime(t4_end)),
            "duration_ms": max(1, int((t4_end - t4_start) * 1000)),
            "old_version": old_version,
            "new_version": new_version,
            "version_bumped": version_bumped
        }
        
        pipeline_meta = {
            "classifier": {
                "start_time": time.strftime("%H:%M:%S", time.localtime(t1_start)),
                "end_time": time.strftime("%H:%M:%S", time.localtime(t1_end)),
                "duration_ms": max(1, int((t1_end - t1_start) * 1000)),
                "setup_type": trade_analysis.setup_type,
                "market_structure": trade_analysis.market_structure,
                "confidence_score": trade_analysis.confidence_score
            },
            "discovery": discovery_meta,
            "builder": builder_meta,
            "evolution": evolution_meta
        }
    
        return {
            "status": "success",
            "trade_id": trade_analysis.trade_id,
            "trade_analysis": trade_analysis.model_dump(),
            "playbook_update": playbook_update.model_dump() if playbook_update else None,
            "execution_logs": execution_logs,
            "pipeline_meta": pipeline_meta
        }

# ==========================================
# PLAYBOOK LIBRARY ENDPOINTS
# ==========================================
@app.get("/api/playbook", tags=["Playbook"])
def list_playbook_entries(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Returns playbook entry rulesets. Optionally filter by status ('Draft', 'Candidate', 'Verified').
    """
    playbook = StorageEngine.load_playbook()
    if status:
        return [entry.model_dump() for entry in playbook if entry.status.lower() == status.lower()]
    return [entry.model_dump() for entry in playbook]

# ==========================================
# EVOLUTION LOG ENDPOINTS
# ==========================================
@app.get("/api/evolution", tags=["Evolution"])
def get_evolution_history() -> List[Dict[str, Any]]:
    """Returns the versioned playbook updates timeline log."""
    return [update.model_dump() for update in StorageEngine.load_evolution()]

# ==========================================
# RESEARCH & HYPOTHESES ENDPOINTS
# ==========================================
@app.get("/api/hypotheses", tags=["Hypotheses"])
def list_hypotheses() -> List[Dict[str, Any]]:
    """Returns the list of all registered market research hypotheses."""
    return [hyp.model_dump() for hyp in StorageEngine.load_hypotheses()]

@app.post("/api/hypotheses", tags=["Hypotheses"])
def create_hypothesis(
    observation: str = Body(..., embed=True, description="Raw market observation.")
) -> Dict[str, Any]:
    """
    Research Synthesizer (Lightweight Service Module).
    Ingests an observation, delegates to ResearchSynthesizerAgent to parse observation,
    extract theme, formulate hypothesis text, and save the record to hypotheses.json.
    """
    with pipeline_lock:
        try:
            new_hyp = ResearchSynthesizerAgent.synthesize_hypothesis(observation)
            
            # Save to database
            hypotheses = StorageEngine.load_hypotheses()
            hypotheses.append(new_hyp)
            StorageEngine.save_hypotheses(hypotheses)
            
            return new_hyp.model_dump()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Research Synthesizer failed: {e}")

# ==========================================
# MAINTENANCE ENDPOINTS
# ==========================================
@app.post("/api/reset", tags=["Maintenance"])
def reset_database() -> Dict[str, Any]:
    """
    Resets the database back to clean, pre-seeded decision intelligence demo data.
    """
    with pipeline_lock:
        try:
            # Clear files and seed demo data
            StorageEngine.initialize_database(force_clear=True)
            
            # Load restored record counts
            trades_count = len(StorageEngine.load_trades())
            patterns_count = len(StorageEngine.load_patterns())
            playbook_count = len(StorageEngine.load_playbook())
            evolution_count = len(StorageEngine.load_evolution())
            hypotheses_count = len(StorageEngine.load_hypotheses())
            
            return {
                "status": "success",
                "restored_records": {
                    "trades": trades_count,
                    "patterns": patterns_count,
                    "playbook": playbook_count,
                    "evolution": evolution_count,
                    "hypotheses": hypotheses_count
                }
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Database reset failed: {e}")

@app.get("/api/settings", tags=["Settings"])
def get_settings() -> Dict[str, Any]:
    """
    Returns the secure configuration summary.
    """
    try:
        return Config.get_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch settings: {e}")

@app.post("/api/settings", tags=["Settings"])
def update_settings(updates: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """
    Updates the application settings and thresholds dynamically.
    Returns the secure configuration summary.
    """
    try:
        Config.update_runtime_config(updates)
        return {
            "status": "success",
            "config": Config.get_summary()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {e}")
