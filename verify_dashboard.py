import requests
import sys

def verify_all():
    print("=" * 60)
    print("PROGRAMMATIC DASHBOARD INTEGRATION VERIFICATION")
    print("=" * 60)

    # 1. Verify backend API endpoints
    backend_url = "http://127.0.0.1:8000"
    print(f"Connecting to Backend Server at {backend_url}...")
    try:
        res = requests.get(f"{backend_url}/api/dashboard")
        if res.status_code == 200:
            print("[PASS] GET /api/dashboard is running and returned 200.")
            data = res.json()
            print(f"      Trades: {data.get('total_trades')}, Patterns: {data.get('total_setups')}, Version: {data.get('current_version')}")
        else:
            print(f"[FAIL] GET /api/dashboard returned status {res.status_code}")
            sys.exit(1)
            
        res_settings = requests.get(f"{backend_url}/api/settings")
        if res_settings.status_code == 200:
            print("[PASS] GET /api/settings (Pre-Check endpoint) is running and returned 200.")
            print(f"      Settings Summary: {res_settings.json()}")
        else:
            print(f"[FAIL] GET /api/settings returned status {res_settings.status_code}")
            sys.exit(1)
    except Exception as e:
        print(f"[FAIL] Backend server unreachable: {e}")
        sys.exit(1)

    print("-" * 60)

    # 2. Verify frontend assets served correctly
    frontend_url = "http://127.0.0.1:8080"
    print(f"Connecting to Frontend HTTP Server at {frontend_url}...")
    assets = [
        "index.html",
        "css/variables.css",
        "css/layout.css",
        "css/components.css",
        "css/pages.css",
        "css/pipeline.css",
        "css/knowledge.css",
        "js/state.js",
        "js/api.js",
        "js/router.js",
        "js/charts.js",
        "js/dashboard.js",
        "js/trade_pipeline.js",
        "js/playbook.js",
        "js/evolution.js",
        "js/hypotheses.js",
        "js/practice.js",
        "js/settings.js"
    ]
    
    all_assets_pass = True
    for asset in assets:
        try:
            res = requests.get(f"{frontend_url}/{asset}")
            if res.status_code == 200:
                print(f"[PASS] Served: /{asset} ({len(res.content)} bytes)")
            else:
                print(f"[FAIL] Failed to serve: /{asset} (Status: {res.status_code})")
                all_assets_pass = False
        except Exception as e:
            print(f"[FAIL] Error loading /{asset}: {e}")
            all_assets_pass = False

    print("=" * 60)
    if all_assets_pass:
        print("VERIFICATION RESULT: ALL PROGRAMMATIC INTEGRATION CHECKS PASSED")
        print("=" * 60)
        sys.exit(0)
    else:
        print("VERIFICATION RESULT: SOME CHECKS FAILED")
        print("=" * 60)
        sys.exit(1)

if __name__ == "__main__":
    verify_all()
