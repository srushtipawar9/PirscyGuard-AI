# ============================================================
# PiracyGuard AI - Auto Detection Agent
# File: security/auto_detector.py
# Purpose: Continuous background piracy monitoring
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

import os
import sys
import time
import json
import pickle
import psutil
import hashlib
import platform
import subprocess
import threading
import numpy as np
import sqlite3
import uuid
import requests
from datetime import datetime
from pathlib import Path

BACKEND_URL    = "http://localhost:8000"
SCAN_INTERVAL  = 30
LOG_FILE       = "piracyguard_realtime.log"
MODEL_PATH     = "../model/piracy_model.pkl"
SCALER_PATH    = "../model/scaler.pkl"
DB_PATH        = "../piracyguard.db"

KNOWN_CRACK_FILES = [
    "crack.exe", "keygen.exe", "patch.exe",
    "loader.exe", "bypass.dll", "nodvd.dll",
    "crackme.exe", "unpacked.exe", "keymake.exe",
    "serial.txt", "crack.dll", "trainer.exe"
]

KNOWN_DEBUGGERS = [
    "ollydbg.exe", "x64dbg.exe", "x32dbg.exe",
    "windbg.exe", "ida.exe", "ida64.exe",
    "ghidra.exe", "cheatengine.exe",
    "processhacker.exe", "wireshark.exe",
    "fiddler.exe", "charles.exe"
]

class AutoDetector:
    def __init__(self):
        self.is_running    = False
        self.scan_count    = 0
        self.threat_count  = 0
        self.model         = None
        self.scaler        = None
        self.scan_results  = []
        self.callbacks     = []
        self._load_model()
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(DB_PATH)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS realtime_detections (
                id           TEXT PRIMARY KEY,
                timestamp    TEXT NOT NULL,
                scan_number  INTEGER,
                piracy_score REAL,
                action       TEXT,
                is_threat    INTEGER,
                crack_found  INTEGER,
                debugger     TEXT,
                process_count INTEGER,
                details      TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _load_model(self):
        try:
            if os.path.exists(MODEL_PATH):
                with open(MODEL_PATH, "rb") as f:
                    loaded = pickle.load(f)
                if hasattr(loaded, "predict"):
                    self.model = loaded
            if os.path.exists(SCALER_PATH):
                with open(SCALER_PATH, "rb") as f:
                    loaded_s = pickle.load(f)
                if hasattr(loaded_s, "transform"):
                    self.scaler = loaded_s
        except Exception as e:
            self._log(f"Model load error: {e}", "ERROR")

    def _log(self, message, level="INFO"):
        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        log_line = f"[{timestamp}] [{level}] {message}"
        print(log_line)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line + "\n")

    def scan_for_crack_files(self):
        found = []
        scan_dirs = [
            os.getcwd(),
            os.path.expanduser("~\\Desktop"),
            os.path.expanduser("~\\Downloads"),
        ]
        for scan_dir in scan_dirs:
            try:
                for root, dirs, files in os.walk(scan_dir):
                    dirs[:] = [
                        d for d in dirs
                        if d not in [
                            "__pycache__",
                            "node_modules",
                            ".git"
                        ]
                    ]
                    for fname in files:
                        if fname.lower() in KNOWN_CRACK_FILES:
                            found.append(
                                os.path.join(root, fname)
                            )
            except PermissionError:
                pass
        return found

    def scan_running_processes(self):
        suspicious = []
        try:
            for proc in psutil.process_iter(["name", "pid"]):
                try:
                    pname = proc.info["name"].lower()
                    if pname in KNOWN_DEBUGGERS:
                        suspicious.append({
                            "name": proc.info["name"],
                            "pid" : proc.info["pid"]
                        })
                except (psutil.NoSuchProcess,
                        psutil.AccessDenied):
                    pass
        except Exception as e:
            self._log(f"Process scan error: {e}", "ERROR")
        return suspicious

    def check_debugger_attached(self):
        if platform.system() == "Linux":
            try:
                with open("/proc/self/status") as f:
                    for line in f:
                        if "TracerPid" in line:
                            pid = int(
                                line.split(":")[1].strip()
                            )
                            return pid != 0
            except:
                pass
        return False

    def count_python_instances(self):
        count = 0
        try:
            for proc in psutil.process_iter(["name"]):
                try:
                    if "python" in proc.info[
                        "name"
                    ].lower():
                        count += 1
                except (psutil.NoSuchProcess,
                        psutil.AccessDenied):
                    pass
        except:
            pass
        return count

    def run_scan(self):
        self.scan_count += 1
        self._log(
            f"Running scan #{self.scan_count}..."
        )
        crack_files  = self.scan_for_crack_files()
        debuggers    = self.scan_running_processes()
        dbg_attached = self.check_debugger_attached()
        py_instances = self.count_python_instances()
        cracked      = 1 if crack_files else 0
        debugger_det = 1 if (
            debuggers or dbg_attached
        ) else 0
        multi_inst   = 1 if py_instances > 3 else 0
        features = np.array([
            cracked,
            0,
            1,
            debugger_det,
            multi_inst,
            0,
            1
        ], dtype=float).reshape(1, -1)
        piracy_score = 0.0
        action       = "ALLOW"
        is_threat    = False
        if self.model and self.scaler:
            try:
                scaled = self.scaler.transform(features)
                proba  = self.model.predict_proba(scaled)[0]
                piracy_score = round(
                    float(proba[1]) * 100, 2
                )
                if piracy_score >= 85:
                    action    = "BLOCK"
                    is_threat = True
                elif piracy_score >= 60:
                    action    = "RESTRICT"
                    is_threat = True
                elif piracy_score >= 40:
                    action    = "WARN"
            except Exception as e:
                self._log(
                    f"Prediction error: {e}", "ERROR"
                )
        result = {
            "id"           : str(uuid.uuid4()),
            "timestamp"    : datetime.now().isoformat(),
            "scan_number"  : self.scan_count,
            "piracy_score" : piracy_score,
            "action"       : action,
            "is_threat"    : is_threat,
            "crack_files"  : crack_files,
            "debuggers"    : debuggers,
            "py_instances" : py_instances,
            "details"      : {
                "crack_found"  : cracked,
                "debugger"     : debugger_det,
                "multi_instance": multi_inst
            }
        }
        self._save_result(result)
        self.scan_results.append(result)
        if len(self.scan_results) > 100:
            self.scan_results.pop(0)
        if is_threat:
            self.threat_count += 1
            self._log(
                f"THREAT DETECTED! Score: {piracy_score}% "
                f"Action: {action}",
                "WARNING"
            )
            self._send_to_backend(result)
            self._trigger_callbacks(result)
        else:
            self._log(
                f"Scan #{self.scan_count} clean. "
                f"Score: {piracy_score}%"
            )
        return result

    def _save_result(self, result):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("""
                INSERT INTO realtime_detections
                (id, timestamp, scan_number,
                 piracy_score, action, is_threat,
                 crack_found, debugger,
                 process_count, details)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                result["id"],
                result["timestamp"],
                result["scan_number"],
                result["piracy_score"],
                result["action"],
                1 if result["is_threat"] else 0,
                result["details"]["crack_found"],
                str(result["debuggers"]),
                result["py_instances"],
                json.dumps(result["details"])
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            self._log(
                f"DB save error: {e}", "ERROR"
            )

    def _send_to_backend(self, result):
        try:
            requests.post(
                f"{BACKEND_URL}/api/predict",
                json={
                    "hardware_id"          : "auto_detector",
                    "cracked_file_detected": result[
                        "details"]["crack_found"],
                    "license_invalid"      : 0,
                    "hardware_id_match"    : 1,
                    "debugger_detected"    : result[
                        "details"]["debugger"],
                    "multiple_instances"   : result[
                        "details"]["multi_instance"],
                    "failed_activations"   : 0,
                    "payment_verified"     : 1
                },
                timeout=5
            )
        except:
            pass

    def _trigger_callbacks(self, result):
        for cb in self.callbacks:
            try:
                cb(result)
            except Exception as e:
                self._log(
                    f"Callback error: {e}", "ERROR"
                )

    def add_callback(self, func):
        self.callbacks.append(func)

    def start(self):
        self.is_running = True
        self._log(
            "Auto Detector started - "
            f"scanning every {SCAN_INTERVAL}s"
        )
        def run():
            while self.is_running:
                try:
                    self.run_scan()
                except Exception as e:
                    self._log(
                        f"Scan error: {e}", "ERROR"
                    )
                time.sleep(SCAN_INTERVAL)
        thread = threading.Thread(
            target=run, daemon=True
        )
        thread.start()
        return thread

    def stop(self):
        self.is_running = False
        self._log("Auto Detector stopped")

    def get_summary(self):
        return {
            "total_scans"  : self.scan_count,
            "total_threats": self.threat_count,
            "is_running"   : self.is_running,
            "last_scan"    : self.scan_results[-1][
                "timestamp"
            ] if self.scan_results else None,
            "recent_results": self.scan_results[-5:]
        }

if __name__ == "__main__":
    print("="*50)
    print("  PiracyGuard AI - Auto Detector")
    print("="*50)
    detector = AutoDetector()

    def on_threat(result):
        print(f"\nALERT: {result['action']} - "
              f"Score: {result['piracy_score']}%")

    detector.add_callback(on_threat)
    thread = detector.start()

    print("Auto Detector running...")
    print(f"Scanning every {SCAN_INTERVAL} seconds")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            time.sleep(60)
            summary = detector.get_summary()
            print(f"\nSummary - Scans: "
                  f"{summary['total_scans']} "
                  f"Threats: {summary['total_threats']}")
    except KeyboardInterrupt:
        detector.stop()
        print("\nAuto Detector stopped")

