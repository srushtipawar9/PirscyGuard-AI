import random
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import sqlite3
import hashlib
import hmac
import json
import os
import uuid
import pickle
import numpy as np
from datetime import datetime, timedelta
import logging
import sys
import threading
import time

import os
import sys

# Ensure the project root is in the python path for cloud deployment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from backend import models
except ImportError:
    try:
        import models
    except ImportError:
        import backend.models as models

SERVER_SECRET       = "PIRACYGUARD_SECRET_KEY_2024"
LICENSE_EXPIRY_DAYS = 365
DB_PATH             = "piracyguard.db"
MODEL_PATH          = "model/piracy_model.pkl"
SCALER_PATH         = "model/scaler.pkl"
FEATURES_PATH       = "model/features.json"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ml_model    = None
ml_scaler   = None
ml_features = None

# ============ REAL-TIME DATA STORAGE ============
# In-memory real-time alerts (for ultra-fast access)
realtime_alerts = []
realtime_alerts_lock = threading.Lock()
last_alert_id = 0
realtime_websockets = []  # For future WebSocket implementation

# ============ DATABASE FUNCTIONS ============

def init_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Existing tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS licenses (
            id               TEXT PRIMARY KEY,
            email            TEXT NOT NULL,
            hardware_id      TEXT NOT NULL,
            software_key     TEXT NOT NULL,
            license_type     TEXT NOT NULL,
            payment_id       TEXT UNIQUE NOT NULL,
            amount_paid      INTEGER NOT NULL,
            currency         TEXT DEFAULT 'inr',
            created_at       TEXT NOT NULL,
            expires_at       TEXT NOT NULL,
            is_active        INTEGER DEFAULT 1,
            is_revoked       INTEGER DEFAULT 0,
            last_heartbeat   TEXT,
            activation_count INTEGER DEFAULT 0
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS heartbeats (
            id          TEXT PRIMARY KEY,
            license_id  TEXT,
            hardware_id TEXT,
            timestamp   TEXT,
            ip_address  TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id           TEXT PRIMARY KEY,
            hardware_id  TEXT,
            piracy_score REAL,
            action       TEXT,
            is_piracy    INTEGER,
            timestamp    TEXT
        )
    """)
    
    # ============ REAL-TIME TABLES ============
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
            city            TEXT,
            country         TEXT,
            latitude        REAL,
            longitude       REAL,
            timestamp       TEXT
        )
    """)
    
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
    
    conn.commit()
    conn.close()
    print("  Database initialized with real-time tables")

def load_ml_model():
    global ml_model, ml_scaler, ml_features
    try:
        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, "rb") as f:
                loaded = pickle.load(f)
            if hasattr(loaded, "predict"):
                ml_model = loaded
                print(f"  Model: {type(ml_model).__name__}")
            else:
                print(f"  WARNING: model type wrong: {type(loaded)}")
        if os.path.exists(SCALER_PATH):
            with open(SCALER_PATH, "rb") as f:
                loaded_s = pickle.load(f)
            if hasattr(loaded_s, "transform"):
                ml_scaler = loaded_s
                print(f"  Scaler: {type(ml_scaler).__name__}")
        if os.path.exists(FEATURES_PATH):
            with open(FEATURES_PATH, "r") as f:
                config = json.load(f)
            ml_features = config.get("feature_names", [])
            print(f"  Features: {ml_features}")
    except Exception as e:
        print(f"  Model load error: {e}")

def generate_license_id(hardware_id, software_key, payment_id):
    raw = f"{hardware_id}-{software_key}-{payment_id}"
    hashed = hmac.new(
        SERVER_SECRET.encode(),
        raw.encode(),
        hashlib.sha256
    ).hexdigest().upper()
    return (
        f"LIC-{hashed[0:4]}-{hashed[4:8]}"
        f"-{hashed[8:12]}-{hashed[12:16]}"
    )

def get_features_for_type(license_type):
    features = {
        "standard": {
            "max_plugins"     : 3,
            "cloud_backup"    : False,
            "priority_support": False,
            "api_access"      : False,
        },
        "professional": {
            "max_plugins"     : 10,
            "cloud_backup"    : True,
            "priority_support": True,
            "api_access"      : False,
        },
        "enterprise": {
            "max_plugins"     : -1,
            "cloud_backup"    : True,
            "priority_support": True,
            "api_access"      : True,
        },
    }
    return features.get(license_type, features["standard"])

# ============ GEOLOCATION SIMULATOR ============

def get_simulated_location(ip_address: str = None):
    """Simulate geolocation based on IP or random for demo"""
    locations = [
        {"city": "Mumbai", "country": "India", "lat": 19.0760, "lon": 72.8777},
        {"city": "New York", "country": "USA", "lat": 40.7128, "lon": -74.0060},
        {"city": "London", "country": "UK", "lat": 51.5074, "lon": -0.1278},
        {"city": "Tokyo", "country": "Japan", "lat": 35.6762, "lon": 139.6503},
        {"city": "Berlin", "country": "Germany", "lat": 52.5200, "lon": 13.4050},
        {"city": "Sydney", "country": "Australia", "lat": -33.8688, "lon": 151.2093},
        {"city": "Moscow", "country": "Russia", "lat": 55.7558, "lon": 37.6173},
        {"city": "Dubai", "country": "UAE", "lat": 25.2048, "lon": 55.2708},
        {"city": "Singapore", "country": "Singapore", "lat": 1.3521, "lon": 103.8198},
        {"city": "Paris", "country": "France", "lat": 48.8566, "lon": 2.3522},
    ]
    
    # Simple hash-based selection if IP provided to keep it consistent
    if ip_address:
        idx = sum(ord(c) for c in ip_address) % len(locations)
        return locations[idx]
    
    return random.choice(locations)

# ============ AUTO-RESPONSE SYSTEM ============

def check_and_apply_auto_response(hardware_id: str, score: float):
    """
    If score is extremely high (> 90) multiple times, 
    automatically flag or revoke associated license.
    """
    if score < 90:
        return None
        
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check last 3 detections for this hardware
        cursor.execute("""
            SELECT piracy_score FROM realtime_detections 
            WHERE hardware_id = ? 
            ORDER BY timestamp DESC LIMIT 3
        """, (hardware_id,))
        
        recent_scores = [r[0] for r in cursor.fetchall()]
        
        if len(recent_scores) >= 3 and all(s >= 90 for s in recent_scores):
            # Trigger Auto-Revoke / Flag
            cursor.execute("UPDATE licenses SET is_revoked = 1 WHERE hardware_id = ?", (hardware_id,))
            conn.commit()
            conn.close()
            return "AUTO_REVOKED"
            
        conn.close()
    except Exception as e:
        logger.error(f"Auto-response error: {e}")
        
    return None

# ============ REAL-TIME HELPER FUNCTIONS ============

def add_realtime_alert(alert_data: Dict):
    """Add real-time alert to memory and database"""
    global last_alert_id
    
    with realtime_alerts_lock:
        last_alert_id += 1
        alert = {
            "id": last_alert_id,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "full_timestamp": datetime.now().isoformat(),
            **alert_data
        }
        realtime_alerts.insert(0, alert)
        
        # Keep only last 200 alerts in memory
        while len(realtime_alerts) > 200:
            realtime_alerts.pop()
    
    return alert

def update_realtime_metrics(action: str, score: float):
    """Update minute-by-minute metrics"""
    current_minute = datetime.now().strftime("%Y-%m-%d %H:%M:00")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM realtime_metrics WHERE minute_timestamp = ?", (current_minute,))
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute("""
            UPDATE realtime_metrics 
            SET total_requests = total_requests + 1,
                block_count = block_count + ?,
                restrict_count = restrict_count + ?,
                warn_count = warn_count + ?,
                allow_count = allow_count + ?,
                avg_score = (avg_score * total_requests + ?) / (total_requests + 1)
            WHERE minute_timestamp = ?
        """, (
            1 if action == "BLOCK" else 0,
            1 if action == "RESTRICT" else 0,
            1 if action == "WARN" else 0,
            1 if action == "ALLOW" else 0,
            score,
            current_minute
        ))
    else:
        cursor.execute("""
            INSERT INTO realtime_metrics 
            (minute_timestamp, total_requests, block_count, restrict_count, warn_count, allow_count, avg_score)
            VALUES (?, 1, ?, ?, ?, ?, ?)
        """, (current_minute,
              1 if action == "BLOCK" else 0,
              1 if action == "RESTRICT" else 0,
              1 if action == "WARN" else 0,
              1 if action == "ALLOW" else 0,
              score))
    
    conn.commit()
    conn.close()

def save_realtime_detection(hardware_id: str, features: Dict, score: float, action: str, response_time_ms: float, location: Dict = None):
    """Save detection to realtime_detections table with location info"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    is_threat = 1 if action in ["BLOCK", "RESTRICT"] else 0
    loc = location or {"city": "Unknown", "country": "Unknown", "lat": 0, "lon": 0}
    
    cursor.execute("""
        INSERT INTO realtime_detections 
        (id, hardware_id, cracked_file, multiple_instances, failed_activations,
         payment_verified, debugger_detected, piracy_score, action, is_threat, 
         response_time_ms, city, country, latitude, longitude, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(uuid.uuid4()),
        hardware_id[:32] if hardware_id else "unknown",
        1 if features.get("cracked_file_detected", 0) else 0,
        1 if features.get("multiple_instances", 0) else 0,
        1 if features.get("failed_activations", 0) else 0,
        1 if features.get("payment_verified", 1) else 0,
        1 if features.get("debugger_detected", 0) else 0,
        score,
        action,
        is_threat,
        response_time_ms,
        loc.get("city"),
        loc.get("country"),
        loc.get("lat"),
        loc.get("lon"),
        datetime.now().isoformat()
    ))
    
    conn.commit()
    conn.close()

# ============ BACKGROUND METRICS UPDATER ============

def background_metrics_updater():
    """Background thread to clean up old metrics"""
    while True:
        time.sleep(60)  # Run every minute
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            # Keep only last 24 hours of minute metrics
            cursor.execute("""
                DELETE FROM realtime_metrics 
                WHERE minute_timestamp < datetime('now', '-1 day')
            """)
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Metrics cleanup error: {e}")

# ============ FASTAPI LIFESPAN ============

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 50)
    print("  PiracyGuard AI Backend v3.2")
    print("  Real-Time Edition")
    print("=" * 50)
    init_database()
    load_ml_model()
    
    # Start background metrics updater
    metrics_thread = threading.Thread(target=background_metrics_updater, daemon=True)
    metrics_thread.start()
    print("  Real-time monitoring started!")
    
    print("  Server ready!")
    print("  API:  http://localhost:8000")
    print("  Docs: http://localhost:8000/docs")
    print("=" * 50)
    yield
    print("  Shutting down...")

# ============ FASTAPI APP ============

app = FastAPI(
    title="PiracyGuard AI Backend",
    version="3.2",
    description="Intelligent Software Anti-Piracy System with Real-Time Monitoring",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ BASIC ENDPOINTS ============

@app.get("/")
async def root():
    return {
        "message": "PiracyGuard AI Backend",
        "version": "3.2",
        "status": "running",
        "realtime": "enabled",
        "docs": "/docs",
        "health": "/api/health"
    }

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "version": "3.2",
        "service": "PiracyGuard AI",
        "model_loaded": ml_model is not None,
        "realtime_alerts": len(realtime_alerts)
    }

# ============ LICENSE ENDPOINTS ============

@app.post("/api/license/create")
async def create_license(data: models.CreateLicense):
    if len(data.hardware_id) < 8:
        raise HTTPException(400, "Invalid hardware ID")
    
    PRICING = {
        "standard": {"days": 365},
        "professional": {"days": 365},
        "enterprise": {"days": 730},
    }
    
    if data.license_type not in PRICING:
        raise HTTPException(400, "Invalid license type")
    
    days = PRICING[data.license_type]["days"]
    license_id = generate_license_id(
        data.hardware_id,
        data.software_key,
        data.payment_id
    )
    
    now = datetime.now()
    expires = now + timedelta(days=days)
    
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("""
            INSERT INTO licenses
            (id, email, hardware_id, software_key,
             license_type, payment_id, amount_paid,
             currency, created_at, expires_at,
             is_active, activation_count)
            VALUES (?,?,?,?,?,?,?,?,?,?,1,1)
        """, (
            license_id, data.email,
            data.hardware_id[:32], data.software_key,
            data.license_type, data.payment_id,
            data.amount_paid, "inr",
            now.isoformat(), expires.isoformat()
        ))
        conn.commit()
        
        # Add real-time alert for license creation
        add_realtime_alert({
            "type": "license_created",
            "license_id": license_id,
            "email": data.email,
            "license_type": data.license_type
        })
        
        return {
            "license_id": license_id,
            "email": data.email,
            "license_type": data.license_type,
            "created_at": now.isoformat(),
            "expires_at": expires.isoformat(),
            "days_valid": days,
            "features": get_features_for_type(data.license_type)
        }
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Payment ID already used")
    except Exception as e:
        raise HTTPException(500, f"Database error: {str(e)}")
    finally:
        conn.close()

@app.post("/api/license/validate")
async def validate_license(data: models.ValidateLicense):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT * FROM licenses WHERE id=?",
            (data.license_id,)
        )
        row = cursor.fetchone()
        if not row:
            return {"valid": False, "reason": "License not found"}
        
        (lid, email, hw_id, sw_key, lic_type,
         pay_id, amount, currency, created,
         expires, is_active, is_revoked,
         last_hb, act_count) = row
        
        if is_revoked:
            return {"valid": False, "reason": "License revoked"}
        if not is_active:
            return {"valid": False, "reason": "License inactive"}
        if hw_id != data.hardware_id[:32]:
            return {"valid": False, "reason": "Device mismatch"}
        
        expiry = datetime.fromisoformat(expires)
        if datetime.now() > expiry:
            return {"valid": False, "reason": "License expired"}
        
        days_left = (expiry - datetime.now()).days
        
        conn.execute(
            "UPDATE licenses SET last_heartbeat=? WHERE id=?",
            (datetime.now().isoformat(), data.license_id)
        )
        conn.commit()
        
        return {
            "valid": True,
            "license_type": lic_type,
            "email": email,
            "days_remaining": days_left,
            "expires_at": expires,
            "features": get_features_for_type(lic_type)
        }
    finally:
        conn.close()

@app.post("/api/license/heartbeat")
async def license_heartbeat(data: models.HeartbeatRequest, request: Request):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT hardware_id, is_revoked, is_active, expires_at "
            "FROM licenses WHERE id=?",
            (data.license_id,)
        )
        row = cursor.fetchone()
        if not row:
            return {"active": False, "reason": "Not found"}
        
        hw_id, is_revoked, is_active, expires_at = row
        
        if hw_id != data.hardware_id[:32]:
            return {"active": False, "reason": "Device mismatch"}
        if is_revoked or not is_active:
            return {"active": False, "reason": "Revoked"}
        if datetime.now() > datetime.fromisoformat(expires_at):
            return {"active": False, "reason": "Expired"}
        
        conn.execute("""
            INSERT INTO heartbeats
            (id, license_id, hardware_id, timestamp, ip_address)
            VALUES (?,?,?,?,?)
        """, (
            str(uuid.uuid4()), data.license_id,
            data.hardware_id[:32],
            datetime.now().isoformat(),
            request.client.host
        ))
        conn.execute(
            "UPDATE licenses SET last_heartbeat=? WHERE id=?",
            (datetime.now().isoformat(), data.license_id)
        )
        conn.commit()
        return {"active": True}
    finally:
        conn.close()

@app.get("/api/license/info/{license_id}")
async def license_info(license_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id, email, license_type, created_at, expires_at, is_active, is_revoked "
            "FROM licenses WHERE id=?",
            (license_id,)
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, "License not found")
        return {
            "license_id": row[0],
            "email": row[1],
            "license_type": row[2],
            "created_at": row[3],
            "expires_at": row[4],
            "is_active": bool(row[5]),
            "is_revoked": bool(row[6])
        }
    finally:
        conn.close()

@app.get("/api/stats")
async def get_stats():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM licenses")
        total = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM licenses WHERE is_active=1 AND is_revoked=0")
        active = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM licenses WHERE is_revoked=1")
        revoked = cursor.fetchone()[0]
        conn.close()
        return {
            "total_licenses": total,
            "active_licenses": active,
            "revoked_licenses": revoked,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "total_licenses": 0,
            "active_licenses": 0,
            "revoked_licenses": 0,
            "error": str(e)
        }

# ============ PREDICTION ENDPOINT (REAL-TIME READY) ============

@app.post("/api/predict")
async def predict_piracy(data: models.PredictRequest):
    start_time = time.time()
    
    if ml_model is None or ml_scaler is None:
        raise HTTPException(503, "ML model not loaded")
    
    features = [
        data.cracked_file_detected,
        data.license_invalid,
        data.hardware_id_match,
        data.debugger_detected,
        data.multiple_instances,
        data.failed_activations,
        data.payment_verified,
    ]
    
    arr = np.array(features, dtype=float).reshape(1, -1)
    scaled = ml_scaler.transform(arr)
    pred = int(ml_model.predict(scaled)[0])
    proba = ml_model.predict_proba(scaled)[0]
    score = round(float(proba[1]) * 100, 2)
    
    if score >= 85:
        action = "BLOCK"
    elif score >= 60:
        action = "RESTRICT"
    elif score >= 40:
        action = "WARN"
    else:
        action = "ALLOW"
    
    response_time_ms = round((time.time() - start_time) * 1000, 2)
    
    # Get simulated location
    location = get_simulated_location(data.ip_address)
    
    # Apply Auto-Response
    result = "PIRACY DETECTED" if pred else "LEGITIMATE USER"
    auto_action = check_and_apply_auto_response(data.hardware_id, score)
    if auto_action == "AUTO_REVOKED":
        action = "BLOCK"
        result = "PIRACY DETECTED - LICENSE AUTO-REVOKED"
    
    # Save to predictions table
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO predictions
        (id, hardware_id, piracy_score, action, is_piracy, timestamp)
        VALUES (?,?,?,?,?,?)
    """, (
        str(uuid.uuid4()),
        data.hardware_id[:32] if data.hardware_id else "unknown",
        score, action, pred,
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()
    
    # Save real-time detection
    features_dict = {
        "cracked_file_detected": data.cracked_file_detected,
        "multiple_instances": data.multiple_instances,
        "failed_activations": data.failed_activations,
        "payment_verified": data.payment_verified,
        "debugger_detected": data.debugger_detected
    }
    
    save_realtime_detection(
        hardware_id=data.hardware_id or "unknown",
        features=features_dict,
        score=score,
        action=action,
        response_time_ms=response_time_ms,
        location=location
    )
    
    # Update metrics
    update_realtime_metrics(action, score)
    
    # Add real-time alert
    alert = add_realtime_alert({
        "type": "detection",
        "action": action,
        "piracy_score": score,
        "is_piracy": bool(pred),
        "response_time_ms": response_time_ms,
        "features": features_dict,
        "location": location,
        "auto_action": auto_action
    })
    
    return {
        "is_piracy": bool(pred),
        "piracy_score": score,
        "action": action,
        "result": result,
        "confidence": round(max(float(proba[0]), float(proba[1])) * 100, 2),
        "response_time_ms": response_time_ms,
        "alert_id": alert["id"],
        "location": location
    }

# ============ REAL-TIME MONITORING ENDPOINTS ============

@app.get("/api/realtime/alerts")
async def get_realtime_alerts(last_id: int = 0, limit: int = 50):
    """Get real-time alerts - use polling for live updates"""
    with realtime_alerts_lock:
        if last_id > 0:
            new_alerts = [a for a in realtime_alerts if a["id"] > last_id]
        else:
            new_alerts = realtime_alerts[:limit]
        
        return {
            "alerts": new_alerts,
            "last_id": realtime_alerts[0]["id"] if realtime_alerts else 0,
            "count": len(new_alerts),
            "total": len(realtime_alerts),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/api/realtime/stats")
async def get_realtime_stats():
    """Get real-time statistics"""
    with realtime_alerts_lock:
        last_60_seconds = datetime.now() - timedelta(seconds=60)
        recent_alerts = [
            a for a in realtime_alerts 
            if datetime.fromisoformat(a.get("full_timestamp", datetime.now().isoformat())) > last_60_seconds
        ]
        
        blocks = sum(1 for a in realtime_alerts if a.get("action") == "BLOCK")
        restricts = sum(1 for a in realtime_alerts if a.get("action") == "RESTRICT")
        warns = sum(1 for a in realtime_alerts if a.get("action") == "WARN")
        allows = sum(1 for a in realtime_alerts if a.get("action") == "ALLOW")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Today's stats
        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute("""
            SELECT COUNT(*), AVG(piracy_score) 
            FROM realtime_detections 
            WHERE timestamp LIKE ?
        """, (f"{today}%",))
        today_row = cursor.fetchone()
        
        # Threat count
        cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE is_threat=1")
        threat_count = cursor.fetchone()[0]
        
        conn.close()
    except Exception as e:
        today_row = (0, 0)
        threat_count = 0
    
    return {
        "alerts_per_minute": len(recent_alerts),
        "total_alerts": len(realtime_alerts),
        "block_count": blocks,
        "restrict_count": restricts,
        "warn_count": warns,
        "allow_count": allows,
        "today_scans": today_row[0] if today_row else 0,
        "avg_score_today": round(today_row[1] or 0, 2),
        "total_threats": threat_count,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/realtime/feed")
async def get_realtime_feed(limit: int = 20):
    """Get latest real-time detections from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, timestamp, action, piracy_score, is_threat, 
                   cracked_file, multiple_instances, debugger_detected,
                   response_time_ms, city, country, latitude, longitude
            FROM realtime_detections 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        
        feed = []
        for row in rows:
            feed.append({
                "id": row[0],
                "timestamp": row[1],
                "action": row[2],
                "piracy_score": row[3],
                "is_threat": bool(row[4]),
                "cracked_file": bool(row[5]),
                "multiple_instances": bool(row[6]),
                "debugger_detected": bool(row[7]),
                "response_time_ms": row[8],
                "city": row[9],
                "country": row[10],
                "lat": row[11],
                "lon": row[12]
            })
        
        return {
            "feed": feed,
            "count": len(feed),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"feed": [], "error": str(e)}

@app.get("/api/realtime/threats")
async def get_realtime_threats(limit: int = 50):
    """Get only threats (BLOCK/RESTRICT) for live monitoring"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, timestamp, action, piracy_score, 
                   cracked_file, multiple_instances, failed_activations,
                   debugger_detected, response_time_ms, city, country
            FROM realtime_detections 
            WHERE is_threat = 1
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        
        threats = []
        for row in rows:
            threats.append({
                "id": row[0],
                "timestamp": row[1],
                "action": row[2],
                "piracy_score": row[3],
                "cracked_file": bool(row[4]),
                "multiple_instances": bool(row[5]),
                "failed_activations": bool(row[6]),
                "debugger_detected": bool(row[7]),
                "response_time_ms": row[8],
                "city": row[9] if len(row) > 9 else "Unknown",
                "country": row[10] if len(row) > 10 else "Unknown"
            })
        
        return {
            "threats": threats,
            "count": len(threats),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"threats": [], "error": str(e)}

@app.get("/api/realtime/metrics/minute")
async def get_minute_metrics(hours: int = 6):
    """Get minute-by-minute metrics for charting"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT minute_timestamp, total_requests, block_count, 
                   restrict_count, warn_count, allow_count, avg_score
            FROM realtime_metrics 
            WHERE minute_timestamp >= datetime('now', ?)
            ORDER BY minute_timestamp ASC
        """, (f"-{hours} hours",))
        rows = cursor.fetchall()
        conn.close()
        
        metrics = []
        for row in rows:
            metrics.append({
                "minute": row[0],
                "total_requests": row[1],
                "block_count": row[2],
                "restrict_count": row[3],
                "warn_count": row[4],
                "allow_count": row[5],
                "avg_score": row[6]
            })
        
        return {"metrics": metrics, "count": len(metrics)}
    except Exception as e:
        return {"metrics": [], "error": str(e)}

@app.get("/api/realtime/status")
async def realtime_status():
    """Overall real-time system status"""
    with realtime_alerts_lock:
        return {
            "realtime_enabled": True,
            "alerts_in_memory": len(realtime_alerts),
            "model_ready": ml_model is not None,
            "database_connected": os.path.exists(DB_PATH),
            "last_alert_id": last_alert_id,
            "timestamp": datetime.now().isoformat()
        }

# ============ THREAT ENDPOINTS ============

@app.get("/api/threats/live")
async def live_threats():
    """Get live threats (alias for /api/realtime/threats)"""
    return await get_realtime_threats(limit=20)

@app.get("/api/threats/history")
async def threat_history(days: int = 7):
    """Get threat history for charts"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DATE(timestamp) as date, 
                   COUNT(*) as total,
                   SUM(CASE WHEN action='BLOCK' THEN 1 ELSE 0 END) as blocks,
                   SUM(CASE WHEN action='RESTRICT' THEN 1 ELSE 0 END) as restricts,
                   SUM(CASE WHEN action='WARN' THEN 1 ELSE 0 END) as warns,
                   SUM(CASE WHEN action='ALLOW' THEN 1 ELSE 0 END) as allows,
                   AVG(piracy_score) as avg_score
            FROM realtime_detections 
            WHERE timestamp >= datetime('now', ?)
            GROUP BY DATE(timestamp)
            ORDER BY date ASC
        """, (f"-{days} days",))
        rows = cursor.fetchall()
        conn.close()
        
        history = []
        for row in rows:
            history.append({
                "date": row[0],
                "total": row[1],
                "blocks": row[2],
                "restricts": row[3],
                "warns": row[4],
                "allows": row[5],
                "avg_score": round(row[6] or 0, 2)
            })
        
        return {"history": history, "days": days}
    except Exception as e:
        return {"history": [], "error": str(e)}

# ============ MAIN ============

if __name__ == "__main__":
    import uvicorn
    import socket
    
    def port_free(port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(("localhost", port)) != 0
    
    if not port_free(8000):
        print("ERROR: Port 8000 busy!")
        print("Run: taskkill /F /IM python.exe")
        sys.exit(1)
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )