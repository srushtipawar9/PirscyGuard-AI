"""
PiracyGuard AI - Client Plugin Simulation
Simulates a software plugin that collects usage data and sends to the API
"""
import requests
import random
import time
import json
from datetime import datetime
from typing import Dict, Any, Optional

# API Configuration
API_BASE_URL = "http://localhost:8000"
API_TOKEN = "demo-token-12345"  # Demo token for testing


class PiracyGuardPlugin:
    """Client plugin that monitors software usage and reports to API"""
    
    def __init__(self, api_token: str = API_TOKEN, base_url: str = API_BASE_URL):
        self.api_token = api_token
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        })
    
    def collect_usage_data(self) -> Dict[str, Any]:
        """Collect mock usage data with simulated IP for geolocation"""
        ip_pool = [
            "103.21.124.5", "192.0.2.1", "172.16.254.1", "8.8.8.8", 
            "1.1.1.1", "2.2.2.2", "3.3.3.3", "4.4.4.4", "5.5.5.5", "6.6.6.6"
        ]
        
        usage_patterns = [
            # Normal usage
            {
                "hardware_id": f"HW-USER-{random.randint(1000, 9999)}",
                "cracked_file_detected": 0,
                "license_invalid": 0,
                "hardware_id_match": 1,
                "debugger_detected": 0,
                "multiple_instances": 0,
                "failed_activations": 0,
                "payment_verified": 1,
                "ip_address": random.choice(ip_pool)
            },
            # Suspicious usage - high activity
            {
                "hardware_id": "HW-PIRATE-9999",
                "cracked_file_detected": 1,
                "license_invalid": 1,
                "hardware_id_match": 0,
                "debugger_detected": 1,
                "multiple_instances": 1,
                "failed_activations": random.randint(5, 50),
                "payment_verified": 0,
                "ip_address": random.choice(ip_pool)
            },
            # Trial user
            {
                "hardware_id": f"HW-TRIAL-{random.randint(1000, 9999)}",
                "cracked_file_detected": 0,
                "license_invalid": 0,
                "hardware_id_match": 1,
                "debugger_detected": 0,
                "multiple_instances": 0,
                "failed_activations": 1,
                "payment_verified": 0,
                "ip_address": random.choice(ip_pool)
            }
        ]
        
        # Randomly select a usage pattern (weighted)
        weights = [0.6, 0.3, 0.1] 
        pattern = random.choices(usage_patterns, weights=weights)[0]
        
        return pattern
    
    def send_prediction_request(self, usage_data: Dict[str, Any]) -> Optional[Dict]:
        """Send usage data to API for piracy prediction"""
        try:
            response = self.session.post(
                f"{self.base_url}/api/predict",
                json=usage_data
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.ConnectionError:
            print("Error: Could not connect to API. Is the server running?")
            return None
        except Exception as e:
            print(f"Error: {str(e)}")
            return None
    
    def check_license(self, license_key: str) -> bool:
        """Verify license key (mock implementation)"""
        # Simulate license check
        return len(license_key) >= 10
    
    def get_device_fingerprint(self) -> str:
        """Get device fingerprint (mock implementation)"""
        # In real implementation, would use hardware IDs
        return f"device_{random.randint(1000, 9999)}"
    
    def run(self, num_requests: int = 5, delay: float = 2.0):
        """
        Run the plugin simulation
        
        Args:
            num_requests: Number of requests to send
            delay: Delay between requests in seconds
        """
        print("=" * 50)
        print("[*] PiracyGuard AI - Client Plugin")
        print("=" * 50)
        print(f"API URL: {self.base_url}")
        print(f"Token: {self.api_token[:10]}...")
        print("=" * 50)
        
        for i in range(num_requests):
            print(f"\n[>] Request {i+1}/{num_requests}")
            print("-" * 30)
            
            # Collect usage data
            usage_data = self.collect_usage_data()
            print(f"[IN] Usage Data:")
            for key, value in usage_data.items():
                print(f"   {key}: {value}")
            
            # Send to API
            print("\n[OUT] Sending to API...")
            result = self.send_prediction_request(usage_data)
            
            if result:
                print("\n[RESPONSE] API Response:")
                print(f"   Prediction: {result.get('result')}")
                print(f"   Piracy Score: {result.get('piracy_score', 0):.2f}")
                print(f"   Action: {result.get('action')}")
                print(f"   Confidence: {result.get('confidence', 0):.2f}%")
            else:
                print("[ERROR] Failed to get prediction")
            
            # Wait before next request
            if i < num_requests - 1:
                time.sleep(delay)
        
        print("\n" + "=" * 50)
        print("[DONE] Plugin simulation complete!")
        print("=" * 50)


def main():
    """Main function to run the plugin"""
    plugin = PiracyGuardPlugin()
    plugin.run(num_requests=5, delay=1.0)


if __name__ == "__main__":
    main()
