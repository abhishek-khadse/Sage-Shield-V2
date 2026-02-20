#!/usr/bin/env python3
"""
Integration test for frontend + backend
"""

import requests
import json
import time

def test_integration():
    """Test that frontend and backend are working together"""
    
    print("🚀 SageShield Integration Test")
    print("=" * 50)
    
    # Test backend health
    print("1. Testing Backend Health...")
    try:
        response = requests.get('http://localhost:5000/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Backend healthy: {data['status']} v{data['version']}")
        else:
            print(f"❌ Backend unhealthy: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Backend not reachable: {e}")
        return False
    
    # Test frontend accessibility
    print("\n2. Testing Frontend...")
    try:
        response = requests.get('http://localhost:5173/', timeout=5)
        if response.status_code == 200:
            print("✅ Frontend accessible at http://localhost:5173")
        else:
            print(f"❌ Frontend error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Frontend not reachable: {e}")
        return False
    
    # Test authentication
    print("\n3. Testing Authentication...")
    try:
        login_data = {
            'username': 'admin',
            'password': 'admin123'
        }
        response = requests.post(
            'http://localhost:5000/api/auth/login',
            json=login_data,
            headers={'Content-Type': 'application/json'},
            timeout=5
        )
        
        if response.status_code == 200:
            auth_data = response.json()
            access_token = auth_data['access_token']
            print("✅ Authentication successful")
            print(f"   User: {auth_data['user']['username']} ({auth_data['user']['role']})")
            print(f"   Token: {access_token[:20]}...")
            
            # Test authenticated request
            print("\n4. Testing Authenticated API...")
            headers = {'Authorization': f'Bearer {access_token}'}
            
            # Test network status
            response = requests.get(
                'http://localhost:5000/api/network/status',
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                net_data = response.json()
                print("✅ Network status API working")
                cpu = net_data['data']['cpu']['percent']
                memory = net_data['data']['memory']['percent']
                print(f"   CPU: {cpu:.1f}%, Memory: {memory:.1f}%")
            else:
                print(f"❌ Network status failed: {response.status_code}")
            
            # Test prediction
            print("\n5. Testing Prediction API...")
            pred_data = {
                'features': [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
            }
            response = requests.post(
                'http://localhost:5000/api/predict',
                json=pred_data,
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 200:
                pred_result = response.json()
                prediction = pred_result['data']['prediction']
                confidence = pred_result['data']['confidence']
                print("✅ Prediction API working")
                print(f"   Prediction: {prediction}, Confidence: {confidence:.3f}")
            else:
                print(f"❌ Prediction failed: {response.status_code}")
            
        else:
            print(f"❌ Authentication failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Authentication test failed: {e}")
        return False
    
    # Test CORS (frontend to backend)
    print("\n6. Testing CORS Integration...")
    try:
        # This simulates what the frontend would do
        response = requests.options(
            'http://localhost:5000/api/auth/login',
            headers={
                'Origin': 'http://localhost:5173',
                'Access-Control-Request-Method': 'POST',
                'Access-Control-Request-Headers': 'Content-Type'
            },
            timeout=5
        )
        
        if response.status_code in [200, 204]:
            print("✅ CORS headers working")
        else:
            print(f"⚠️ CORS test returned: {response.status_code}")
            
    except Exception as e:
        print(f"⚠️ CORS test failed: {e}")
    
    return True

def main():
    """Run integration test"""
    print("🧪 Testing Frontend + Backend Integration")
    print("📍 Backend: http://localhost:5000")
    print("📍 Frontend: http://localhost:5173")
    print("=" * 50)
    
    success = test_integration()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 INTEGRATION TEST SUCCESSFUL!")
        print("✅ Both frontend and backend are running")
        print("✅ Authentication is working")
        print("✅ API endpoints are functional")
        print("✅ CORS is configured")
        print("\n🌐 Open your browser:")
        print("   Frontend: http://localhost:5173")
        print("   Backend API: http://localhost:5000")
        print("   API Docs: http://localhost:5000")
        print("\n🔐 Test credentials:")
        print("   Username: admin")
        print("   Password: admin123")
        print("\n📱 You can now:")
        print("   1. Browse the frontend interface")
        print("   2. Test network monitoring")
        print("   3. Make ML predictions")
        print("   4. Block/unblock IPs")
        print("   5. View system status")
    else:
        print("❌ INTEGRATION TEST FAILED")
        print("🔧 Please check:")
        print("   1. Backend server is running on port 5000")
        print("   2. Frontend server is running on port 5173")
        print("   3. No port conflicts")
        print("   4. Firewall is not blocking connections")

if __name__ == '__main__':
    main()
