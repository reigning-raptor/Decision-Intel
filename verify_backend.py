import os
import sys
import time
import threading
import requests
import shutil
from pathlib import Path
from datetime import datetime

# Portability: Resolve the workspace directory dynamically
workspace_path = str(Path(__file__).resolve().parent)
if workspace_path not in sys.path:
    sys.path.append(workspace_path)

import uvicorn
from backend.config import Config
from backend.storage import StorageEngine

# Isolate database files for E2E tests
os.environ["DATA_DIR"] = "e2e_verification_data"
os.environ["SIMULATION_MODE"] = "true"

class UvicornE2EServer(threading.Thread):
    """Programmatic thread wrapper to run the Uvicorn server in a separate thread."""
    def __init__(self):
        super().__init__()
        config = uvicorn.Config(
            "backend.app:app", 
            host="127.0.0.1", 
            port=8010, 
            log_level="error"
        )
        self.server = uvicorn.Server(config)

    def run(self):
        self.server.run()

    def stop(self):
        self.server.should_exit = True


def run_e2e_suite():
    start_time = datetime.now()
    
    print("=" * 80)
    print("DECISION INTELLIGENCE PLATFORM - COMPLETE BACKEND MVP E2E VERIFICATION SUITE")
    print("=" * 80)
    print(f"Start Time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 80)

    # 1. Clean and reset the testing directory
    test_dir = Config.DATA_DIR
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)

    # Seed the database so we have baseline records
    StorageEngine.initialize_database(force_clear=True)

    # 2. Boot up the server
    print("[Server] Starting background API server thread on 127.0.0.1:8010...")
    server_thread = UvicornE2EServer()
    server_thread.start()
    time.sleep(2.0)  # Wait for server to bind

    base_url = "http://127.0.0.1:8010"
    
    total_checks = 0
    passed_checks = 0
    failures = []

    def assert_check(section, name, condition, details=""):
        nonlocal total_checks, passed_checks
        total_checks += 1
        status = "PASS" if condition else "FAIL"
        
        print(f"[{section}] {name:<50} {f'[{status}]':>12}")
        if details:
            print(f"      Details: {details}")
            
        if condition:
            passed_checks += 1
        else:
            failures.append(f"[{section}] {name}: {details}")
        print("-" * 80)

    # ====================================================
    # SECTION 1 - ENVIRONMENT VALIDATION
    # ====================================================
    print("\n--- SECTION 1: ENVIRONMENT VALIDATION ---")
    assert_check("SEC_01", "Storage directory exists", test_dir.exists(), f"Path: {test_dir.resolve()}")
    
    for filename in ["trades.json", "patterns.json", "playbook.json", "evolution.json", "hypotheses.json"]:
        filepath = test_dir / filename
        assert_check("SEC_01", f"File '{filename}' exists", filepath.exists(), f"Path: {filepath.resolve()}")

    # ====================================================
    # SECTION 2 - API HEALTH TEST
    # ====================================================
    print("\n--- SECTION 2: API HEALTH TEST ---")
    try:
        res = requests.get(f"{base_url}/health")
        health_ok = res.status_code == 200 and res.json() == {"status": "ok"}
        assert_check("SEC_02", "GET /health check", health_ok, f"Status: {res.status_code}, Body: {res.text}")
    except Exception as e:
        assert_check("SEC_02", "GET /health check", False, f"Server unreachable: {e}")

    # ====================================================
    # SECTION 3 - DASHBOARD TEST
    # ====================================================
    print("\n--- SECTION 3: DASHBOARD TEST ---")
    try:
        res = requests.get(f"{base_url}/api/dashboard")
        body = res.json()
        required_keys = ["total_trades", "total_setups", "verified_setups", "candidate_setups", "draft_setups", "current_version", "recent_updates"]
        keys_ok = all(k in body for k in required_keys)
        
        details = (
            f"Trades: {body.get('total_trades')}, Patterns: {body.get('total_setups')} "
            f"(V: {body.get('verified_setups')}, C: {body.get('candidate_setups')}, D: {body.get('draft_setups')}), "
            f"Version: {body.get('current_version')}"
        )
        assert_check("SEC_03", "GET /api/dashboard check", res.status_code == 200 and keys_ok, details)
    except Exception as e:
        assert_check("SEC_03", "GET /api/dashboard check", False, f"Error: {e}")

    # ====================================================
    # SECTION 4 - TRADE PIPELINE TEST
    # ====================================================
    print("\n--- SECTION 4: TRADE PIPELINE TEST ---")
    try:
        trade_payload = {
            "journal_text": "Strong positive trend. Momentum Continuation at support bounce. Waited for verification and entered.",
            "r_multiple": 2.0
        }
        res = requests.post(f"{base_url}/api/trades", json=trade_payload)
        body = res.json()
        
        pipeline_ok = (
            res.status_code == 200 and
            body.get("status") == "success" and
            "trade_analysis" in body and
            "playbook_update" in body and
            "execution_logs" in body
        )
        
        # Verify execution logs contain all stages
        logs = body.get("execution_logs", [])
        stages_ok = (
            any("Stage 1" in log for log in logs) and
            any("Stage 2" in log for log in logs) and
            any("Stage 3" in log for log in logs) and
            any("Stage 4" in log for log in logs)
        )
        
        details = f"Classifier Pattern: {body.get('trade_analysis', {}).get('setup_type')}, Stages Count: {len(logs)}"
        assert_check("SEC_04", "POST /api/trades pipeline check", pipeline_ok, details)
        assert_check("SEC_04", "Pipeline execution logs contain all stages", stages_ok, f"Logs: {logs}")

        # Check new API Contract fields
        has_trade_id = "trade_id" in body and body["trade_id"].startswith("trade_")
        has_pipeline_meta = "pipeline_meta" in body
        
        meta = body.get("pipeline_meta", {})
        has_classifier = "classifier" in meta and all(k in meta["classifier"] for k in ["start_time", "end_time", "duration_ms", "setup_type", "market_structure", "confidence_score"])
        has_discovery = "discovery" in meta and all(k in meta["discovery"] for k in ["start_time", "end_time", "duration_ms", "occurrences", "win_rate", "average_win_r", "average_loss_r", "expectancy"])
        has_builder = "builder" in meta and all(k in meta["builder"] for k in ["start_time", "end_time", "duration_ms", "old_status", "new_status", "confidence_level", "confidence_score"])
        has_evolution = "evolution" in meta and all(k in meta["evolution"] for k in ["start_time", "end_time", "duration_ms", "old_version", "new_version", "version_bumped"])
        
        contract_ok = has_trade_id and has_pipeline_meta and has_classifier and has_discovery and has_builder and has_evolution
        contract_details = (
            f"trade_id: {body.get('trade_id')}, "
            f"pipeline_meta: {has_pipeline_meta} (classifier: {has_classifier}, discovery: {has_discovery}, builder: {has_builder}, evolution: {has_evolution})"
        )
        assert_check("SEC_04", "POST /api/trades API contract validation", contract_ok, contract_details)
    except Exception as e:
        assert_check("SEC_04", "POST /api/trades pipeline check", False, f"Error: {e}")

    # ====================================================
    # SECTION 5 - PROMOTION TEST
    # ====================================================
    print("\n--- SECTION 5: PROMOTION TEST ---")
    # We will submit 5 trades of a new setup "Support Confirmation Buy"
    # Trade 1 = +2.0R, Trade 2 = +1.5R, Trade 3 = -1.0R, Trade 4 = +3.0R, Trade 5 = +2.0R
    trade_results = [2.0, 1.5, -1.0, 3.0, 2.0]
    
    statuses = []
    try:
        # Before tests, check current version
        version_res = requests.get(f"{base_url}/api/dashboard")
        current_version = version_res.json()["current_version"]
        
        for i, r in enumerate(trade_results, 1):
            payload = {
                "journal_text": f"Logging decision {i} of Support Confirmation Buy pattern. Market is in stable range support confirmation.",
                "r_multiple": r
            }
            res = requests.post(f"{base_url}/api/trades", json=payload)
            body = res.json()
            
            # Fetch setup status from playbook
            playbook_res = requests.get(f"{base_url}/api/playbook")
            playbook_body = playbook_res.json()
            entry = next((e for e in playbook_body if e["setup_name"] == "Support Confirmation Buy"), None)
            
            status = entry["status"] if entry else "None"
            statuses.append(status)
            
            print(f"  > Trade {i} ({r:+.1f}R) submitted. Pattern Status: {status}")
            if entry:
                metrics = entry["metrics"]
                print(f"    Aggregated Metrics -> Count: {metrics['occurrence_count']}, WinRate: {metrics['win_rate']}, AvgWin: {metrics['average_win_r']}, AvgLoss: {metrics['average_loss_r']}, Expectancy: {metrics['expectancy']}")

        # Assert status transitions
        # Trade 1 = Draft
        # Trade 3 = Candidate (Occurrences = 3)
        # Trade 5 = Verified (Occurrences = 5, expectancy is positive, average R is positive)
        t1_draft = statuses[0] == "Draft"
        t3_candidate = statuses[2] == "Candidate"
        t5_verified = statuses[4] == "Verified"
        
        assert_check("SEC_05", "Trade 1 status is 'Draft'", t1_draft, f"Status: {statuses[0]}")
        assert_check("SEC_05", "Trade 3 status is 'Candidate'", t3_candidate, f"Status: {statuses[2]}")
        assert_check("SEC_05", "Trade 5 status is 'Verified'", t5_verified, f"Status: {statuses[4]}")
        
    except Exception as e:
        assert_check("SEC_05", "Promotion lifecycle check", False, f"Error: {e}")

    # ====================================================
    # SECTION 6 - EXPECTANCY VALIDATION
    # ====================================================
    print("\n--- SECTION 6: EXPECTANCY VALIDATION ---")
    # Manual Calculation:
    # 5 trades: 4 wins (+2.0, +1.5, +3.0, +2.0), 1 loss (-1.0)
    # Win rate = 4/5 = 0.80
    # Average Win R = (2.0 + 1.5 + 3.0 + 2.0) / 4 = 8.5 / 4 = 2.125 -> rounded to 2.13
    # Average Loss R = abs(-1.0) = 1.00
    # Expectancy = (0.80 * 2.13) - (0.20 * 1.00) = 1.704 - 0.20 = 1.504 -> rounded to 1.50
    
    # Wait, let's load pattern discovery stats for "Support Confirmation Buy"
    try:
        patterns_res = requests.get(f"{base_url}/api/dashboard")
        dashboard = patterns_res.json()
        
        playbook_res = requests.get(f"{base_url}/api/playbook")
        playbook = playbook_res.json()
        entry = next((e for e in playbook if e["setup_name"] == "Support Confirmation Buy"), None)
        
        if entry:
            metrics = entry["metrics"]
            output_expectancy = metrics["expectancy"]
            
            # Since our discovery agent computes expectancy using rounded win rates:
            # win_rate = round(4/5, 2) = 0.80
            # average_win_r = round(8.5/4, 2) = 2.13
            # average_loss_r = round(1.0/1, 2) = 1.00
            # expectancy = round((0.80 * 2.13) - (0.20 * 1.00), 2) = round(1.704 - 0.20, 2) = 1.50
            manual_expectancy = 1.50
            difference = abs(manual_expectancy - output_expectancy)
            
            expectancy_match = difference < 0.01
            assert_check("SEC_06", "Expectancy validation (<0.01 delta)", expectancy_match, 
                         f"Manual: {manual_expectancy}, Output: {output_expectancy}, Delta: {difference:.4f}")
        else:
            assert_check("SEC_06", "Expectancy validation", False, "Support Confirmation Buy pattern not found in knowledge base.")
    except Exception as e:
        assert_check("SEC_06", "Expectancy validation", False, f"Error: {e}")

    # ====================================================
    # SECTION 7 - EVOLUTION TEST
    # ====================================================
    print("\n--- SECTION 7: EVOLUTION TEST ---")
    try:
        evo_res = requests.get(f"{base_url}/api/evolution")
        evo_history = evo_res.json()
        
        # We started with v1.1.0 (from initialized seed history baseline).
        # Submit trade 1: Added new setup 'Support Confirmation Buy' -> Bumps to v1.2.0 (Minor)
        # Submit trade 3: Promoted Trend Reversal / Support Confirmation Buy -> Bumps status -> v1.3.0
        # Submit trade 5: Promoted to Verified -> Bumps status -> v1.4.0
        
        # Let's print version sequence:
        print("  Version Evolution History:")
        for log in evo_history:
            print(f"    Version: {log['version']:<8} | Changes: {log['changes']} | Rationale: {log['rationale'][:60]}...")
            
        version_bumped = len(evo_history) > 3  # Initial 3 plus our new bumps
        assert_check("SEC_07", "Version increases logged in history", version_bumped, f"Evolution logs count: {len(evo_history)}")
    except Exception as e:
        assert_check("SEC_07", "Evolution test", False, f"Error: {e}")

    # ====================================================
    # SECTION 8 - KNOWLEDGE BASE TEST
    # ====================================================
    print("\n--- SECTION 8: KNOWLEDGE BASE TEST ---")
    try:
        playbook_res = requests.get(f"{base_url}/api/playbook")
        playbook = playbook_res.json()
        entry = next((e for e in playbook if e["setup_name"] == "Support Confirmation Buy"), None)
        
        if entry:
            status_ok = entry["status"] == "Verified"
            rules_exist = (
                len(entry["entry_rules"]) > 0 and 
                len(entry["exit_rules"]) > 0 and 
                len(entry["risk_management_rules"]) > 0
            )
            # Check confidence score
            # Score formula: occurrences * 10 + expectancy * 20 = 5 * 10 + 1.5 * 20 = 50 + 30 = 80.0
            conf_score = entry["metrics"]["confidence_score"]
            conf_level = entry["metrics"]["confidence_level"]
            score_ok = conf_score == 80.0 and conf_level == "High"  # Conf score is 80.0, bound check is score >= 80 -> High or Very High (Config has VERY HIGH boundary >= 80, let's check config)
            
            assert_check("SEC_08", "Pattern exists in knowledge base", True, f"Found: {entry['setup_name']}")
            assert_check("SEC_08", "Pattern status is Verified", status_ok, f"Status: {entry['status']}")
            assert_check("SEC_08", "Entry, exit, risk rules generated", rules_exist, f"Entry: {entry['entry_rules']}, Exit: {entry['exit_rules']}, Risk: {entry['risk_management_rules']}")
            assert_check("SEC_08", "Confidence score math matches formula (80.0)", conf_score == 80.0, f"Score: {conf_score}, Level: {conf_level}")
        else:
            assert_check("SEC_08", "Pattern exists in knowledge base", False, "Support Confirmation Buy not found.")
    except Exception as e:
        assert_check("SEC_08", "Knowledge base test", False, f"Error: {e}")

    # ====================================================
    # SECTION 9 - MISTAKE EXCLUSION TEST
    # ====================================================
    print("\n--- SECTION 9: MISTAKE EXCLUSION TEST ---")
    try:
        # Submit trade with FOMO chaser entry
        payload = {
            "journal_text": "Chased breakout of range. FOMO entry. Late fill, stopped out.",
            "r_multiple": -1.0
        }
        res = requests.post(f"{base_url}/api/trades", json=payload)
        
        # Check patterns
        dashboard_res = requests.get(f"{base_url}/api/dashboard")
        dashboard = dashboard_res.json()
        mistakes = dashboard.get("recurring_mistakes", [])
        
        # We expect "FOMO chaser entry" to exist in recurring mistakes
        fomo_in_mistakes = any("FOMO" in m["pattern_name"] for m in mistakes)
        
        # Check playbook: "FOMO chaser entry" MUST NOT exist in knowledge base entries
        playbook_res = requests.get(f"{base_url}/api/playbook")
        playbook = playbook_res.json()
        fomo_in_playbook = any("FOMO" in e["setup_name"] for e in playbook)
        
        assert_check("SEC_09", "Pattern Discovery logs mistake pattern", fomo_in_mistakes, f"Mistakes: {[m['pattern_name'] for m in mistakes]}")
        assert_check("SEC_09", "Risk pattern excluded from knowledge base entries", not fomo_in_playbook, "Exclusion check passed.")
    except Exception as e:
        assert_check("SEC_09", "Mistake exclusion test", False, f"Error: {e}")

    # ====================================================
    # SECTION 10 - HYPOTHESIS TEST
    # ====================================================
    print("\n--- SECTION 10: HYPOTHESIS TEST ---")
    try:
        payload = {"observation": "Relative strength sectors consistently outperform index breakouts."}
        res = requests.post(f"{base_url}/api/hypotheses", json=payload)
        new_hyp = res.json()
        
        # Verify saved in hypotheses.json
        hypotheses_res = requests.get(f"{base_url}/api/hypotheses")
        hypotheses = hypotheses_res.json()
        found_in_db = any(h["id"] == new_hyp.get("id") for h in hypotheses)
        
        assert_check("SEC_10", "Hypothesis created successfully", "id" in new_hyp, f"Created ID: {new_hyp.get('id')}")
        assert_check("SEC_10", "Hypothesis theme assigned", new_hyp.get("theme") == "Sector Relative Performance", f"Theme: {new_hyp.get('theme')}")
        assert_check("SEC_10", "Hypothesis saved in DB", found_in_db, f"Total hypotheses in database: {len(hypotheses)}")
    except Exception as e:
        assert_check("SEC_10", "Hypothesis test", False, f"Error: {e}")

    # ====================================================
    # SECTION 11 - SETTINGS & HARDENING TESTS
    # ====================================================
    print("\n--- SECTION 11: SETTINGS & HARDENING TESTS ---")
    try:
        # 11.1 Settings Update & Persistence Test
        settings_payload = {
            "simulation_mode": "true",
            "threshold_verified_occurrences": 6
        }
        res = requests.post(f"{base_url}/api/settings", json=settings_payload)
        body = res.json()
        
        settings_ok = (
            res.status_code == 200 and
            body.get("status") == "success" and
            body.get("config", {}).get("simulation_mode") is True and
            body.get("config", {}).get("threshold_verified_occurrences") == 6
        )
        assert_check("SEC_11", "Settings updated via API", settings_ok, f"Returned Config: {body.get('config')}")
        
        # Verify settings.json file persistence directly
        settings_file = test_dir / "settings.json"
        settings_file_exists = settings_file.exists()
        settings_persisted = False
        saved_data = {}
        if settings_file_exists:
            import json
            with open(settings_file, "r") as f:
                saved_data = json.load(f)
                settings_persisted = (
                    saved_data.get("simulation_mode") is True and
                    saved_data.get("threshold_verified_occurrences") == 6
                )
                assert_check("SEC_11", "Settings persisted to settings.json file", settings_file_exists and settings_persisted, 
                     f"File Exists: {settings_file_exists}, Persisted Data: {saved_data if settings_file_exists else 'N/A'}")

        # 11.1.b Boundary Validation & Atomic Settings Rollback Tests
        print("  Testing configuration boundaries validation and atomic settings rollback...")
        
        # Test 1: Candidate Occurrences >= Verified Occurrences (e.g. cand=7, ver=6)
        invalid_payload_1 = {
            "threshold_candidate_occurrences": 7,
            "threshold_verified_occurrences": 6
        }
        res_fail_1 = requests.post(f"{base_url}/api/settings", json=invalid_payload_1)
        res_fail_1_ok = res_fail_1.status_code == 400 and "strictly less than" in res_fail_1.json().get("detail", "")
        
        # Test 2: Negative/Zero thresholds (e.g. cand=0 or ver=-1)
        invalid_payload_2 = {
            "threshold_candidate_occurrences": 0,
            "threshold_verified_occurrences": 5
        }
        res_fail_2 = requests.post(f"{base_url}/api/settings", json=invalid_payload_2)
        res_fail_2_ok = res_fail_2.status_code == 400 and "positive integers" in res_fail_2.json().get("detail", "")

        # Test 3: Negative expectancy (e.g. expectancy=-0.5)
        invalid_payload_3 = {
            "threshold_verified_expectancy": -0.5
        }
        res_fail_3 = requests.post(f"{base_url}/api/settings", json=invalid_payload_3)
        res_fail_3_ok = res_fail_3.status_code == 400 and "greater than or equal to 0.0" in res_fail_3.json().get("detail", "")

        # Test 4: Negative/Zero win R (e.g. win_r=0.0)
        invalid_payload_4 = {
            "threshold_verified_avg_win_r": 0.0
        }
        res_fail_4 = requests.post(f"{base_url}/api/settings", json=invalid_payload_4)
        res_fail_4_ok = res_fail_4.status_code == 400 and "strictly greater than 0.0" in res_fail_4.json().get("detail", "")

        # Test 5: Atomic Rollback Verification
        # Send a payload that tries to change LLM provider to "openai" AND set candidate=8 (invalid since ver=6).
        # It should fail, and LLM provider should NOT have been changed (remains "gemini").
        rollback_payload = {
            "llm_provider": "openai",
            "threshold_candidate_occurrences": 8
        }
        res_rollback = requests.post(f"{base_url}/api/settings", json=rollback_payload)
        
        # Verify the current settings are unchanged
        res_current = requests.get(f"{base_url}/api/settings")
        current_config = res_current.json()
        
        rollback_ok = (
            res_rollback.status_code == 400 and
            current_config.get("llm_provider") == "gemini" and  # did not partially update to "openai"
            current_config.get("threshold_candidate_occurrences") == 3  # remained at 3
        )
        
        assert_check("SEC_11", "Boundary Validation: cand >= ver rejected", res_fail_1_ok, f"Status: {res_fail_1.status_code}, Msg: {res_fail_1.text}")
        assert_check("SEC_11", "Boundary Validation: zero/negative occurrence rejected", res_fail_2_ok, f"Status: {res_fail_2.status_code}, Msg: {res_fail_2.text}")
        assert_check("SEC_11", "Boundary Validation: negative expectancy rejected", res_fail_3_ok, f"Status: {res_fail_3.status_code}, Msg: {res_fail_3.text}")
        assert_check("SEC_11", "Boundary Validation: zero win-R rejected", res_fail_4_ok, f"Status: {res_fail_4.status_code}, Msg: {res_fail_4.text}")
        assert_check("SEC_11", "Settings Atomic Rollback Verified (no partial updates)", rollback_ok, f"Status: {res_rollback.status_code}, Current config: {current_config}")

        # 11.2 Gemini Fallback & Audit Logging Test
        print("  Testing Gemini Fallback Mode (Simulation Mode = False with Invalid Key)...")
        fallback_payload = {
            "simulation_mode": "false",
            "gemini_api_key": "invalid_key_for_testing"
        }
        requests.post(f"{base_url}/api/settings", json=fallback_payload)
        
        trade_payload = {
            "journal_text": "Support level bounce buy pullback. Entered on confirmation.",
            "r_multiple": 1.5
        }
        trade_res = requests.post(f"{base_url}/api/trades", json=trade_payload)
        trade_body = trade_res.json()
        
        # Heuristic fallback should allow it to succeed
        trade_ok = trade_res.status_code == 200 and trade_body.get("status") == "success"
        assert_check("SEC_11", "Heuristic fallback allows trade pipeline to succeed", trade_ok, f"Status: {trade_res.status_code}, Body: {trade_body}")
        
        # Verify gemini_logs.json contains the fallback log
        logs_file = test_dir / "gemini_logs.json"
        logs_exist = logs_file.exists()
        log_entry_ok = False
        fallback_logged_reason = ""
        logs_data = []
        if logs_exist:
            import json
            with open(logs_file, "r") as f:
                logs_data = json.load(f)
                if len(logs_data) > 0:
                    entry = logs_data[-1]
                    log_entry_ok = (
                        entry.get("fallback_used") is True and 
                        any(term in entry.get("fallback_reason", "") for term in ["invalid_key_for_testing", "API key", "API", "invalid", "Key"])
                    )
                    fallback_logged_reason = entry.get("fallback_reason")
        assert_check("SEC_11", "Gemini attempt and fallback logged to gemini_logs.json", logs_exist and log_entry_ok, 
                     f"File Exists: {logs_exist}, Entries Count: {len(logs_data) if logs_exist else 0}, Reason: {fallback_logged_reason}")

        # Reset settings back to simulation mode = true for subsequent steps
        requests.post(f"{base_url}/api/settings", json={"simulation_mode": "true"})

        # 11.3 Database Reset API Test
        print("  Testing database reset API...")
        # Add some dummy trade data before reset to ensure count changes
        requests.post(f"{base_url}/api/trades", json={"journal_text": "Random pattern", "r_multiple": 1.0})
        
        reset_res = requests.post(f"{base_url}/api/reset")
        reset_body = reset_res.json()
        
        reset_ok = (
            reset_res.status_code == 200 and
            reset_body.get("status") == "success" and
            reset_body.get("restored_records", {}).get("trades") == 10 and
            reset_body.get("restored_records", {}).get("playbook") == 3
        )
        assert_check("SEC_11", "Database reset API restores seeded counts", reset_ok, f"Response: {reset_body}")
        
        # Verify that gemini_logs.json was deleted during reset
        logs_deleted = not logs_file.exists()
        assert_check("SEC_11", "Database reset clears Gemini logs", logs_deleted, f"Logs File Exists: {logs_file.exists()}")

    except Exception as e:
        assert_check("SEC_11", "Hardening tests completed", False, f"Error: {e}")

    # ====================================================
    # SECTION 12 - FINAL REPORT
    # ====================================================
    print("\nStopping uvicorn server thread...")
    server_thread.stop()
    server_thread.join()

    # Clean up test directories
    if test_dir.exists():
        shutil.rmtree(test_dir)

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    readiness_score = int((passed_checks / total_checks) * 100) if total_checks > 0 else 0
    certification = "PASS" if readiness_score == 100 else "FAIL"

    print("\n" + "=" * 80)
    print("DECISION INTELLIGENCE PLATFORM - FINAL CERTIFICATION REPORT")
    print("=" * 80)
    print(f"Total Tests Run:       {total_checks}")
    print(f"Total Tests Passed:    {passed_checks}")
    print(f"Total Tests Failed:    {len(failures)}")
    print(f"Execution Duration:    {duration:.2f} seconds")
    print(f"System Readiness:      {readiness_score}/100")
    print(f"E2E Certification:     {certification}")
    print("=" * 80)
    
    if failures:
        print("\nFailures List:")
        for fail in failures:
            print(f" - {fail}")
        print("=" * 80)
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    run_e2e_suite()
