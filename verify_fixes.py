import os
import sys
import time
import json
import threading
import requests
import shutil
import random
from pathlib import Path
import concurrent.futures

# Isolate database files for fixes verification tests
os.environ["DATA_DIR"] = "fixes_verification_data"
os.environ["SIMULATION_MODE"] = "true"

# Programmatic uvicorn server thread
import uvicorn

class UvicornServer(threading.Thread):
    def __init__(self):
        super().__init__()
        config = uvicorn.Config(
            "backend.app:app", 
            host="127.0.0.1", 
            port=8011, 
            log_level="error"
        )
        self.server = uvicorn.Server(config)

    def run(self):
        self.server.run()

    def stop(self):
        self.server.should_exit = True


def test_boolean_persistence(base_url, test_dir):
    print("\n--- Test 1: Boolean Persistence ---")
    from backend.config import Config, parse_bool
    
    # 1. Test parse_bool helper directly
    assert parse_bool(True) is True
    assert parse_bool(False) is False
    assert parse_bool("true") is True
    assert parse_bool("  TRUE  ") is True
    assert parse_bool("1") is True
    assert parse_bool("yes") is True
    assert parse_bool("on") is True
    assert parse_bool("false") is False
    assert parse_bool("  FALSE  ") is False
    assert parse_bool("0") is False
    assert parse_bool("no") is False
    assert parse_bool("off") is False
    
    try:
        parse_bool("invalid_val")
        raise AssertionError("parse_bool should have raised ValueError for invalid string")
    except ValueError:
        pass

    # 2. Test settings update, save, application reload
    # Direct save and reload
    Config.update_runtime_config({"simulation_mode": "false"})
    assert Config.SIMULATION_MODE is False
    Config.load_settings()
    assert Config.SIMULATION_MODE is False

    Config.update_runtime_config({"simulation_mode": "true"})
    assert Config.SIMULATION_MODE is True
    Config.load_settings()
    assert Config.SIMULATION_MODE is True

    # 3. Test API update and reload
    res = requests.post(f"{base_url}/api/settings", json={"simulation_mode": "false"})
    assert res.status_code == 200
    assert res.json()["config"]["simulation_mode"] is False
    
    # Manual reload check
    Config.load_settings()
    assert Config.SIMULATION_MODE is False

    res = requests.post(f"{base_url}/api/settings", json={"simulation_mode": "true"})
    assert res.status_code == 200
    assert res.json()["config"]["simulation_mode"] is True
    Config.load_settings()
    assert Config.SIMULATION_MODE is True

    # 4. Critical: Test manual string write in settings.json
    settings_file = test_dir / "settings.json"
    
    # Test "false" string in JSON loads as False
    with open(settings_file, "w", encoding="utf-8") as f:
        json.dump({"simulation_mode": "false"}, f)
    Config.load_settings()
    assert Config.SIMULATION_MODE is False, "String 'false' loaded as True!"

    # Test "true" string in JSON loads as True
    with open(settings_file, "w", encoding="utf-8") as f:
        json.dump({"simulation_mode": "true"}, f)
    Config.load_settings()
    assert Config.SIMULATION_MODE is True, "String 'true' loaded as False!"
    
    print("[PASS] Test 1: Boolean Persistence matches expected behavior.")


def test_atomic_storage_reliability(test_dir):
    print("\n--- Test 2: Atomic Storage Reliability ---")
    
    from backend.storage import StorageEngine
    
    # Start baseline
    StorageEngine.initialize_database(force_clear=True)
    initial_trades = StorageEngine.load_trades()
    assert len(initial_trades) > 0, "No trades found after DB initialization."
    
    # Run 100 consecutive writes and reads
    print("Running 100 consecutive writes and reads...")
    trades_list = initial_trades.copy()
    for i in range(1, 101):
        # Modify and write
        from backend.models import TradeAnalysis
        new_trade = TradeAnalysis(
            trade_id=f"atomic_trade_{i}",
            setup_type="Momentum Continuation",
            market_structure="Strong Positive Trend",
            setup_signals=["EMA Bounce"],
            execution_r_multiple=1.5,
            is_win=True,
            strengths=["Patience"],
            weaknesses=[],
            mistakes=[],
            lessons_learned=[],
            confidence_score=75.0
        )
        trades_list.append(new_trade)
        StorageEngine.save_trades(trades_list)
        
        # Read back
        loaded = StorageEngine.load_trades()
        assert len(loaded) == len(trades_list), f"Expected {len(trades_list)} trades, got {len(loaded)}"
        assert loaded[-1].trade_id == f"atomic_trade_{i}", f"Data mismatch: {loaded[-1].trade_id} != atomic_trade_{i}"
    
    # Confirm JSON validation passes for all files
    for filename in ["trades.json", "patterns.json", "playbook.json", "evolution.json", "hypotheses.json"]:
        filepath = test_dir / filename
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert isinstance(data, list), f"Expected list in {filename}, got {type(data)}"
            
    print("[PASS] Test 2: Atomic writes verify database file integrity over 100 cycles.")


def test_concurrent_access(base_url):
    print("\n--- Test 3: Concurrent Access ---")
    from backend.storage import StorageEngine
    StorageEngine.initialize_database(force_clear=True)
    
    initial_dashboard = requests.get(f"{base_url}/api/dashboard").json()
    init_trades_count = initial_dashboard["total_trades"]
    init_hypotheses_count = initial_dashboard["hypotheses_count"]
    
    num_concurrent = 10
    
    def post_trade(idx):
        payload = {
            "journal_text": f"Concurrent log {idx}. Momentum Continuation entry, positive signals.",
            "r_multiple": 2.5 if idx % 2 == 0 else -1.0
        }
        res = requests.post(f"{base_url}/api/trades", json=payload)
        return res.status_code, res.json()

    def post_hypothesis(idx):
        payload = {
            "observation": f"Concurrent observation {idx} on relative strength and breakouts."
        }
        res = requests.post(f"{base_url}/api/hypotheses", json=payload)
        return res.status_code, res.json()

    print(f"Launching {num_concurrent} trades and {num_concurrent} hypotheses concurrently...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        trade_futures = [executor.submit(post_trade, i) for i in range(num_concurrent)]
        hyp_futures = [executor.submit(post_hypothesis, i) for i in range(num_concurrent)]
        
        trade_results = [f.result() for f in trade_futures]
        hyp_results = [f.result() for f in hyp_futures]

    # Check status codes
    assert all(code == 200 for code, _ in trade_results), f"Trade submissions failed: {trade_results}"
    assert all(code == 200 for code, _ in hyp_results), f"Hypothesis submissions failed: {hyp_results}"

    # Verify counts
    final_dashboard = requests.get(f"{base_url}/api/dashboard").json()
    final_trades_count = final_dashboard["total_trades"]
    final_hyp_count = final_dashboard["hypotheses_count"]

    assert final_trades_count == init_trades_count + num_concurrent, f"Expected {init_trades_count + num_concurrent} trades, got {final_trades_count}"
    assert final_hyp_count == init_hypotheses_count + num_concurrent, f"Expected {init_hypotheses_count + num_concurrent} hypotheses, got {final_hyp_count}"

    print("[PASS] Test 3: Concurrent access serialized correctly. Final counts match exactly.")


def test_reset_race_condition(base_url):
    print("\n--- Test 4: Reset Race Condition ---")
    
    errors = []
    def run_trades_loop(stop_event):
        idx = 0
        while not stop_event.is_set():
            try:
                payload = {
                    "journal_text": f"Race condition test trade {idx}. EMA Bounce.",
                    "r_multiple": 1.0
                }
                res = requests.post(f"{base_url}/api/trades", json=payload)
                if res.status_code != 200:
                    errors.append(f"Trade post failed with status {res.status_code}: {res.text}")
                idx += 1
                time.sleep(0.01)
            except Exception as e:
                errors.append(f"Trade post crashed: {e}")

    def run_reset_loop(stop_event):
        while not stop_event.is_set():
            try:
                res = requests.post(f"{base_url}/api/reset")
                if res.status_code != 200:
                    errors.append(f"Reset failed with status {res.status_code}: {res.text}")
                time.sleep(0.05)
            except Exception as e:
                errors.append(f"Reset crashed: {e}")

    print("Running concurrent trade submissions and database resets for 2 seconds...")
    stop_event = threading.Event()
    t_trades = threading.Thread(target=run_trades_loop, args=(stop_event,))
    t_reset = threading.Thread(target=run_reset_loop, args=(stop_event,))
    
    t_trades.start()
    t_reset.start()
    
    time.sleep(2.0)
    stop_event.set()
    
    t_trades.join()
    t_reset.join()
    
    assert len(errors) == 0, f"Found race condition errors:\n" + "\n".join(errors)
    
    # Confirm DB is still valid
    res = requests.get(f"{base_url}/api/dashboard")
    assert res.status_code == 200, f"Dashboard unreachable after race test: {res.text}"
    db_data = res.json()
    assert db_data["total_trades"] >= 10, f"Database in invalid state: trades count = {db_data['total_trades']}"
    
    print("[PASS] Test 4: Reset race conditions handled gracefully. No database corruptions or crashes.")


def main():
    print("=" * 60)
    print("RUNNING BACKEND HARDENING VERIFICATION SUITE")
    print("=" * 60)
    
    from backend.config import Config
    from backend.storage import StorageEngine
    
    test_dir = Config.DATA_DIR
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize DB
    StorageEngine.initialize_database(force_clear=True)
    
    # Start API server in background
    print("[Server] Starting background API server thread on 127.0.0.1:8011...")
    server = UvicornServer()
    server.start()
    time.sleep(2.0)  # Wait for server to bind
    
    base_url = "http://127.0.0.1:8011"
    
    success = True
    try:
        test_boolean_persistence(base_url, test_dir)
        test_atomic_storage_reliability(test_dir)
        test_concurrent_access(base_url)
        test_reset_race_condition(base_url)
    except Exception as e:
        import traceback
        traceback.print_exc()
        success = False
    finally:
        print("\nStopping background API server thread...")
        server.stop()
        server.join()
        
        # Cleanup
        if test_dir.exists():
            shutil.rmtree(test_dir)
            
    print("=" * 60)
    if success:
        print("VERIFICATION RESULT: ALL TESTS PASSED")
        print("=" * 60)
        sys.exit(0)
    else:
        print("VERIFICATION RESULT: TESTS FAILED")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
