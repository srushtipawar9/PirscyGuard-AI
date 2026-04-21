# File: fix_database.py
# Purpose: Fix missing real-time tables in PiracyGuard database

import sqlite3
import os

DB_PATH = "piracyguard.db"

def fix_database():
    print("=" * 50)
    print("Fixing PiracyGuard Database...")
    print("=" * 50)
    
    # Check if database exists
    if os.path.exists(DB_PATH):
        print(f"✅ Database found: {DB_PATH}")
    else:
        print(f"⚠️ Database not found, will create new one: {DB_PATH}")
    
    # Connect to database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create realtime_detections table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS realtime_detections (
            id              TEXT PRIMARY KEY,
            hardware_id     TEXT,
            cracked_file    INTEGER,
            multiple_instances INTEGER,
            failed_activations INTEGER,
            payment_verified INTEGER,
            debugger_detected INTEGER,
            piracy_score    REAL,
            action          TEXT,
            is_threat       INTEGER,
            response_time_ms REAL,
            timestamp       TEXT
        )
    """)
    print("✅ Table 'realtime_detections' created/verified")
    
    # Create realtime_metrics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS realtime_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            minute_timestamp TEXT UNIQUE,
            total_requests  INTEGER DEFAULT 0,
            block_count     INTEGER DEFAULT 0,
            restrict_count  INTEGER DEFAULT 0,
            warn_count      INTEGER DEFAULT 0,
            allow_count     INTEGER DEFAULT 0,
            avg_score       REAL DEFAULT 0
        )
    """)
    print("✅ Table 'realtime_metrics' created/verified")
    
    # Commit and close
    conn.commit()
    conn.close()
    
    print("=" * 50)
    print("✅ Database fix completed successfully!")
    print("=" * 50)
    
    # Verify tables exist
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print("\n📋 All tables in database:")
    for table in tables:
        print(f"   - {table[0]}")
    conn.close()

if __name__ == "__main__":
    fix_database()