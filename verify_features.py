# ============================================================
# PiracyGuard AI - Feature Verification Script
# File: verify_features.py
# Purpose: Verify all features are working
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

import os
import sys
import json
import requests
from datetime import datetime

BACKEND_URL = "http://localhost:8000"

def check_file(filepath, description):
    exists = os.path.exists(filepath)
    status = "PASS" if exists else "FAIL"
    size   = (
        os.path.getsize(filepath)
        if exists else 0
    )
    print(
        f"  {description:<40} : "
        f"{status} ({size} bytes)"
    )
    return exists

def check_code_in_file(filepath, search_term, description):
    try:
        if not os.path.exists(filepath):
            print(
                f"  {description:<40} : FAIL (file missing)"
            )
            return False
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        found  = search_term in content
        status = "PASS" if found else "FAIL"
        print(f"  {description:<40} : {status}")
        return found
    except Exception as e:
        print(
            f"  {description:<40} : FAIL ({e})"
        )
        return False

def check_endpoint(url, description):
    try:
        r      = requests.get(url, timeout=3)
        passed = r.status_code == 200
        status = "PASS" if passed else f"FAIL ({r.status_code})"
        print(f"  {description:<40} : {status}")
        return passed
    except Exception as e:
        print(
            f"  {description:<40} : FAIL ({e})"
        )
        return False

def check_import(module_path, class_name, description):
    try:
        sys.path.insert(0, ".")
        parts  = module_path.split(".")
        module = __import__(
            module_path, fromlist=[class_name]
        )
        obj    = getattr(module, class_name)
        print(f"  {description:<40} : PASS")
        return True
    except Exception as e:
        print(
            f"  {description:<40} : FAIL ({e})"
        )
        return False

def main():
    print()
    print("=" * 60)
    print("  PiracyGuard AI - Complete Feature Verification")
    print("=" * 60)
    print(
        f"  Running at: "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    print()

    results = {}

    print("[ FILE CHECKS ]")
    results["auto_detector.py"] = check_file(
        "security/auto_detector.py",
        "Auto Detector file"
    )
    results["email_alerts.py"] = check_file(
        "security/email_alerts.py",
        "Email Alerts file"
    )
    results["dashboard.py"] = check_file(
        "frontend/dashboard.py",
        "Dashboard file"
    )
    results["backend_app.py"] = check_file(
        "backend/app.py",
        "Backend app file"
    )
    results["model_pkl"] = check_file(
        "model/piracy_model.pkl",
        "ML Model file"
    )

    print()
    print("[ CODE CHECKS ]")
    results["realtime_nav"] = check_code_in_file(
        "frontend/dashboard.py",
        "Real-Time Monitor",
        "Real-Time Monitor in navigation"
    )
    results["realtime_func"] = check_code_in_file(
        "frontend/dashboard.py",
        "show_realtime_page",
        "show_realtime_page function"
    )
    results["realtime_endpoint"] = check_code_in_file(
        "backend/app.py",
        "/api/realtime/status",
        "Realtime status endpoint"
    )
    results["threats_endpoint"] = check_code_in_file(
        "backend/app.py",
        "/api/threats/live",
        "Live threats endpoint"
    )
    results["autodetector_class"] = check_code_in_file(
        "security/auto_detector.py",
        "class AutoDetector",
        "AutoDetector class"
    )
    results["email_func"] = check_code_in_file(
        "security/email_alerts.py",
        "def send_email",
        "send_email function"
    )

    print()
    print("[ API CHECKS ]")
    results["health_api"] = check_endpoint(
        f"{BACKEND_URL}/api/health",
        "Health endpoint"
    )
    results["stats_api"] = check_endpoint(
        f"{BACKEND_URL}/api/stats",
        "Stats endpoint"
    )
    results["realtime_api"] = check_endpoint(
        f"{BACKEND_URL}/api/realtime/status",
        "Realtime status API"
    )
    results["threats_api"] = check_endpoint(
        f"{BACKEND_URL}/api/threats/live",
        "Live threats API"
    )

    print()
    print("[ IMPORT CHECKS ]")
    results["autodetector_import"] = check_import(
        "security.auto_detector",
        "AutoDetector",
        "AutoDetector imports OK"
    )
    results["email_import"] = check_import(
        "security.email_alerts",
        "send_email",
        "Email alerts imports OK"
    )

    print()
    print("=" * 60)
    print("  VERIFICATION SUMMARY")
    print("=" * 60)

    total  = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed

    for check, result in results.items():
        icon   = "PASS" if result else "FAIL"
        clean  = check.replace("_", " ").title()
        print(f"  {clean:<40} : {icon}")

    print()
    print(f"  Total  : {total}")
    print(f"  Passed : {passed}")
    print(f"  Failed : {failed}")
    print()

    if failed == 0:
        print("  ALL FEATURES VERIFIED AND WORKING")
    else:
        print(
            f"  {failed} FEATURE(S) NEED ATTENTION"
        )
        print()
        print("  HOW TO FIX:")
        if not results.get("auto_detector.py"):
            print(
                "  - Save security/auto_detector.py"
                " from Blackbox output"
            )
        if not results.get("realtime_nav"):
            print(
                "  - Add Real-Time Monitor to"
                " dashboard navigation"
            )
        if not results.get("realtime_api"):
            print(
                "  - Restart backend:"
                " python backend/app.py"
            )
        if not results.get("autodetector_import"):
            print(
                "  - Install psutil:"
                " pip install psutil"
            )
    print("=" * 60)
    print()

if __name__ == "__main__":
    main()

