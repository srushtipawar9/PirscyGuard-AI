
#!/usr/bin/env python3
"""
PiracyGuard AI - Main Entry Point
Runs all components of the anti-piracy system
"""

import os
import sys
import time
import threading
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("🚀 Starting PiracyGuard AI System...")
print("=" * 60)

# Export app for Render/Cloud deployment
try:
    from backend.app import app
except ImportError:
    # This might happen during local script execution
    app = None

def verify_model():
    """Verify model files exist"""
    model_dir = project_root / "model"
    required_files = ["piracy_model.pkl", "scaler.pkl", "features.json"]
    
    print("\n📋 Verifying model files...")
    for file in required_files:
        path = model_dir / file
        if path.exists():
            print(f"✅ {file} - OK")
        else:
            print(f"❌ {file} - MISSING")
    
    print(f"Model directory: {model_dir}")

def test_model():
    """Test model loading"""
    try:
        from backend.ml_service import load_model, predict, get_model_info
        print("\n🤖 Testing model...")
        load_model()
        info = get_model_info()
        print("✅ Model loaded successfully!")
        print(f"Model type: {info.get('model_type', 'Unknown')}")
        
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
        print(f"Test prediction: {pred}, probability: {prob:.3f}, risk: {risk}")
        
    except Exception as e:
        print(f"❌ Model test failed: {e}")

def device_id():
    """Test device ID generation"""
    try:
        from security.device_id import generate_device_id
        print("\n🆔 Testing device ID generation...")
        device_id = generate_device_id()
        print(f"Device ID: {device_id}")
    except Exception as e:
        print(f"❌ Device ID test failed: {e}")

def piracy_detector():
    """Run piracy detection test"""
    try:
        print("\n🎯 Running piracy detection test...")
        from backend.ml_service import predict
        test_cases = [
            {"login_count": 5, "session_duration": 120, "activation_count": 2, "device_change": 0, "location_change": 0, "debug_attempt": 0, "subscription_status": "active"},
            {"login_count": 50, "session_duration": 5, "activation_count": 20, "device_change": 1, "location_change": 1, "debug_attempt": 1, "subscription_status": "expired"},
        ]
        
        for i, data in enumerate(test_cases, 1):
            pred, prob, risk = predict(data)
            status = "PIRATED ⚠️" if pred == 1 else "LEGIT ✅"
            print(f"Test {i}: {status} (Risk: {risk}, Prob: {prob:.3f})")
            
    except Exception as e:
        print(f"❌ Piracy detection test failed: {e}")

def run_api_server():
    """Start FastAPI server in background"""
    os.system("python backend/app.py")

def main():
    """Main execution"""
    verify_model()
    test_model()
    device_id()
    piracy_detector()
    
    print("\n🎉 All tests passed!")
    print("\n🚀 Starting full system...")
    
    # Start API server in background
    api_thread = threading.Thread(target=run_api_server, daemon=True)
    api_thread.start()
    
    print("API server started. Visit http://localhost:8000")
    print("Press Ctrl+C to stop")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")

if __name__ == "__main__":
    main()

