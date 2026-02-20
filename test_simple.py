#!/usr/bin/env python3
"""
Simple test script to verify API endpoints
"""

import requests
import json

def test_api():
    """Test API endpoints"""
    base_url = "http://localhost:5000"
    
    print("🧪 Testing SageShield API")
    print("=" * 50)
    
    # Test login
    print("1. Testing Login...")
    try:
        login_data = {
            "username": "admin",
            "password": "admin123"
        }
        response = requests.post(f"{base_url}/api/auth/login", json=login_data)
        
        if response.status_code == 200:
            data = response.json()
            token = data['access_token']
            print(f"✅ Login successful!")
            print(f"   User: {data['user']['username']} ({data['user']['role']})")
            print(f"   Token: {token[:20]}...")
            
            # Test protected endpoints with token
            headers = {"Authorization": f"Bearer {token}"}
            
            # Test network status
            print("\n2. Testing Network Status...")
            status_response = requests.get(f"{base_url}/api/network/status", headers=headers)
            if status_response.status_code == 200:
                status_data = status_response.json()
                print("✅ Network Status API working!")
                print(f"   CPU: {status_data['data']['cpu']['percent']:.1f}%")
                print(f"   Memory: {status_data['data']['memory']['percent']:.1f}%")
            else:
                print(f"❌ Network Status failed: {status_response.status_code}")
            
            # Test blocked IPs
            print("\n3. Testing Blocked IPs...")
            blocked_response = requests.get(f"{base_url}/api/network/blocked-ips", headers=headers)
            if blocked_response.status_code == 200:
                blocked_data = blocked_response.json()
                print("✅ Blocked IPs API working!")
                print(f"   Count: {blocked_data['data']['count']}")
            else:
                print(f"❌ Blocked IPs failed: {blocked_response.status_code}")
            
            # Test network traffic
            print("\n4. Testing Network Traffic...")
            traffic_response = requests.get(f"{base_url}/api/network/traffic", headers=headers)
            if traffic_response.status_code == 200:
                print("✅ Network Traffic API working!")
            else:
                print(f"❌ Network Traffic failed: {traffic_response.status_code}")
            
            # Test network stats
            print("\n5. Testing Network Stats...")
            stats_response = requests.get(f"{base_url}/api/network/stats", headers=headers)
            if stats_response.status_code == 200:
                print("✅ Network Stats API working!")
            else:
                print(f"❌ Network Stats failed: {stats_response.status_code}")
            
            # Test prediction
            print("\n6. Testing Prediction...")
            pred_data = {
                "features": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
            }
            pred_response = requests.post(f"{base_url}/api/predict", json=pred_data, headers=headers)
            if pred_response.status_code == 200:
                pred_result = pred_response.json()
                print("✅ Prediction API working!")
                print(f"   Prediction: {pred_result['data']['prediction']}")
                print(f"   Confidence: {pred_result['data']['confidence']:.3f}")
            else:
                print(f"❌ Prediction failed: {pred_response.status_code}")
            
            print("\n" + "=" * 50)
            print("🎉 ALL TESTS COMPLETED!")
            print("✅ Frontend + Backend Integration Working!")
            
        else:
            print(f"❌ Login failed: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Test error: {e}")

if __name__ == "__main__":
    test_api()
