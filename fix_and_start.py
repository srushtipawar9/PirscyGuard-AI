# ============================================================
# PiracyGuard AI - Fix Port and Start Backend
# File: fix_and_start.py
# Purpose: Kill port 8000 and start backend automatically
# Author: PiracyGuard AI Team
# Version: 2.0
# ============================================================

import subprocess
import sys
import os
import socket
import time
import signal

def print_banner():
    print("\n" + "=" * 55)
    print("   PiracyGuard AI - Auto Port Fix and Start")
    print("=" * 55 + "\n")

def is_port_in_use(port):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex(("127.0.0.1", port))
            return result == 0
    except:
        return False

def get_pid_on_port(port):
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True,
            text=True
        )
        for line in result.stdout.split("\n"):
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    return int(parts[-1])
    except Exception as e:
        print(f"  Error getting PID: {e}")
    return None

def kill_port(port):
    print(f"[1] Checking port {port}...")
    if not is_port_in_use(port):
        print(f"    Port {port} is already free")
        return True
    print(f"    Port {port} is in use - finding process...")
    pid = get_pid_on_port(port)
    if pid:
        print(f"    Found PID {pid} on port {port}")
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True
            )
            print(f"    Killed PID {pid}")
        except Exception as e:
            print(f"    Error killing PID: {e}")
    print(f"    Killing all Python processes...")
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", "python.exe"],
            capture_output=True
        )
    except:
        pass
    print(f"    Waiting 3 seconds for port to free...")
    time.sleep(3)
    if is_port_in_use(port):
        print(f"    WARNING: Port {port} still in use")
        return False
    else:
        print(f"    Port {port} is now FREE")
        return True

def check_backend_files():
    print("\n[2] Checking required files...")
    required = [
        "backend/app.py",
        "model/piracy_model.pkl",
        "model/scaler.pkl",
        "model/features.json"
    ]
    all_ok = True
    for f in required:
        exists = os.path.exists(f)
        status = "FOUND" if exists else "MISSING"
        print(f"    {f}: {status}")
        if not exists:
            all_ok = False
    if not all_ok:
        print("\n    Some files missing!")
        print("    Run: python emergency_fix.py first")
        return False
    return True

def start_backend():
    print("\n[3] Starting backend server...")
    print("    Command: python backend/app.py")
    print("    URL: http://localhost:8000")
    print("    Press Ctrl+C to stop\n")
    print("=" * 55)
    try:
        os.chdir(
            r"C:\Users\Lenovo\OneDrive\Desktop\PiracyGuard-AI-main"
        )
        subprocess.run(
            [sys.executable, "backend/app.py"],
            check=True
        )
    except KeyboardInterrupt:
        print("\n    Server stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\n    Server error: {e}")
        print("    Check backend/app.py for errors")
    except FileNotFoundError:
        print("\n    backend/app.py not found")
        print("    Make sure you are in project directory")

def main():
    print_banner()
    port_ok = kill_port(8000)
    if not port_ok:
        print("\n    Could not free port 8000")
        print("    Try running as Administrator")
        print("    Or restart your computer")
        input("\n    Press Enter to try anyway...")
    files_ok = check_backend_files()
    if not files_ok:
        input("\n    Press Enter to exit...")
        return
    start_backend()

if __name__ == "__main__":
    main()

