# ============================================================
# PiracyGuard AI - Professional Dashboard with Real-Time Support
# File: frontend/dashboard.py
# Purpose: Professional animated UI dashboard with real-time monitoring
# Author: PiracyGuard AI Team
# Version: 3.2 - Real-Time Edition
# ============================================================

import streamlit as st
import requests
import json
import pickle
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
import random
import time
import threading

st.set_page_config(
    page_title="PiracyGuard AI - Real-Time Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

BACKEND_URL  = "https://pirscyguard-ai.onrender.com"
MODEL_PATH   = "model/piracy_model.pkl"
SCALER_PATH  = "model/scaler.pkl"
FEATURES_PATH= "model/features.json"

# ============ REAL-TIME HELPER FUNCTIONS ============

def fetch_live_stats():
    """Fetch live statistics from backend real-time API"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/realtime/stats", timeout=3)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return {
        "alerts_per_minute": 0,
        "block_count": 0,
        "restrict_count": 0,
        "warn_count": 0,
        "allow_count": 0,
        "total_threats": 0,
        "today_scans": 0,
        "avg_score_today": 0
    }

def fetch_realtime_feed(limit=20):
    """Fetch real-time detection feed from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/realtime/feed?limit={limit}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("feed", [])
    except:
        pass
    return []

def fetch_live_threats(limit=30):
    """Fetch live threats from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/realtime/threats?limit={limit}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("threats", [])
    except:
        pass
    return []

def fetch_minute_metrics(hours=24):
    """Fetch minute-by-minute metrics for charts"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/realtime/metrics/minute?hours={hours}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("metrics", [])
    except:
        pass
    return []

def fetch_threat_history(days=7):
    """Fetch threat history for trend charts"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/threats/history?days={days}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("history", [])
    except:
        pass
    return []
def inject_css(is_dark=True):
    # Force Light Theme
    is_dark = False

    # Theme color variables
    BG_COLOR        = "#ffffff"
    CARD_BG         = "#f7f9fc"
    TEXT_COLOR      = "#111111"
    TEXT_SECONDARY  = "#4b5563"
    BORDER_COLOR    = "#d1d5db"
    ACCENT_COLOR    = "#2563eb"
    SUCCESS_COLOR   = "#16a34a"
    WARNING_COLOR   = "#d97706"
    DANGER_COLOR    = "#dc2626"
    INPUT_BG        = "#ffffff"
    PLOT_BG         = "#ffffff"
    PAPER_BG        = "#ffffff"
    GRID_COLOR      = "#e5e7eb"
    SIDEBAR_BG      = "#f8fafc"
    

    # Store theme colors in session state
    st.session_state.theme_colors = {
        "bg"          : BG_COLOR,
        "card_bg"     : CARD_BG,
        "text"        : TEXT_COLOR,
        "text_secondary": TEXT_SECONDARY,
        "border"      : BORDER_COLOR,
        "accent"      : ACCENT_COLOR,
        "success"     : SUCCESS_COLOR,
        "warning"     : WARNING_COLOR,
        "danger"      : DANGER_COLOR,
        "input_bg"    : INPUT_BG,
        "plot_bg"     : PLOT_BG,
        "paper_bg"    : PAPER_BG,
        "grid"        : GRID_COLOR,
        "sidebar"     : SIDEBAR_BG,
        "is_dark"     : is_dark
    }

    css = f"""
    <style>
    .pg-hero {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding: 1.75rem 1.5rem;
        background: #ffffff;
        border: 1px solid {BORDER_COLOR};
        border-radius: 22px;
        box-shadow: 0 14px 40px rgba(15,23,42,0.05);
        margin-bottom: 1.5rem;
    }}
    .pg-hero h1 {{
        margin: 0;
        font-size: 2.6rem;
        letter-spacing: -0.03em;
        color: {TEXT_COLOR};
    }}
    .pg-hero-badge {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: rgba(37,99,235,0.12);
        color: {ACCENT_COLOR};
        border: 1px solid rgba(37,99,235,0.18);
        border-radius: 999px;
        padding: 0.8rem 1.2rem;
        font-weight: 700;
        font-size: 0.95rem;
    }}
    .pg-card {{
        background: {CARD_BG};
        border: 1px solid {BORDER_COLOR};
        border-radius: 16px;
        padding: 24px;
        margin: 8px 0;
        color: {TEXT_COLOR};
        transition: all 0.2s ease;
    }}
    .pg-metric {{
        background: {CARD_BG};
        border: 1px solid {BORDER_COLOR};
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        transition: all 0.2s ease;
        position: relative;
        overflow: hidden;
        color: {TEXT_COLOR};
    }}
    .pg-metric::before {{
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: linear-gradient(90deg, {ACCENT_COLOR}, {SUCCESS_COLOR}, {DANGER_COLOR});
        animation: shimmer 3s ease infinite;
    }}
    @keyframes shimmer {{
        0%   {{ opacity: 0.5; }}
        50%  {{ opacity: 1; }}
        100% {{ opacity: 0.5; }}
    }}
    .pg-metric-value {{
        font-size: 2.5rem;
        font-weight: 700;
        color: {ACCENT_COLOR};
        margin: 8px 0;
    }}
    .pg-metric-label {{
        font-size: 0.85rem;
        color: {TEXT_SECONDARY};
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    .pg-badge-online {{
        display: inline-block;
        background: rgba(16,185,129,0.12);
        color: {SUCCESS_COLOR};
        border: 1px solid rgba(16,185,129,0.25);
        border-radius: 20px;
        padding: 4px 16px;
        font-size: 0.85rem;
        font-weight: 600;
    }}
    .pg-badge-offline {{
        display: inline-block;
        background: rgba(239,68,68,0.12);
        color: {DANGER_COLOR};
        border: 1px solid rgba(239,68,68,0.25);
        border-radius: 20px;
        padding: 4px 16px;
        font-size: 0.85rem;
        font-weight: 600;
    }}
    .pg-title {{
        font-size: 2.8rem;
        font-weight: 700;
        color: {TEXT_COLOR};
        margin: 0;
    }}
    .pg-feature-tag {{
        display: inline-block;
        background: rgba(229,231,235,0.75);
        color: {TEXT_COLOR};
        border: 1px solid rgba(209,213,219,0.85);
        border-radius: 8px;
        padding: 6px 14px;
        margin: 4px;
        font-size: 0.85rem;
        font-weight: 500;
        transition: all 0.2s ease;
    }}
    hr {{
        border-color: {BORDER_COLOR};
        margin: 24px 0;
    }}
    div[data-testid="stSidebarNav"] {{
        display: none;
    }}
    #MainMenu {{
        visibility: hidden;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

def get_chart_theme():
    colors = st.session_state.get("theme_colors", {})
    is_dark = colors.get("is_dark", True)
    return {
        "paper_bgcolor": colors.get("paper_bg", "rgba(13,17,23,0)"),
        "plot_bgcolor" : colors.get("plot_bg", "rgba(13,17,23,0)"),
        "font_color"   : colors.get("text", "#c9d1d9"),
        "grid_color"   : colors.get("grid", "rgba(48,54,61,0.4)"),
        "accent"       : colors.get("accent", "#58a6ff"),
        "success"      : colors.get("success", "#3fb950"),
        "warning"      : colors.get("warning", "#e3b341"),
        "danger"       : colors.get("danger", "#f85149"),
        "is_dark"      : is_dark
    }

def load_model_info():
    info = {
        "model_type": "Not loaded",
        "scaler_type": "Not loaded",
        "features": [],
        "accuracy": 0,
        "version": "unknown",
        "trained_at": "unknown",
        "loaded": False
    }
    try:
        if os.path.exists(FEATURES_PATH):
            with open(FEATURES_PATH, "r") as f:
                config = json.load(f)
            info["model_type"] = config.get("model_type", "unknown")
            info["scaler_type"] = config.get("scaler_type", "unknown")
            info["features"] = config.get("feature_names", [])
            info["accuracy"] = config.get("accuracy", 0)
            info["version"] = config.get("version", "unknown")
            info["trained_at"] = config.get("trained_at", "unknown")

        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, "rb") as f:
                model = pickle.load(f)
            if hasattr(model, "predict"):
                info["model_type"] = type(model).__name__
                info["loaded"] = True

        if os.path.exists(SCALER_PATH):
            with open(SCALER_PATH, "rb") as f:
                scaler = pickle.load(f)
            if hasattr(scaler, "transform"):
                info["scaler_type"] = type(scaler).__name__
    except Exception as e:
        info["error"] = str(e)
    return info

def check_backend():
    try:
        r = requests.get(BACKEND_URL + "/api/health", timeout=3)
        return r.status_code == 200
    except:
        return False

def get_backend_stats():
    try:
        r = requests.get(BACKEND_URL + "/api/stats", timeout=3)
        if r.status_code == 200:
            return r.json()
        return {}
    except:
        return {}

def run_prediction(features_list, hardware_id="DASHBOARD-USER"):
    """
    Call backend /api/predict so detections are saved to DB
    and visible in Real-Time Monitor.
    Falls back to local model if backend is unavailable.
    features_list order: [cracked, license_invalid, hw_match, debugger, multi_inst, failed_act, payment]
    """
    try:
        payload = {
            "hardware_id": hardware_id,
            "cracked_file_detected": int(features_list[0]),
            "license_invalid":       int(features_list[1]),
            "hardware_id_match":     int(features_list[2]),
            "debugger_detected":     int(features_list[3]),
            "multiple_instances":    int(features_list[4]),
            "failed_activations":    int(features_list[5]),
            "payment_verified":       int(features_list[6]),
        }
        r = requests.post(f"{BACKEND_URL}/api/predict", json=payload, timeout=5)
        if r.status_code == 200:
            data = r.json()
            return {
                "prediction":       1 if data.get("is_piracy") else 0,
                "piracy_score":     data.get("piracy_score", 0),
                "legitimate_score": round(100 - data.get("piracy_score", 0), 2),
                "action":           data.get("action", "ALLOW"),
                "result":           data.get("result", "LEGITIMATE USER")
            }
    except Exception:
        pass

    # --- Local fallback (if backend is offline) ---
    try:
        with open(MODEL_PATH, "rb") as f:
            model = pickle.load(f)
        with open(SCALER_PATH, "rb") as f:
            scaler = pickle.load(f)
        if not hasattr(model, "predict") or not hasattr(scaler, "transform"):
            return {"error": "Model/Scaler invalid"}
        arr = np.array(features_list).reshape(1, -1)
        scaled = scaler.transform(arr)
        pred = model.predict(scaled)[0]
        proba = model.predict_proba(scaled)[0]
        piracy_score = round(proba[1] * 100, 2)
        if piracy_score >= 85:
            action = "BLOCK"
        elif piracy_score >= 60:
            action = "RESTRICT"
        elif piracy_score >= 40:
            action = "WARN"
        else:
            action = "ALLOW"
        return {
            "prediction":       int(pred),
            "piracy_score":     piracy_score,
            "legitimate_score": round(proba[0] * 100, 2),
            "action":           action,
            "result":           "PIRACY DETECTED" if pred == 1 else "LEGITIMATE USER"
        }
    except Exception as e:
        return {"error": str(e)}

def show_animated_header():
    current_time = datetime.now().strftime("%B %d, %Y - %H:%M:%S")
    header_html = f"""
    <div style="text-align: center; padding: 2rem 0;">
        <h1 class="pg-title">🛡️ PiracyGuard AI</h1>
        <p style="color: inherit; font-size: 1.1rem; margin: 8px 0;">
            Intelligent Software Anti-Piracy System v3.2
        </p>
        <div style="margin: 12px 0;">
            <span class="pg-badge-online">PROTECTED</span>
            <span style="margin-left: 12px; color: inherit; font-size: 1rem;">
                {current_time}
            </span>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

def show_overview_page():
    show_animated_header()
    
    backend_ok = check_backend()
    stats = get_backend_stats()
    model_info = load_model_info()
    live_stats = fetch_live_stats()
    
    st.markdown(f"""
    <div class="pg-hero">
        <div>
            <h1>Overview</h1>
            <p>Live performance summary of PiracyGuard AI, including license health, model readiness, and recent detection trends.</p>
        </div>
        <div class="pg-hero-badge">{ 'Connected' if backend_ok else 'Disconnected' }</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 6 Animated Metric Cards (including real-time)
    metrics_html = f"""
    <div style="display: flex; gap: 16px; margin: 24px 0; flex-wrap: wrap;">
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">Total Licenses</div>
            <div class="pg-metric-value">{stats.get('total_licenses', 0)}</div>
        </div>
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">Active Licenses</div>
            <div class="pg-metric-value">{stats.get('active_licenses', 0)}</div>
        </div>
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">Model Accuracy</div>
            <div class="pg-metric-value">{model_info.get('accuracy', 0)}%</div>
        </div>
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">Features</div>
            <div class="pg-metric-value">{len(model_info.get('features', []))}</div>
        </div>
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">🚨 Alerts/Min</div>
            <div class="pg-metric-value" style="color: #f85149;">{live_stats.get('alerts_per_minute', 0)}</div>
        </div>
        <div class="pg-metric" style="flex: 1;">
            <div class="pg-metric-label">⚠️ Total Threats</div>
            <div class="pg-metric-value" style="color: #ffa657;">{live_stats.get('total_threats', 0)}</div>
        </div>
    </div>
    """
    st.markdown(metrics_html, unsafe_allow_html=True)
    
    st.divider()
    
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("Detection Actions Distribution")
        t = get_chart_theme()
        categories = ["BLOCK", "RESTRICT", "WARN", "ALLOW"]
        values = [
            live_stats.get('block_count', random.randint(5, 30)),
            live_stats.get('restrict_count', random.randint(10, 40)),
            live_stats.get('warn_count', random.randint(15, 50)),
            live_stats.get('allow_count', random.randint(50, 150))
        ]
        colors_list = ["#f85149", "#ffa657", "#e3b341", "#3fb950"]
        fig = go.Figure(data=[go.Bar(
            x=categories,
            y=values,
            marker_color=colors_list,
            text=values,
            textposition="auto",
            textfont=dict(color=t["font_color"])
        )])
        fig.update_layout(
            paper_bgcolor=t["paper_bgcolor"],
            plot_bgcolor=t["plot_bgcolor"],
            font=dict(color=t["font_color"], family="Inter, sans-serif"),
            xaxis=dict(title="Action", title_font=dict(color=t["font_color"]), tickfont=dict(color=t["font_color"]), gridcolor=t["grid_color"]),
            yaxis=dict(title="Count", title_font=dict(color=t["font_color"]), tickfont=dict(color=t["font_color"]), gridcolor=t["grid_color"]),
            height=380,
            showlegend=False,
            margin=dict(l=40, r=40, t=20, b=60)
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    
    with col_right:
        st.subheader("7-Day Detection Trend")
        t = get_chart_theme()
        history = fetch_threat_history(7)
        if history:
            dates = [h.get("date", "") for h in history]
            blocks = [h.get("blocks", 0) for h in history]
            restricts = [h.get("restricts", 0) for h in history]
            warns = [h.get("warns", 0) for h in history]
            
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=dates, y=blocks, mode="lines+markers", name="BLOCK", line=dict(color="#f85149", width=3)))
            fig2.add_trace(go.Scatter(x=dates, y=restricts, mode="lines+markers", name="RESTRICT", line=dict(color="#ffa657", width=3)))
            fig2.add_trace(go.Scatter(x=dates, y=warns, mode="lines+markers", name="WARN", line=dict(color="#e3b341", width=3)))
            fig2.update_layout(
                paper_bgcolor=t["paper_bgcolor"],
                plot_bgcolor=t["plot_bgcolor"],
                font=dict(color=t["font_color"]),
                height=380,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No historical data available yet.")
    
    st.divider()
    
    st.subheader("Model Information")
    
    model_short = model_info.get("model_type", "Unknown").replace("RandomForestClassifier", "Random Forest")
    scaler_short = model_info.get("scaler_type", "Unknown").replace("StandardScaler", "Standard Scaler")
    
    model_items = [("Model Type", model_short), ("Accuracy", f"{model_info.get('accuracy', 0)}%"), ("Scaler", scaler_short), ("Version", f"v{model_info.get('version', '2.0')}")]
    
    t = get_chart_theme()
    is_dark = st.session_state.get("dark_mode", True)
    tag_bg = "rgba(88,166,255,0.12)" if is_dark else "rgba(9,105,218,0.08)"
    tag_border = "rgba(88,166,255,0.35)" if is_dark else "rgba(9,105,218,0.25)"
    tag_text = "#58a6ff" if is_dark else "#0969da"
    label_text = "#8b949e" if is_dark else "#57606a"
    
    cols = st.columns(4)
    for i, (label, value) in enumerate(model_items):
        with cols[i]:
            st.markdown(f"""
            <div style="background: {tag_bg}; border: 1px solid {tag_border}; border-radius: 10px; padding: 14px 16px; text-align: center;">
                <div style="font-size: 0.75rem; color: {label_text}; text-transform: uppercase; margin-bottom: 6px;">{label}</div>
                <div style="font-size: 1.1rem; color: {tag_text}; font-weight: 700;">{value}</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown('<h3 style="color: inherit;">Feature Names</h3>', unsafe_allow_html=True)
    features = model_info.get("features", [])
    feature_tags = " ".join([f'<span class="pg-feature-tag">{f.replace("_", " ").title()}</span>' for f in features[:20]])
    st.markdown(feature_tags, unsafe_allow_html=True)

def show_detection_page():
    show_animated_header()
    
    model_info = load_model_info()
    
    if not model_info.get("loaded", False):
        st.markdown("""
        <div class="pg-card">
            <h3 style="color: inherit;">Model Not Loaded</h3>
            <p style="color: inherit;">Run <code>python save_model.py</code> to generate model files.</p>
        </div>
        """, unsafe_allow_html=True)
        st.code("python save_model.py", language="bash")
        return
    
    st.markdown(f"""
    <div class="pg-card">
        <h3 style="color: inherit;">Model Ready</h3>
        <p style="color: inherit;">{model_info['model_type']} - Accuracy: {model_info['accuracy']}%</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<h3 style="color: inherit;">Enter Detection Features</h3>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        cracked = st.selectbox("Cracked File Detected", ["No", "Yes"], key="detect_cracked")
        license_inv = st.selectbox("License Invalid", ["No", "Yes"], key="detect_license_inv")
        hw_match = st.selectbox("Hardware ID Match", ["Yes", "No"], key="detect_hw_match")
        debugger = st.selectbox("Debugger Detected", ["No", "Yes"], key="detect_debugger")
    
    with col2:
        multi_inst = st.selectbox("Multiple Instances", ["No", "Yes"], key="detect_multi")
        failed_act = st.slider("Failed Activations", 0, 500, 0, key="detect_failed")
        payment_ok = st.selectbox("Payment Verified", ["Yes", "No"], key="detect_payment")
    
    def load_pirate():
        st.session_state.detect_cracked = "Yes"
        st.session_state.detect_license_inv = "Yes"
        st.session_state.detect_hw_match = "No"
        st.session_state.detect_debugger = "Yes"
        st.session_state.detect_multi = "Yes"
        st.session_state.detect_failed = 300
        st.session_state.detect_payment = "No"
        st.session_state.run_auto = True

    def load_legit():
        st.session_state.detect_cracked = "No"
        st.session_state.detect_license_inv = "No"
        st.session_state.detect_hw_match = "Yes"
        st.session_state.detect_debugger = "No"
        st.session_state.detect_multi = "No"
        st.session_state.detect_failed = 0
        st.session_state.detect_payment = "Yes"
        st.session_state.run_auto = True

    col_b1, col_b2, col_b3 = st.columns(3)
    with col_b1:
        run_btn = st.button("Run Detection", type="primary", key="btn_run_detection", use_container_width=True)
    with col_b2:
        st.button("Test Pirate Sample", key="btn_test_pirate", on_click=load_pirate, use_container_width=True)
    with col_b3:
        st.button("Test Legitimate Sample", key="btn_test_legit", on_click=load_legit, use_container_width=True)
    
    cracked_val = 1 if cracked == "Yes" else 0
    license_val = 1 if license_inv == "Yes" else 0
    hw_val = 1 if hw_match == "Yes" else 0
    debugger_val = 1 if debugger == "Yes" else 0
    multi_val = 1 if multi_inst == "Yes" else 0
    payment_val = 1 if payment_ok == "Yes" else 0
    
    features = [cracked_val, license_val, hw_val, debugger_val, multi_val, failed_act, payment_val]
    
    if st.session_state.get("run_auto"):
        st.session_state.run_auto = False
        run_btn = True

    if run_btn:
        with st.spinner("Running AI Analysis..."):
            result = run_prediction(features)
        
        if "error" not in result:
            metrics_html = f"""
            <div style="display: flex; gap: 16px; margin: 24px 0;">
                <div class="pg-metric"><div class="pg-metric-label">Piracy Score</div><div class="pg-metric-value">{result['piracy_score']}%</div></div>
                <div class="pg-metric"><div class="pg-metric-label">Legit Score</div><div class="pg-metric-value">{result['legitimate_score']}%</div></div>
                <div class="pg-metric"><div class="pg-metric-label">Action</div><div class="pg-metric-value" style="color: inherit;">{result['action']}</div></div>
            </div>
            """
            st.markdown(metrics_html, unsafe_allow_html=True)
            
            action_map = {"BLOCK": ("PIRACY DETECTED", "error"), "RESTRICT": ("SUSPICIOUS ACTIVITY", "warning"), "WARN": ("LOW SUSPICION", "warning"), "ALLOW": ("LEGITIMATE USER", "success")}
            msg, level = action_map[result['action']]
            if level == "error":
                st.error(msg)
            elif level == "warning":
                st.warning(msg)
            else:
                st.success(msg)
            
            st.subheader("Piracy Risk Score")
            t = get_chart_theme()
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=result["piracy_score"],
                number=dict(font=dict(color=t["font_color"], size=40), suffix="%"),
                gauge=dict(
                    axis=dict(range=[0, 100], tickcolor=t["font_color"], tickfont=dict(color=t["font_color"])),
                    bar=dict(color=t["accent"]),
                    bgcolor="rgba(0,0,0,0)",
                    steps=[
                        dict(range=[0, 40], color="rgba(63,185,80,0.2)"),
                        dict(range=[40, 60], color="rgba(227,179,65,0.2)"),
                        dict(range=[60, 85], color="rgba(255,166,87,0.2)"),
                        dict(range=[85, 100], color="rgba(248,81,73,0.2)")
                    ],
                    threshold=dict(line=dict(color=t["danger"], width=4), thickness=0.75, value=85)
                )
            ))
            fig.update_layout(paper_bgcolor=t["paper_bgcolor"], plot_bgcolor=t["plot_bgcolor"], font=dict(color=t["font_color"]), height=320, margin=dict(l=20, r=20, t=10, b=20))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.error(f"Prediction error: {result['error']}")

def show_license_page():
    show_animated_header()
    
    backend_ok = check_backend()
    
    if not backend_ok:
        st.markdown("""
        <div class="pg-card">
            <h3 style="color: inherit;">Backend Offline</h3>
            <p style="color: inherit;">Start backend server: <code>python backend/app.py</code></p>
        </div>
        """, unsafe_allow_html=True)
        st.code("python backend/app.py", language="bash")
        return
    
    st.markdown('<span class="pg-badge-online">Backend Online</span>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Validate License", "Create License"])
    
    with tab1:
        st.markdown('<h3 style="color: inherit;">Validate License</h3>', unsafe_allow_html=True)
        lic_id = st.text_input("License ID", placeholder="LIC-XXXX-XXXX-XXXX-XXXX", key="validate_license_id")
        hw_id = st.text_input("Hardware ID", placeholder="Enter hardware ID", key="validate_hardware_id")
        sw_key = st.text_input("Software Key", placeholder="SGxx-XXXX-XXXX-XXXX-XXXX", key="validate_software_key")
        validate_btn = st.button("Validate License", type="primary", key="btn_validate_license", use_container_width=True)
        
        if validate_btn:
            if lic_id and hw_id and sw_key:
                with st.spinner("Validating license..."):
                    try:
                        r = requests.post(BACKEND_URL + "/api/license/validate", json={"license_id": lic_id, "hardware_id": hw_id, "software_key": sw_key}, timeout=10)
                        data = r.json()
                        if data.get("valid"):
                            st.success("License is VALID")
                            st.divider()
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.info(f"Type: {data.get('license_type','N/A')}")
                                st.info(f"Email: {data.get('email','N/A')}")
                                st.info(f"Days Remaining: {data.get('days_remaining','N/A')}")
                            with col_b:
                                st.info(f"Expires: {data.get('expires_at','N/A')[:10]}")
                                features = data.get('features', {})
                                st.info(f"Max Plugins: {features.get('max_plugins','N/A')}")
                            st.subheader("Full Response")
                            st.json(data)
                        else:
                            reason = data.get('reason', 'Unknown')
                            if reason == "Device mismatch":
                                st.error("License INVALID: Device Mismatch. This license belongs to a different machine.")
                            elif reason == "License expired":
                                st.error("License INVALID: License has expired. Please renew your license.")
                            elif reason == "License revoked":
                                st.error("License INVALID: License has been revoked.")
                            elif reason == "License not found":
                                st.error("License INVALID: License ID not found.")
                            else:
                                st.error(f"License INVALID: {reason}")
                            st.json(data)
                    except Exception as e:
                        st.error(f"Validation error: {str(e)}")
            else:
                st.warning("Please fill in all fields")
    
    with tab2:
        st.markdown('<h3 style="color: inherit;">Create License</h3>', unsafe_allow_html=True)
        email = st.text_input("Email Address", key="create_email")
        hw_id2 = st.text_input("Hardware ID", placeholder="Device hardware ID", key="create_hardware_id")
        sw_key2 = st.text_input("Software Key", placeholder="Installation key", key="create_software_key")
        lic_type = st.selectbox("License Type", ["standard", "professional", "enterprise"], key="create_license_type")
        pay_id = st.text_input("Payment ID", placeholder="PAY-xxx", key="create_payment_id")
        amount = st.number_input("Amount Paid (INR)", value=999, min_value=0, key="create_amount")
        create_btn = st.button("Create License", type="primary", key="btn_create_license", use_container_width=True)
        
        if create_btn:
            if email and hw_id2 and sw_key2 and pay_id:
                with st.spinner("Creating license..."):
                    try:
                        r = requests.post(BACKEND_URL + "/api/license/create", json={"email": email, "hardware_id": hw_id2, "software_key": sw_key2, "license_type": lic_type, "payment_id": pay_id, "amount_paid": int(amount)}, timeout=10)
                        data = r.json()
                        if r.status_code == 200:
                            st.success("License Created Successfully")
                            st.divider()
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.info(f"License ID: {data.get('license_id','N/A')}")
                                st.info(f"Type: {data.get('license_type','N/A')}")
                            with col_b:
                                st.info(f"Created: {data.get('created_at','N/A')[:10]}")
                                st.info(f"Expires: {data.get('expires_at','N/A')[:10]}")
                            st.subheader("Save Your License ID")
                            st.code(data.get('license_id', 'N/A'), language="text")
                            st.subheader("Full Response")
                            st.json(data)
                        elif r.status_code == 409:
                            st.error("Payment ID already used.")
                        else:
                            st.error(f"Error: {data.get('detail', 'Unknown error')}")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
            else:
                st.warning("Please fill in all required fields")

def show_system_status():
    show_animated_header()
    
    backend_ok = check_backend()
    model_info = load_model_info()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<h3 style="color: inherit;">Component Status</h3>', unsafe_allow_html=True)
        backend_badge = "pg-badge-online" if backend_ok else "pg-badge-offline"
        st.markdown(f'<div class="pg-card"><h4 style="color: inherit;">Backend</h4><span class="{backend_badge}">{"ONLINE" if backend_ok else "OFFLINE"}</span></div>', unsafe_allow_html=True)
        
        model_loaded = model_info.get("loaded", False)
        model_badge = "pg-badge-online" if model_loaded else "pg-badge-offline"
        st.markdown(f'<div class="pg-card"><h4 style="color: inherit;">ML Model</h4><span class="{model_badge}">{"LOADED" if model_loaded else "NOT LOADED"}</span><p style="color: inherit;">{model_info.get("model_type", "N/A")}</p></div>', unsafe_allow_html=True)
        
        features_ok = bool(model_info.get("features"))
        feat_badge = "pg-badge-online" if features_ok else "pg-badge-offline"
        st.markdown(f'<div class="pg-card"><h4 style="color: inherit;">Features</h4><span class="{feat_badge}">{"FOUND (" + str(len(model_info.get("features", []))) + ")" if features_ok else "MISSING"}</span></div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<h3 style="color: inherit;">Quick Actions</h3>', unsafe_allow_html=True)
        if st.button("Fix Model Loading", key="btn_fix_model", use_container_width=True):
            st.code("python save_model.py", language="bash")
        if st.button("Fix Port and Start Backend", key="btn_fix_port", use_container_width=True):
            st.code("python backend/app.py", language="bash")
        if st.button("Start Dashboard", key="btn_start_dash", use_container_width=True):
            st.code("streamlit run frontend/dashboard.py", language="bash")
        if st.button("Kill Port 8000", key="btn_kill_port", use_container_width=True):
            st.code("taskkill /F /IM python.exe", language="bash")
    
    st.divider()
    
    col_info1, col_info2, col_info3 = st.columns(3)
    
    with col_info1:
        st.markdown('<h4 style="color: inherit;">Backend</h4>', unsafe_allow_html=True)
        if backend_ok:
            stats = get_backend_stats()
            st.success("Online")
            st.markdown(f'<div class="pg-card"><pre style="color: inherit;">{json.dumps(stats, indent=2)}</pre></div>', unsafe_allow_html=True)
        else:
            st.error("Offline")
    
    with col_info2:
        st.markdown('<h4 style="color: inherit;">ML Model</h4>', unsafe_allow_html=True)
        for k, v in model_info.items():
            if k != "features":
                st.markdown(f"**{k.replace('_', ' ').title()}:** {v}")
    
    with col_info3:
        st.markdown('<h4 style="color: inherit;">Features</h4>', unsafe_allow_html=True)
        features = model_info.get("features", [])
        feat_tags = " ".join([f'<span class="pg-feature-tag">{f.replace("_", " ").title()}</span>' for f in features])
        st.markdown(feat_tags, unsafe_allow_html=True)
    
    if backend_ok:
        st.divider()
        stats = get_backend_stats()
        stats_html = f"""
        <div style="display: flex; gap: 16px;">
            <div class="pg-metric"><div class="pg-metric-label">Total</div><div class="pg-metric-value">{stats.get('total_licenses', 0)}</div></div>
            <div class="pg-metric"><div class="pg-metric-label">Active</div><div class="pg-metric-value">{stats.get('active_licenses', 0)}</div></div>
            <div class="pg-metric"><div class="pg-metric-label">Revoked</div><div class="pg-metric-value">{stats.get('revoked_licenses', 0)}</div></div>
        </div>
        """
        st.markdown(stats_html, unsafe_allow_html=True)

def show_realtime_page():
    show_animated_header()
    st.header("🔴 Real-Time Detection Monitor")
    
    t = get_chart_theme()
    backend_ok = check_backend()
    
    # Auto-refresh toggle
    col_auto1, col_auto2, col_auto3 = st.columns([1, 2, 1])
    with col_auto2:
        auto_refresh = st.toggle("🔄 Auto Refresh (Live)", value=True, key="rt_auto_toggle")
        refresh_rate = st.slider("Refresh Rate (seconds)", min_value=1, max_value=10, value=3, disabled=not auto_refresh, key="rt_refresh_rate")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("⚡ Run Single Scan Now", key="btn_rt_scan", use_container_width=True):
            run_realtime_scan()
    with col2:
        if st.button("🔄 Refresh Log", key="btn_rt_refresh", use_container_width=True):
            st.rerun()
    with col3:
        if st.button("📊 Clear History", key="btn_rt_clear", use_container_width=True):
            if "rt_alerts" in st.session_state:
                st.session_state.rt_alerts = []
            st.rerun()
    
    st.divider()
    
    # Live Stats
    st.subheader("📊 Live Statistics")
    live_stats = fetch_live_stats()
    
    stat_col1, stat_col2, stat_col3, stat_col4, stat_col5 = st.columns(5)
    with stat_col1:
        st.metric("🚨 Alerts/Min", live_stats.get("alerts_per_minute", 0))
    with stat_col2:
        st.metric("🔴 BLOCK", live_stats.get("block_count", 0))
    with stat_col3:
        st.metric("🟡 RESTRICT", live_stats.get("restrict_count", 0))
    with stat_col4:
        st.metric("📢 WARN", live_stats.get("warn_count", 0))
    with stat_col5:
        st.metric("✅ ALLOW", live_stats.get("allow_count", 0))
    
    st.divider()
    
    # Live Detection Feed
    col_feed, col_scan = st.columns([2, 1])
    
    with col_feed:
        st.subheader("🔴 Live Detection Feed")
        feed_data = fetch_realtime_feed(20)
        
        if feed_data:
            df = pd.DataFrame(feed_data)
            if not df.empty:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
                df["time_str"] = df["timestamp"].dt.strftime("%H:%M:%S")
                df["threat_icon"] = df["is_threat"].apply(lambda x: "🔴" if x else "🟢")
                
                st.dataframe(
                    df[["time_str", "threat_icon", "action", "piracy_score", "response_time_ms"]],
                    use_container_width=True,
                    column_config={
                        "time_str": "Time",
                        "threat_icon": "Status",
                        "action": "Action",
                        "piracy_score": "Score",
                        "response_time_ms": "Response (ms)"
                    },
                    hide_index=True
                )
            else:
                st.info("No detections yet. Run a scan to see real-time alerts.")
        else:
            st.info("Waiting for detections...")
    
    with col_scan:
        st.subheader("🔍 Quick Scan")
        
        with st.form("rt_scan_form"):
            st.markdown("**Detection Features**")
            cracked = st.selectbox("Cracked File", ["No", "Yes"], key="rt_cracked")
            debugger = st.selectbox("Debugger", ["No", "Yes"], key="rt_debugger")
            multi_inst = st.selectbox("Multiple Instances", ["No", "Yes"], key="rt_multi")
            failed_act = st.number_input("Failed Activations", min_value=0, value=0, key="rt_failed")
            payment = st.selectbox("Payment Verified", ["Yes", "No"], key="rt_payment")
            
            submitted = st.form_submit_button("🚀 Run Detection", use_container_width=True, type="primary")
            
            if submitted:
                # license_invalid=0, hw_match=1 assumed for quick scan
                features = [
                    1 if cracked == "Yes" else 0,
                    0,  # license_invalid
                    1,  # hardware_id_match
                    1 if debugger == "Yes" else 0,
                    1 if multi_inst == "Yes" else 0,
                    failed_act,
                    1 if payment == "Yes" else 0
                ]
                
                with st.spinner("Analyzing..."):
                    result = run_prediction(features, hardware_id="RT-MONITOR-SCAN")
                
                if result and "error" not in result:
                    st.success("✅ Scan Complete!")
                    st.metric("Piracy Score", f"{result['piracy_score']}%")
                    action = result['action']
                    if action == "BLOCK":
                        st.error(f"🚫 {action} - Piracy Detected!")
                    elif action == "RESTRICT":
                        st.warning(f"⚠️ {action} - Suspicious")
                    elif action == "WARN":
                        st.info(f"📢 {action} - Check Required")
                    else:
                        st.success(f"✅ {action} - Legitimate")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(f"Error: {result.get('error', 'Unknown')}") 
    
    st.divider()
    
    # Threat History Chart
    st.subheader("📈 Threat History (Last 24 Hours)")
    minute_metrics = fetch_minute_metrics(24)
    
    if minute_metrics:
        df_metrics = pd.DataFrame(minute_metrics)
        df_metrics["minute"] = pd.to_datetime(df_metrics["minute"])
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_metrics["minute"], y=df_metrics["total_requests"], mode="lines", name="Total Requests", line=dict(color="#58a6ff", width=2)))
        fig.add_trace(go.Scatter(x=df_metrics["minute"], y=df_metrics["block_count"], mode="lines", name="BLOCK", line=dict(color="#f85149", width=2)))
        fig.add_trace(go.Scatter(x=df_metrics["minute"], y=df_metrics["restrict_count"], mode="lines", name="RESTRICT", line=dict(color="#ffa657", width=2)))
        
        fig.update_layout(
            paper_bgcolor=t["paper_bgcolor"],
            plot_bgcolor=t["plot_bgcolor"],
            font=dict(color=t["font_color"]),
            height=300,
            margin=dict(l=20, r=20, t=10, b=20)
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No historical data available for chart.")

    st.divider()
    
    # Live Feed Table
    st.subheader("⚡ Live Telemetry Feed")
    feed = fetch_realtime_feed(20)
    
    if feed:
        data = []
        for item in feed:
            data.append({
                "Timestamp": item.get("timestamp", "")[11:19],
                "Action": item.get("action"),
                "Score": f"{item.get('piracy_score', 0)}%",
                "Location": f"{item.get('city', 'Unknown')}, {item.get('country', 'Unknown')}",
                "Cracked": "🚩" if item.get("cracked_file") else "✅",
                "Debug": "🚩" if item.get("debugger_detected") else "✅",
                "Multi": "🚩" if item.get("multiple_instances") else "✅",
                "Latency": f"{item.get('response_time_ms', 0)}ms"
            })
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
    else:
        st.info("No telemetry data received yet.")

    st.divider()
    
    # Threat Log
    st.subheader("📋 Threat Log")
    threats = fetch_live_threats(15)
    
    if threats:
        for threat in threats[:15]:
            timestamp = threat.get("timestamp", "")[:19]
            action = threat.get("action", "UNKNOWN")
            score = threat.get("piracy_score", 0)
            city = threat.get("city", "Unknown")
            
            if action == "BLOCK":
                st.error(f"🔴 [{timestamp}] {action} from {city} - Piracy Score: {score}%")
            elif action == "RESTRICT":
                st.warning(f"🟡 [{timestamp}] {action} from {city} - Piracy Score: {score}%")
            elif action == "WARN":
                st.info(f"📢 [{timestamp}] {action} from {city} - Piracy Score: {score}%")
            else:
                st.success(f"✅ [{timestamp}] {action} - Score: {score}%")
    else:
        st.info("No threat logs yet. Run a scan to generate logs.")
    
    # Auto-refresh logic
    if auto_refresh:
        time.sleep(refresh_rate)
        st.rerun()

def show_threat_map_page():
    show_animated_header()
    
    st.markdown("""
    <div class="pg-hero">
        <div>
            <h1>Global Threat Intelligence</h1>
            <p>Real-time visualization of piracy threats detected across the globe.</p>
        </div>
        <div class="pg-hero-badge">Live Intelligence</div>
    </div>
    """, unsafe_allow_html=True)
    
    feed = fetch_realtime_feed(100)
    
    if feed:
        # Convert to DataFrame for st.map
        map_data = []
        for item in feed:
            if item.get("is_threat") and item.get("lat") and item.get("lon"):
                map_data.append({
                    "lat": item.get("lat"),
                    "lon": item.get("lon"),
                    "city": item.get("city"),
                    "country": item.get("country"),
                    "score": item.get("piracy_score"),
                    "action": item.get("action")
                })
        
        if map_data:
            df = pd.DataFrame(map_data)
            
            col_m1, col_m2 = st.columns([3, 1])
            
            with col_m1:
                st.subheader("Interactive Threat Map")
                # Clean lat/lon for st.map
                map_df = df[["lat", "lon"]].copy()
                st.map(map_df, size=20, color="#f85149")
            
            with col_m2:
                st.subheader("Recent Locations")
                for loc in map_data[:10]:
                    st.markdown(f"""
                    <div style="background: rgba(248,81,73,0.1); border-left: 3px solid #f85149; padding: 8px 12px; margin-bottom: 8px; border-radius: 4px;">
                        <div style="font-size: 0.8rem; font-weight: 700;">{loc['city']}, {loc['country']}</div>
                        <div style="font-size: 0.75rem;">Score: {loc['score']}% | {loc['action']}</div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No threats with location data to display on map.")
    else:
        st.info("Waiting for live telemetry data...")

    st.divider()
    st.subheader("Detailed Threat Intelligence")
    if feed:
        intel_data = []
        for item in feed:
            intel_data.append({
                "Time": item.get("timestamp", "")[11:19],
                "Location": f"{item.get('city')}, {item.get('country')}",
                "Score": f"{item.get('piracy_score')}%",
                "Action": item.get("action"),
                "Latency": f"{item.get('response_time_ms')}ms"
            })
        if intel_data:
            st.table(pd.DataFrame(intel_data[:15]))
        else:
            st.info("No detailed intelligence available.")

def run_realtime_scan():
    """Run a real-time system scan"""
    try:
        import psutil
        CRACK_FILES = ["crack.exe", "keygen.exe", "patch.exe", "loader.exe", "bypass.dll"]
        DEBUGGERS = ["ollydbg.exe", "x64dbg.exe", "x32dbg.exe", "windbg.exe", "ida.exe", "cheatengine.exe"]
        
        crack_found = any(f in os.listdir(".") for f in CRACK_FILES)
        debuggers_found = []
        
        for proc in psutil.process_iter(["name", "pid"]):
            try:
                if proc.info["name"] and proc.info["name"].lower() in DEBUGGERS:
                    debuggers_found.append(proc.info["name"])
            except:
                pass
        
        features = [1 if crack_found else 0, 0, 1, 1 if debuggers_found else 0, 0, 0, 1]
        result = run_prediction(features)
        
        st.session_state["rt_result"] = {
            "result": result,
            "crack_found": crack_found,
            "debuggers": debuggers_found,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
    except ImportError:
        st.error("Install psutil: pip install psutil")
    except Exception as e:
        st.error(f"Scan error: {e}")

def main():
    if "dark_mode" not in st.session_state:
        st.session_state.dark_mode = False
     # Force Light Theme
    st.session_state.dark_mode = False

    inject_css(is_dark=st.session_state.dark_mode)
    
    st.sidebar.markdown("""
    <div style="text-align: center; padding: 1rem;">
        <h2 style="font-size: 1.8rem; color: #111111; margin: 0;">PiracyGuard</h2>
        <p style="color: inherit; font-size: 0.9rem;">AI v3.2</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.divider()
    
    page = st.sidebar.radio("Navigation", ["Overview", "Live Detection", "Real-Time Monitor", "Threat Map", "License Manager", "System Status"], key="sidebar_nav")
    
    st.sidebar.divider()
    
    st.sidebar.markdown('<h4 style="color: inherit;">AI Configuration</h4>', unsafe_allow_html=True)
    auto_response = st.sidebar.toggle("Auto-Response Mode", value=True, help="Automatically block/revoke licenses for severe repeat offenders.")
    if auto_response:
        st.sidebar.caption("✅ Machine Learning Hammer Enabled")
    else:
        st.sidebar.caption("⚠️ Manual Intervention Required")
    
    st.sidebar.divider()
    
    st.sidebar.markdown('<h4 style="color: inherit;">Settings</h4>', unsafe_allow_html=True)
    global BACKEND_URL
    new_url = st.sidebar.text_input("API URL", value=BACKEND_URL, key="sidebar_api_url")
    if new_url != BACKEND_URL:
        BACKEND_URL = new_url
    
    st.sidebar.markdown(f'<span class="{"pg-badge-online" if check_backend() else "pg-badge-offline"}">{"Online" if check_backend() else "Offline"}</span>', unsafe_allow_html=True)
    
    if st.sidebar.button("Refresh Data", key="btn_refresh", use_container_width=True):
        st.rerun()
    
    st.sidebar.divider()
    
    if st.sidebar.button("Switch Theme", key="btn_theme_toggle", use_container_width=True):
        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()
    
    st.sidebar.divider()
    st.sidebar.markdown(f"""
    <div style="text-align: center; color: inherit; font-size: 0.8rem; padding-top: 2rem;">
        PiracyGuard AI v3.2<br>
        {datetime.now().strftime("%B %d, %Y")}
    </div>
    """, unsafe_allow_html=True)
    
    if page == "Overview":
        show_overview_page()
    elif page == "Live Detection":
        show_detection_page()
    elif page == "Real-Time Monitor":
        show_realtime_page()
    elif page == "Threat Map":
        show_threat_map_page()
    elif page == "License Manager":
        show_license_page()
    elif page == "System Status":
        show_system_status()

if __name__ == "__main__":
    main()