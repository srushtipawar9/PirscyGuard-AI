# ============================================================
# PiracyGuard AI - Emergency Fix Script
# File: emergency_fix.py  
# Purpose: Fix all issues in one run
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

from datetime import datetime
import numpy as np
import pickle
import json
import os
import sys
import subprocess
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

FEATURE_NAMES = [
    "cracked_file_detected",
    "license_invalid",
    "hardware_id_match",
    "debugger_detected",
    "multiple_instances",
    "failed_activations",
    "payment_verified"
]

MODEL_DIR   = "model"
MODEL_PATH  = "model/piracy_model.pkl"
SCALER_PATH = "model/scaler.pkl"
FEAT_PATH   = "model/features.json"

def step1_check_current_model():
    print("\n[STEP 1] Checking current model files...")
    results = {}
    for path in [MODEL_PATH, SCALER_PATH, FEAT_PATH]:
        exists = os.path.exists(path)
        size   = os.path.getsize(path) if exists else 0
        results[path] = {"exists": exists, "size": size}
        status = f"EXISTS ({size} bytes)" if exists else "MISSING"
        print(f"  {path}: {status}")
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, "rb") as f:
                obj = pickle.load(f)
            print(f"  Current model type: {type(obj).__name__}")
            print(f"  Has predict method: {hasattr(obj, 'predict')}")
            if isinstance(obj, dict):
                print("  STATUS: WRONG - saved as dict, needs fix")
            else:
                print("  STATUS: CORRECT - proper sklearn object")
        except Exception as e:
            print(f"  ERROR reading model: {e}")
    return results

def step2_generate_training_data():
    print("\n[STEP 2] Generating training data...")
    np.random.seed(42)
    legit_samples = []
    for i in range(500):
        sample = [
            np.random.choice([0, 1], p=[0.95, 0.05]),
            np.random.choice([0, 1], p=[0.98, 0.02]),
            np.random.choice([0, 1], p=[0.05, 0.95]),
            np.random.choice([0, 1], p=[0.97, 0.03]),
            np.random.choice([0, 1], p=[0.95, 0.05]),
            float(np.random.randint(0, 5)),
            np.random.choice([0, 1], p=[0.03, 0.97]),
        ]
        legit_samples.append(sample)
    pirate_samples = []
    for i in range(500):
        sample = [
            np.random.choice([0, 1], p=[0.15, 0.85]),
            np.random.choice([0, 1], p=[0.10, 0.90]),
            np.random.choice([0, 1], p=[0.85, 0.15]),
            np.random.choice([0, 1], p=[0.30, 0.70]),
            np.random.choice([0, 1], p=[0.25, 0.75]),
            float(np.random.randint(50, 500)),
            np.random.choice([0, 1], p=[0.95, 0.05]),
        ]
        pirate_samples.append(sample)
    X = np.array(legit_samples + pirate_samples, dtype=float)
    y = np.array([0] * 500 + [1] * 500)
    idx = np.random.permutation(len(X))
    X, y = X[idx], y[idx]
    print(f"  Generated {len(X)} samples")
    print(f"  Shape: {X.shape}")
    print(f"  Features: {FEATURE_NAMES}")
    return X, y

def step3_train_model(X, y):
    print("\n[STEP 3] Training model...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"  Train: {len(X_train)} Test: {len(X_test)}")
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)
    print(f"  Scaler type: {type(scaler).__name__}")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight="balanced"
    )
    model.fit(X_train_s, y_train)
    print(f"  Model type: {type(model).__name__}")
    acc = accuracy_score(y_test, model.predict(X_test_s))
    print(f"  Accuracy: {acc * 100:.2f}%")
    assert hasattr(model, "predict"),   "model has no predict"
    assert hasattr(scaler, "transform"), "scaler has no transform"
    assert not isinstance(model, dict),  "model is a dict - WRONG"
    assert not isinstance(scaler, dict), "scaler is a dict - WRONG"
    return model, scaler, acc

def step4_save_files(model, scaler, acc):
    print("\n[STEP 4] Saving files...")
    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    saved_size = os.path.getsize(MODEL_PATH)
    print(f"  Saved {MODEL_PATH} ({saved_size} bytes)")
    with open(SCALER_PATH, "wb") as f:
        pickle.dump(scaler, f)
    saved_size = os.path.getsize(SCALER_PATH)
    print(f"  Saved {SCALER_PATH} ({saved_size} bytes)")
    config = {
        "feature_names" : FEATURE_NAMES,
        "n_features"    : len(FEATURE_NAMES),
        "model_type"    : type(model).__name__,
        "scaler_type"   : type(scaler).__name__,
        "accuracy"      : round(acc * 100, 2),
        "version"       : "2.0",
        "trained_at"    : datetime.now().isoformat()
    }
    with open(FEAT_PATH, "w") as f:
        json.dump(config, f, indent=2)
    print(f"  Saved {FEAT_PATH}")
    print(f"  Config: {json.dumps(config, indent=4)}")

def step5_verify_saved_files():
    print("\n[STEP 5] Verifying saved files...")
    all_ok = True
    with open(MODEL_PATH, "rb") as f:
        loaded_model = pickle.load(f)
    if isinstance(loaded_model, dict):
        print("  FAIL: model is still a dict")
        all_ok = False
    elif not hasattr(loaded_model, "predict"):
        print("  FAIL: model has no predict method")
        all_ok = False
    else:
        print(f"  Model: {type(loaded_model).__name__} - OK")
    with open(SCALER_PATH, "rb") as f:
        loaded_scaler = pickle.load(f)
    if isinstance(loaded_scaler, dict):
        print("  FAIL: scaler is still a dict")
        all_ok = False
    elif not hasattr(loaded_scaler, "transform"):
        print("  FAIL: scaler has no transform method")
        all_ok = False
    else:
        print(f"  Scaler: {type(loaded_scaler).__name__} - OK")
    with open(FEAT_PATH, "r") as f:
        feat_config = json.load(f)
    if feat_config.get("n_features") != 7:
        print("  FAIL: wrong number of features")
        all_ok = False
    elif feat_config.get("model_type") != "RandomForestClassifier":
        print("  FAIL: wrong model type in features.json")
        all_ok = False
    else:
        print(f"  Features: {feat_config['feature_names']} - OK")
        print(f"  Accuracy: {feat_config['accuracy']}% - OK")
    return all_ok, loaded_model, loaded_scaler

def step6_test_predictions(model, scaler):
    print("\n[STEP 6] Testing predictions...")
    test_cases = [
        ([1, 1, 0, 1, 1, 300, 0], "Pirate User",     1),
        ([0, 0, 1, 0, 0, 0,   1], "Legitimate User", 0),
    ]
    all_pass = True
    for features, label, expected in test_cases:
        arr    = np.array(features, dtype=float).reshape(1, -1)
        scaled = scaler.transform(arr)
        pred   = model.predict(scaled)[0]
        proba  = model.predict_proba(scaled)[0]
        conf   = max(proba) * 100
        result = "PIRACY DETECTED" if pred == 1 else "LEGITIMATE USER"
        status = "PASS" if pred == expected else "FAIL"
        print(f"  {label}: {result} ({conf:.1f}%) - {status}")
        if pred != expected:
            all_pass = False
    return all_pass

def step7_print_final_summary(verify_ok, predict_ok):
    print("\n" + "=" * 55)
    print("  PIRACYGUARD AI - EMERGENCY FIX SUMMARY")
    print("=" * 55)
    checks = {
        "Model saved as RandomForestClassifier" : verify_ok,
        "Scaler saved as StandardScaler"        : verify_ok,
        "Features.json has 7 features"          : verify_ok,
        "Predictions working correctly"         : predict_ok,
    }
    all_pass = True
    for check, passed in checks.items():
        icon = "PASS" if passed else "FAIL"
        print(f"  {check:<40} : {icon}")
        if not passed:
            all_pass = False
    print("=" * 55)
    if all_pass:
        print("\n  ALL FIXES APPLIED SUCCESSFULLY")
        print("\n  NEXT STEPS:")
        print("  1. Stop streamlit (Ctrl+C in streamlit terminal)")
        print("  2. Run: streamlit run frontend/dashboard.py")
        print("  3. Open new terminal:")
        print("     python backend/app.py")
        print("  4. Refresh browser at http://localhost:8501")
        print("  5. Check System Status page - all should be GREEN")
    else:
        print("\n  SOME FIXES FAILED - check errors above")
    print("=" * 55)

def main():
    print("\n" + "=" * 55)
    print("  PIRACYGUARD AI - EMERGENCY FIX v2.0")
    print("=" * 55)
    try:
        step1_check_current_model()
        X, y             = step2_generate_training_data()
        model, scaler, acc = step3_train_model(X, y)
        step4_save_files(model, scaler, acc)
        verify_ok, loaded_model, loaded_scaler = step5_verify_saved_files()
        predict_ok = step6_test_predictions(loaded_model, loaded_scaler)
        step7_print_final_summary(verify_ok, predict_ok)
    except Exception as e:
        print(f"\n  CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        print("\n  Fix the error above and run again")

if __name__ == "__main__":
    main()

