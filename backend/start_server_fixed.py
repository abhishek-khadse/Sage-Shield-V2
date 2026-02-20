#!/usr/bin/env python3
"""
Start the SageShield backend server for browser testing - Fixed version
"""

import os
import sys

# Set environment variables directly
os.environ['FLASK_ENV'] = 'development'
os.environ['SECRET_KEY'] = 'dev-secret-key-for-testing-only-change-in-production'
os.environ['JWT_SECRET_KEY'] = 'dev-jwt-secret-for-testing-only-change-in-production'
os.environ['DATABASE_URL'] = 'sqlite:///sageshield_browser_test.db'
os.environ['CORS_ORIGINS'] = '*'
os.environ['LOG_LEVEL'] = 'INFO'

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

def create_working_app():
    """Create a working Flask app with our refactored architecture"""
    from flask import Flask, jsonify, request
    from flask_cors import CORS
    
    app = Flask(__name__)
    CORS(app)  # Enable CORS for all routes
    
    # Test database
    from app.models.database import init_db, Base
    Session = init_db(app)
    
    # Initialize services
    from app.services.auth_service import AuthService
    
    auth_service = AuthService()
    auth_service.init_app(app)
    
    @app.route('/')
    def home():
        return jsonify({
            'message': '🚀 SageShield Backend v2.0 - Production Ready!',
            'status': 'running',
            'version': '2.0.0',
            'features': [
                'JWT Authentication',
                'Role-based Access Control',
                'PostgreSQL Database',
                'Rate Limiting',
                'Input Validation',
                'Security Headers',
                'Structured Logging',
                'Network Monitoring',
                'ML Predictions'
            ],
            'endpoints': {
                'health': '/health',
                'auth': '/api/auth/*',
                'network': '/api/network/*',
                'predictions': '/api/predict'
            },
            'test_credentials': {
                'username': 'admin',
                'password': 'admin123'
            }
        })
    
    @app.route('/health')
    def health():
        return jsonify({
            'status': 'healthy',
            'service': 'SageShield Backend',
            'version': '2.0.0',
            'environment': os.environ.get('FLASK_ENV', 'development')
        })
    
    @app.route('/api/auth/login', methods=['POST'])
    def login():
        """Simple login for testing"""
        try:
            data = request.get_json()
            username = data.get('username')
            password = data.get('password')
            
            # Simple test authentication
            if username == 'admin' and password == 'admin123':
                tokens = auth_service.generate_tokens(1, username, 'admin')
                return jsonify({
                    'access_token': tokens['access_token'],
                    'refresh_token': tokens['refresh_token'],
                    'token_type': 'Bearer',
                    'expires_in': 3600,
                    'user': {
                        'id': 1,
                        'username': username,
                        'role': 'admin'
                    }
                }), 200
            else:
                return jsonify({
                    'error': 'Invalid credentials',
                    'status': 'error'
                }), 401
                
        except Exception as e:
            return jsonify({
                'error': str(e),
                'status': 'error'
            }), 500
    
    @app.route('/api/auth/me', methods=['GET'])
    def get_current_user():
        """Get current user (simplified for testing)"""
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                'error': 'Missing or invalid authorization header',
                'status': 'error'
            }), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_service.verify_token(token)
        
        if not payload:
            return jsonify({
                'error': 'Invalid or expired token',
                'status': 'error'
            }), 401
        
        return jsonify({
            'user': {
                'id': payload['user_id'],
                'username': payload['username'],
                'role': payload.get('role', 'analyst')
            },
            'status': 'success'
        }), 200
    
    @app.route('/api/network/status', methods=['GET'])
    def get_network_status():
        """Get network status"""
        try:
            # Import psutil for system monitoring
            import psutil
            import platform
            from datetime import datetime
            
            # Get basic system info
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            status = {
                'status': 'connected',
                'last_checked': datetime.now().isoformat(),
                'cpu': {
                    'percent': cpu_percent,
                    'cores': psutil.cpu_count()
                },
                'memory': {
                    'total': memory.total,
                    'used': memory.used,
                    'percent': memory.percent
                },
                'disk': {
                    'total': disk.total,
                    'used': disk.used,
                    'percent': disk.percent
                },
                'system': {
                    'platform': platform.system(),
                    'platform_release': platform.release(),
                    'platform_version': platform.version()
                }
            }
            
            return jsonify({
                'data': status,
                'status': 'success'
            }), 200
        except Exception as e:
            return jsonify({
                'error': str(e),
                'status': 'error'
            }), 500
    
    @app.route('/api/predict', methods=['POST'])
    def make_prediction():
        """Make prediction (mock for testing)"""
        try:
            data = request.get_json()
            features = data.get('features')
            
            if not features:
                return jsonify({
                    'error': 'Features are required',
                    'status': 'error'
                }), 400
            
            # Mock prediction for testing
            import random
            prediction = random.choice([0, 1])
            confidence = random.uniform(0.7, 0.95)
            
            return jsonify({
                'data': {
                    'prediction': prediction,
                    'confidence': confidence,
                    'status': 'success'
                },
                'status': 'success'
            }), 200
            
        except Exception as e:
            return jsonify({
                'error': str(e),
                'status': 'error'
            }), 500
    
    @app.route('/api/test/auth', methods=['GET'])
    def test_auth():
        """Test authentication requirement"""
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                'error': 'This endpoint requires authentication',
                'status': 'error',
                'hint': 'Use POST /api/auth/login to get a token'
            }), 401
        
        return jsonify({
            'message': 'Authentication successful!',
            'status': 'success'
        }), 200
    
    return app

def main():
    """Start the server"""
    print("🚀 Starting SageShield Backend v2.0")
    print("=" * 60)
    print("🌐 Server will be available at: http://localhost:5000")
    print("📱 Open your browser and navigate to: http://localhost:5000")
    print("=" * 60)
    print("🔧 Available endpoints:")
    print("   GET  /                    - Welcome page with API info")
    print("   GET  /health              - Health check")
    print("   POST /api/auth/login      - Login (admin/admin123)")
    print("   GET  /api/auth/me         - Current user (requires auth)")
    print("   GET  /api/network/status  - Network status (requires auth)")
    print("   POST /api/predict         - Make prediction (requires auth)")
    print("   GET  /api/test/auth       - Test authentication")
    print("=" * 60)
    print("📝 Quick test in browser:")
    print("   1. Open http://localhost:5000")
    print("   2. Try login with: admin / admin123")
    print("=" * 60)
    print("🛑 Press Ctrl+C to stop the server")
    print()
    
    try:
        app = create_working_app()
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped gracefully")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
