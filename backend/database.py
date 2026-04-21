"""
Database module for PiracyGuard AI
Uses SQLite for simplicity and portability
"""
import sqlite3
import os
import json
import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

DATABASE_PATH = "database/piracyguard.db"


def init_database():
    """Initialize database with tables"""
    os.makedirs("database", exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            license_key TEXT UNIQUE,
            device_fingerprint TEXT,
            api_token TEXT UNIQUE,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS device_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            device_info TEXT,
            event_type TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            login_count INTEGER,
            session_duration REAL,
            activation_count INTEGER,
            device_change INTEGER,
            location_change INTEGER,
            debug_attempt INTEGER,
            subscription_status TEXT,
            prediction INTEGER,
            probability REAL,
            risk_level TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    
    # ============ REAL-TIME TABLES ============
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS realtime_detections (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            hardware_id TEXT,
            cracked_file INTEGER,
            multiple_instances INTEGER,
            failed_activations INTEGER,
            payment_verified INTEGER,
            debugger_detected INTEGER,
            piracy_score REAL,
            action TEXT,
            is_threat INTEGER,
            response_time_ms REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS realtime_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            minute_timestamp TEXT UNIQUE,
            total_requests INTEGER DEFAULT 0,
            block_count INTEGER DEFAULT 0,
            restrict_count INTEGER DEFAULT 0,
            warn_count INTEGER DEFAULT 0,
            allow_count INTEGER DEFAULT 0,
            avg_score REAL DEFAULT 0
        )
    """)
    
    conn.commit()
    conn.close()
    print("Database initialized successfully with real-time tables!")


def add_user(username: str, license_key: str, device_fingerprint: str, api_token: str) -> int:
    """Add a new user to the database"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (username, license_key, device_fingerprint, api_token)
        VALUES (?, ?, ?, ?)
    """, (username, license_key, device_fingerprint, api_token))
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return user_id


def log_prediction(user_id: int, input_data: Dict[str, Any], prediction: int, 
                  probability: float, risk_level: str) -> int:
    """Log a prediction to the database"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO predictions (
            user_id, login_count, session_duration, activation_count,
            device_change, location_change, debug_attempt, subscription_status,
            prediction, probability, risk_level
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        input_data.get('login_count', 0),
        input_data.get('session_duration', 0),
        input_data.get('activation_count', 0),
        input_data.get('device_change', 0),
        input_data.get('location_change', 0),
        input_data.get('debug_attempt', 0),
        input_data.get('subscription_status', 'unknown'),
        prediction,
        probability,
        risk_level
    ))
    pred_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return pred_id


def get_prediction_history(limit: int = 100) -> List[Dict]:
    """Get recent predictions"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.id, u.username, p.login_count, p.session_duration, 
               p.activation_count, p.device_change, p.location_change,
               p.debug_attempt, p.subscription_status, p.prediction, 
               p.probability, p.risk_level, p.timestamp
        FROM predictions p
        LEFT JOIN users u ON p.user_id = u.id
        ORDER BY p.timestamp DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    
    predictions = []
    for row in rows:
        predictions.append({
            'id': row[0],
            'username': row[1],
            'login_count': row[2],
            'session_duration': row[3],
            'activation_count': row[4],
            'device_change': row[5],
            'location_change': row[6],
            'debug_attempt': row[7],
            'subscription_status': row[8],
            'prediction': row[9],
            'probability': row[10],
            'risk_level': row[11],
            'timestamp': row[12]
        })
    return predictions


def get_user_count() -> int:
    """Get total number of users"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_suspicious_users() -> int:
    """Get count of users with high risk predictions"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(DISTINCT user_id) FROM predictions WHERE risk_level = 'HIGH'")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_risk_distribution() -> Dict[str, int]:
    """Get distribution of risk levels"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT risk_level, COUNT(*) FROM predictions GROUP BY risk_level")
    rows = cursor.fetchall()
    conn.close()
    return {row[0]: row[1] for row in rows}


def get_user_by_token(api_token: str) -> Optional[Dict]:
    """Get user by API token"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, license_key FROM users WHERE api_token = ?", (api_token,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {'id': row[0], 'username': row[1], 'license_key': row[2]}
    return None


# ============ REAL-TIME FUNCTIONS ============

def add_realtime_detection(user_id: int, hardware_id: str, features: Dict[str, Any], 
                          score: float, action: str, response_time_ms: float) -> str:
    """Add a real-time detection to database"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    detection_id = str(uuid.uuid4())
    is_threat = 1 if action in ["BLOCK", "RESTRICT"] else 0
    
    cursor.execute("""
        INSERT INTO realtime_detections 
        (id, user_id, hardware_id, cracked_file, multiple_instances, 
         failed_activations, payment_verified, debugger_detected, 
         piracy_score, action, is_threat, response_time_ms, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        detection_id,
        user_id if user_id else None,
        hardware_id[:32] if hardware_id else "unknown",
        1 if features.get('cracked_file_detected', 0) else 0,
        1 if features.get('multiple_instances', 0) else 0,
        1 if features.get('failed_activations', 0) else 0,
        1 if features.get('payment_verified', 1) else 0,
        1 if features.get('debugger_detected', 0) else 0,
        score,
        action,
        is_threat,
        response_time_ms,
        datetime.now().isoformat()
    ))
    
    conn.commit()
    conn.close()
    
    # Update metrics
    _update_realtime_metrics(action, score)
    
    return detection_id


def _update_realtime_metrics(action: str, score: float):
    """Update minute-by-minute metrics"""
    current_minute = datetime.now().strftime("%Y-%m-%d %H:%M:00")
    
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT total_requests FROM realtime_metrics WHERE minute_timestamp = ?", (current_minute,))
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


def get_realtime_feed(limit: int = 50) -> List[Dict]:
    """Get latest real-time detections feed"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, timestamp, action, piracy_score, is_threat, response_time_ms
        FROM realtime_detections 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    
    feed = []
    for row in rows:
        feed.append({
            'id': row[0],
            'timestamp': row[1],
            'action': row[2],
            'piracy_score': row[3],
            'is_threat': bool(row[4]),
            'response_time_ms': row[5]
        })
    return feed


def get_realtime_stats() -> Dict[str, Any]:
    """Get real-time statistics"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Last 60 seconds
    cursor.execute("""
        SELECT COUNT(*) FROM realtime_detections 
        WHERE timestamp >= datetime('now', '-60 seconds')
    """)
    alerts_per_minute = cursor.fetchone()[0] or 0
    
    # Total counts
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE action='BLOCK'")
    block_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE action='RESTRICT'")
    restrict_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE action='WARN'")
    warn_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE action='ALLOW'")
    allow_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE is_threat=1")
    total_threats = cursor.fetchone()[0] or 0
    
    # Today's scans
    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("""
        SELECT COUNT(*), AVG(piracy_score) 
        FROM realtime_detections 
        WHERE timestamp LIKE ?
    """, (f"{today}%",))
    today_row = cursor.fetchone()
    
    conn.close()
    
    return {
        'alerts_per_minute': alerts_per_minute,
        'block_count': block_count,
        'restrict_count': restrict_count,
        'warn_count': warn_count,
        'allow_count': allow_count,
        'total_threats': total_threats,
        'today_scans': today_row[0] if today_row else 0,
        'avg_score_today': round(today_row[1] or 0, 2),
        'timestamp': datetime.now().isoformat()
    }


def get_realtime_threats(limit: int = 50) -> List[Dict]:
    """Get only threats (BLOCK/RESTRICT)"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, timestamp, action, piracy_score, response_time_ms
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
            'id': row[0],
            'timestamp': row[1],
            'action': row[2],
            'piracy_score': row[3],
            'response_time_ms': row[4]
        })
    return threats


def get_minute_metrics(hours: int = 24) -> List[Dict]:
    """Get minute-by-minute metrics for charts"""
    conn = sqlite3.connect(DATABASE_PATH)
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
            'minute': row[0],
            'total_requests': row[1],
            'block_count': row[2],
            'restrict_count': row[3],
            'warn_count': row[4],
            'allow_count': row[5],
            'avg_score': row[6]
        })
    return metrics


def get_threat_history(days: int = 7) -> List[Dict]:
    """Get threat history for trend charts"""
    conn = sqlite3.connect(DATABASE_PATH)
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
            'date': row[0],
            'total': row[1],
            'blocks': row[2],
            'restricts': row[3],
            'warns': row[4],
            'allows': row[5],
            'avg_score': round(row[6] or 0, 2)
        })
    return history


def get_realtime_status() -> Dict[str, Any]:
    """Get real-time system status"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections")
    total_scans = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM realtime_detections WHERE is_threat=1")
    total_threats = cursor.fetchone()[0] or 0
    
    cursor.execute("""
        SELECT timestamp, piracy_score, action, is_threat
        FROM realtime_detections 
        ORDER BY timestamp DESC 
        LIMIT 10
    """)
    recent = cursor.fetchall()
    conn.close()
    
    return {
        'total_scans': total_scans,
        'total_threats': total_threats,
        'recent_scans': [
            {
                'timestamp': r[0],
                'piracy_score': r[1],
                'action': r[2],
                'is_threat': bool(r[3])
            } for r in recent
        ],
        'timestamp': datetime.now().isoformat()
    }


if __name__ == "__main__":
    init_database()
    print("\n✅ Database with real-time support initialized successfully!")
    print(f"   Location: {DATABASE_PATH}")