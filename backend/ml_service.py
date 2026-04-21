"""
ML Service - Loads and runs the piracy detection model
"""
import joblib
import os
import numpy as np
from typing import Dict, Any, Tuple, Optional

# Model paths
MODEL_PATH = "model/piracy_model.pkl"
SCALER_PATH = "model/scaler.pkl"
FEATURES_PATH = "model/features.json"

# Global model and scaler
_model = None
_scaler = None
_feature_columns = None


def load_model():
    """Load the trained ML model, scaler, and feature columns"""
    global _model, _scaler, _feature_columns
    
    if _model is None:
        print(f"Loading model from {MODEL_PATH}...")
        _model = joblib.load(MODEL_PATH)
        print("Model loaded successfully!")
    
    if _scaler is None and os.path.exists(SCALER_PATH):
        print(f"Loading scaler from {SCALER_PATH}...")
        _scaler = joblib.load(SCALER_PATH)
        print("Scaler loaded successfully!")
    
    if _feature_columns is None and os.path.exists(FEATURES_PATH):
        import json
        with open(FEATURES_PATH, 'r') as f:
            _feature_columns = json.load(f)
        print(f"Feature columns loaded: {_feature_columns}")
    
    return _model, _scaler, _feature_columns


def preprocess_input(data: Dict[str, Any]) -> np.ndarray:
    """Preprocess input data for prediction"""
    # Load model to get feature columns
    model, scaler, feature_cols = load_model()
    
    # Map subscription status to numeric
    subscription_map = {'active': 1, 'trial': 0.5, 'expired': 0}
    sub_status = data.get('subscription_status', 'unknown')
    sub_numeric = subscription_map.get(sub_status.lower(), 0)
    
    # Create feature array in the correct order
    features = [
        data.get('login_count', 0),
        data.get('session_duration', 0),
        data.get('activation_count', 0),
        data.get('device_change', 0),
        data.get('location_change', 0),
        data.get('debug_attempt', 0),
        sub_numeric
    ]
    
    # Apply scaler if available
    if scaler is not None:
        features = scaler.transform([features])
    
    return np.array(features)


def predict(input_data: Dict[str, Any]) -> Tuple[int, float, str]:
    """
    Make a prediction on input data
    
    Returns:
        tuple: (prediction, probability, risk_level)
            - prediction: 0 (legitimate) or 1 (pirated)
            - probability: probability of being pirated
            - risk_level: LOW, MEDIUM, or HIGH
    """
    model, _, _ = load_model()
    
    # Preprocess input
    features = preprocess_input(input_data)
    
    # Make prediction
    prediction = model.predict(features)[0]
    
    # Get probability
    if hasattr(model, 'predict_proba'):
        proba = model.predict_proba(features)[0]
        probability = float(proba[1])  # Probability of class 1 (pirated)
    else:
        # If model doesn't support probability, use decision function
        probability = float(model.decision_function(features)[0])
        probability = 1 / (1 + np.exp(-probability))  # Sigmoid
    
    # Determine risk level
    if probability < 0.3:
        risk_level = "LOW"
    elif probability < 0.7:
        risk_level = "MEDIUM"
    else:
        risk_level = "HIGH"
    
    return int(prediction), probability, risk_level


def get_model_info() -> Dict[str, Any]:
    """Get information about the loaded model"""
    model, scaler, feature_cols = load_model()
    
    return {
        "model_type": type(model).__name__,
        "model_path": MODEL_PATH,
        "scaler_loaded": scaler is not None,
        "feature_columns": feature_cols
    }


if __name__ == "__main__":
    # Test the service
    load_model()
    info = get_model_info()
    print(f"Model Info: {info}")
    
    # Test prediction
    test_data = {
        "login_count": 5,
        "session_duration": 120.0,
        "activation_count": 2,
        "device_change": 0,
        "location_change": 0,
        "debug_attempt": 0,
        "subscription_status": "active"
    }
    
    pred, prob, risk = predict(test_data)
    print(f"Test Prediction: {pred}, Probability: {prob:.4f}, Risk: {risk}")

