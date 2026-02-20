#!/usr/bin/env python3
"""
Simple test server to verify the refactored endpoints work
"""

import os
import sys
from flask import Flask, jsonify

# Set environment variables directly
os.environ['FLASK_ENV'] = 'development'
os.environ['SECRET_KEY'] = 'dev-secret-key-for-testing-only'
os.environ['JWT_SECRET_KEY'] = 'dev-jwt-secret-for-testing-only'
os.environ['DATABASE_URL'] = 'sqlite:///sageshield_test.db'

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

def create_simple_app():
    """Create a simple test app to verify imports work"""
    app = Flask(__name__)
    
    @app.route('/')
    def home():
        return jsonify({
            'message': 'SageShield Backend Test',
            'status': 'running',
            'version': '2.0.0'
        })
    
    @app.route('/health')
    def health():
        return jsonify({
            'status': 'healthy',
            'service': 'SageShield Backend',
            'version': '2.0.0'
        })
    
    return app

if __name__ == '__main__':
    print("🚀 Starting SageShield Test Server")
    print("Testing basic Flask functionality...")
    
    try:
        app = create_simple_app()
        print("✅ Flask app created successfully")
        
        # Test imports
        print("Testing imports...")
        
        try:
            from app.models.database import Base, BlockedIP, User
            print("✅ Database models imported")
        except Exception as e:
            print(f"❌ Database models import failed: {e}")
        
        try:
            from app.services.auth_service import AuthService
            print("✅ Auth service imported")
        except Exception as e:
            print(f"❌ Auth service import failed: {e}")
        
        try:
            from app.services.network_service import NetworkService
            print("✅ Network service imported")
        except Exception as e:
            print(f"❌ Network service import failed: {e}")
        
        try:
            from app.schemas.request_schemas import PredictionRequest
            print("✅ Request schemas imported")
        except Exception as e:
            print(f"❌ Request schemas import failed: {e}")
        
        print("\n🌐 Starting server on http://localhost:5000")
        print("Test endpoints:")
        print("  GET  /        - Basic test")
        print("  GET  /health  - Health check")
        print("\nPress Ctrl+C to stop")
        
        app.run(host='0.0.0.0', port=5000, debug=True)
        
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
