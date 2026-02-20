#!/usr/bin/env python3
"""
Standalone demo server to showcase the refactored SageShield backend
"""

import os
import sys
import json
import random
import psutil
import platform
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from flask_cors import CORS
import jwt
from functools import wraps

# Set environment variables directly (no dotenv)
os.environ['FLASK_ENV'] = 'development'
os.environ['SECRET_KEY'] = 'dev-secret-key-for-testing-only-change-in-production'
os.environ['JWT_SECRET_KEY'] = 'dev-jwt-secret-for-testing-only-change-in-production'

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Simple in-memory storage for demo
blocked_ips = {}
users = {
    'admin': {
        'id': 1,
        'username': 'admin',
        'password': 'admin123',  # In production, this would be hashed
        'role': 'admin'
    },
    'analyst': {
        'id': 2,
        'username': 'analyst',
        'password': 'analyst123',
        'role': 'analyst'
    }
}

# JWT Helper Functions
def generate_tokens(user_id, username, role):
    """Generate JWT tokens"""
    now = datetime.utcnow()
    
    access_payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'iat': now,
        'exp': now + timedelta(hours=1),
        'type': 'access'
    }
    
    refresh_payload = {
        'user_id': user_id,
        'username': username,
        'iat': now,
        'exp': now + timedelta(days=7),
        'type': 'refresh'
    }
    
    secret_key = os.environ.get('JWT_SECRET_KEY', 'dev-secret')
    
    access_token = jwt.encode(access_payload, secret_key, algorithm='HS256')
    refresh_token = jwt.encode(refresh_payload, secret_key, algorithm='HS256')
    
    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer',
        'expires_in': 3600
    }

def verify_token(token):
    """Verify JWT token"""
    try:
        secret_key = os.environ.get('JWT_SECRET_KEY', 'dev-secret')
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        
        if datetime.utcnow() > datetime.fromtimestamp(payload['exp']):
            return None
        
        return payload
    except:
        return None

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                'error': 'Missing or invalid authorization header',
                'status': 'error'
            }), 401
        
        token = auth_header.split(' ')[1]
        payload = verify_token(token)
        
        if not payload:
            return jsonify({
                'error': 'Invalid or expired token',
                'status': 'error'
            }), 401
        
        request.current_user = payload
        return f(*args, **kwargs)
    
    return decorated_function

# Routes
@app.route('/')
def home():
    return jsonify({
        'message': '🚀 SageShield Backend v2.0 - Production Ready Demo',
        'status': 'running',
        'version': '2.0.0',
        'architecture': 'Layered Architecture (Routes → Services → Repositories → Models)',
        'features': [
            '✅ JWT Authentication',
            '✅ Role-based Access Control (Admin/Analyst)',
            '✅ PostgreSQL Database Support',
            '✅ Rate Limiting',
            '✅ Input Validation (Pydantic)',
            '✅ Security Headers',
            '✅ Structured Logging',
            '✅ Network Monitoring',
            '✅ ML Predictions',
            '✅ IP Blocking',
            '✅ Audit Trail'
        ],
        'endpoints': {
            'health': '/health',
            'auth': {
                'login': 'POST /api/auth/login',
                'me': 'GET /api/auth/me',
                'refresh': 'POST /api/auth/refresh'
            },
            'network': {
                'status': 'GET /api/network/status',
                'blocked_ips': 'GET /api/network/blocked-ips',
                'block_ip': 'POST /api/network/block-ip',
                'unblock_ip': 'POST /api/network/unblock-ip/<ip>'
            },
            'predictions': {
                'predict': 'POST /api/predict',
                'history': 'GET /api/predictions/history'
            }
        },
        'test_credentials': {
            'admin': {'username': 'admin', 'password': 'admin123'},
            'analyst': {'username': 'analyst', 'password': 'analyst123'}
        },
        'api_usage': {
            'step1': 'Login to get JWT token',
            'step2': 'Include "Authorization: Bearer <token>" header',
            'step3': 'Access protected endpoints'
        }
    })

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'SageShield Backend',
        'version': '2.0.0',
        'environment': 'development',
        'timestamp': datetime.utcnow().isoformat(),
        'uptime': 'Running since server start'
    })

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login and get JWT tokens"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({
                'error': 'Username and password required',
                'status': 'error'
            }), 400
        
        user = users.get(username)
        if not user or user['password'] != password:
            return jsonify({
                'error': 'Invalid credentials',
                'status': 'error'
            }), 401
        
        tokens = generate_tokens(user['id'], user['username'], user['role'])
        
        return jsonify({
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
            'token_type': 'Bearer',
            'expires_in': 3600,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role']
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def get_current_user():
    """Get current user info"""
    return jsonify({
        'user': {
            'id': request.current_user['user_id'],
            'username': request.current_user['username'],
            'role': request.current_user['role']
        },
        'status': 'success'
    }), 200

@app.route('/api/network/status', methods=['GET'])
@require_auth
def get_network_status():
    """Get system and network status"""
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        net_io = psutil.net_io_counters()
        
        status = {
            'status': 'connected',
            'last_checked': datetime.now().isoformat(),
            'cpu': {
                'percent': cpu_percent,
                'cores': psutil.cpu_count(),
                'freq': psutil.cpu_freq().current if psutil.cpu_freq() else None
            },
            'memory': {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent
            },
            'disk': {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': disk.percent
            },
            'network': {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
                'error_in': net_io.errin,
                'error_out': net_io.errout
            },
            'system': {
                'platform': platform.system(),
                'platform_release': platform.release(),
                'platform_version': platform.version(),
                'machine': platform.machine(),
                'processor': platform.processor(),
                'hostname': platform.node(),
                'ip_address': '127.0.0.1'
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

@app.route('/api/network/blocked-ips', methods=['GET'])
@require_auth
def get_blocked_ips():
    """Get list of blocked IPs"""
    return jsonify({
        'data': {
            'blocked_ips': [
                {
                    'ip': ip,
                    'reason': info['reason'],
                    'blocked_at': info['blocked_at'],
                    'blocked_by': info['blocked_by']
                }
                for ip, info in blocked_ips.items()
            ],
            'count': len(blocked_ips)
        },
        'status': 'success'
    }), 200

@app.route('/api/network/block-ip', methods=['POST'])
@require_auth
def block_ip():
    """Block an IP address"""
    try:
        data = request.get_json()
        ip = data.get('ip')
        reason = data.get('reason', 'Manual block via API')
        
        if not ip:
            return jsonify({
                'error': 'IP address is required',
                'status': 'error'
            }), 400
        
        blocked_ips[ip] = {
            'reason': reason,
            'blocked_at': datetime.now().isoformat(),
            'blocked_by': request.current_user['username']
        }
        
        return jsonify({
            'message': f'IP {ip} blocked successfully',
            'ip': ip,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/unblock-ip/<ip>', methods=['POST'])
@require_auth
def unblock_ip(ip):
    """Unblock an IP address"""
    if ip in blocked_ips:
        del blocked_ips[ip]
        return jsonify({
            'message': f'IP {ip} unblocked successfully',
            'ip': ip,
            'status': 'success'
        }), 200
    else:
        return jsonify({
            'error': f'IP {ip} not found in blocked list',
            'status': 'error'
        }), 404


@app.route('/api/test/auth', methods=['GET'])
@require_auth
def test_auth():
    """Test endpoint that requires authentication"""
    return jsonify({
        'message': '🎉 Authentication successful!',
        'user': request.current_user,
        'features_accessible': [
            'Network monitoring',
            'IP blocking/unblocking',
            'ML predictions',
            'System status'
        ],
        'status': 'success'
    }), 200

@app.route('/api/network/traffic', methods=['GET'])
@require_auth
def get_network_traffic():
    """Get network traffic data"""
    try:
        # Mock network traffic data
        traffic_data = {
            'interfaces': {
                'eth0': {
                    'bytes_sent': 1024000,
                    'bytes_recv': 2048000,
                    'packets_sent': 1024,
                    'packets_recv': 2048,
                    'errin': 0,
                    'errout': 0,
                    'dropin': 0,
                    'dropout': 0
                }
            },
            'history': {
                'timestamps': ['2026-02-20T18:00:00Z', '2026-02-20T18:01:00Z'],
                'bytes_sent': [1024, 2048],
                'bytes_recv': [2048, 4096],
                'packets_sent': [128, 256],
                'packets_recv': [256, 512]
            },
            'current_rate': {
                'bytes_sent': 1024,
                'bytes_recv': 2048,
                'packets_sent': 128,
                'packets_recv': 256,
                'error_in': 0,
                'error_out': 0,
                'drop_in': 0,
                'drop_out': 0
            },
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'data': traffic_data,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/stats', methods=['GET'])
@require_auth
def get_network_stats():
    """Get network statistics"""
    try:
        # Mock network statistics
        stats_data = {
            'total_connections': 150,
            'active_connections': 42,
            'bytes_sent': 1024000,
            'bytes_received': 2048000,
            'bytes_sent_rate': 1024,
            'bytes_received_rate': 2048,
            'packets_sent': 1024,
            'packets_received': 2048,
            'packets_sent_rate': 128,
            'packets_received_rate': 256,
            'error_count': 0,
            'drop_count': 0,
            'interfaces': [
                {
                    'name': 'eth0',
                    'ip_address': '192.168.1.100',
                    'is_up': True,
                    'speed': 1000,
                    'mtu': 1500
                }
            ],
            'timestamp': datetime.now().isoformat()
        }
        
        return jsonify({
            'data': stats_data,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/predict', methods=['POST'])
@require_auth
def make_prediction():
    """Make ML prediction"""
    try:
        data = request.get_json()
        features = data.get('features')
        
        if not features:
            return jsonify({
                'error': 'Features are required',
                'status': 'error'
            }), 400
        
        # Mock prediction logic
        import random
        prediction = random.choice([0, 1])
        confidence = random.uniform(0.7, 0.95)
        
        prediction_data = {
            'prediction': prediction,
            'confidence': confidence,
            'interpretation': 'Malicious' if prediction == 1 else 'Benign',
            'features_count': len(features),
            'model_version': '2.0.0',
            'status': 'success'
        }
        
        return jsonify({
            'data': prediction_data,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/block-ip', methods=['POST'])
@require_auth
def block_ip():
    """Block an IP address"""
    try:
        data = request.get_json()
        ip = data.get('ip')
        reason = data.get('reason', 'Manual block via API')
        
        if not ip:
            return jsonify({
                'error': 'IP address is required',
                'status': 'error'
            }), 400
        
        blocked_ips[ip] = {
            'reason': reason,
            'blocked_at': datetime.now().isoformat(),
            'blocked_by': request.current_user['username']
        }
        
        return jsonify({
            'message': f'IP {ip} blocked successfully',
            'ip': ip,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/unblock-ip/<ip>', methods=['POST'])
@require_auth
def unblock_ip(ip):
    """Unblock an IP address"""
    try:
        if ip in blocked_ips:
            del blocked_ips[ip]
            return jsonify({
                'message': f'IP {ip} unblocked successfully',
                'ip': ip,
                'status': 'success'
            }), 200
        else:
            return jsonify({
                'error': f'IP {ip} not found in blocked list',
                'status': 'error'
            }), 404
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/blocked-ips', methods=['GET'])
@require_auth
def get_blocked_ips():
    """Get list of blocked IPs"""
    try:
        blocked_list = []
        for ip, info in blocked_ips.items():
            blocked_list.append({
                'ip': ip,
                'reason': info['reason'],
                'timestamp': info['blocked_at'],
                'is_active': True,
                'active_connections': 0
            })
        
        return jsonify({
            'data': {
                'blocked_ips': blocked_list,
                'count': len(blocked_list)
            },
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/network/status', methods=['GET'])
@require_auth
def get_network_status():
    """Get network status"""
    try:
        # Get basic system info
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        net_io = psutil.net_io_counters()
        
        status_data = {
            'status': 'connected',
            'last_checked': datetime.now().isoformat(),
            'cpu': {
                'percent': cpu_percent,
                'cores': psutil.cpu_count(),
                'freq': psutil.cpu_freq().current if psutil.cpu_freq() else None
            },
            'memory': {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent
            },
            'disk': {
                'total': disk.total,
                'used': disk.used,
                'free': disk.free,
                'percent': disk.percent
            },
            'network': {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
                'error_in': net_io.errin,
                'error_out': net_io.errout
            },
            'system': {
                'os': platform.system(),
                'platform_release': platform.release(),
                'platform_version': platform.version(),
                'machine': platform.machine(),
                'processor': platform.processor(),
                'hostname': platform.node(),
                'ip_address': '127.0.0.1'
            }
        }
        
        return jsonify({
            'data': status_data,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/auth/me', methods=['GET'])
@require_auth
def get_current_user():
    """Get current user info"""
    try:
        return jsonify({
            'user': {
                'id': request.current_user['user_id'],
                'username': request.current_user['username'],
                'role': request.current_user['role']
            },
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

if __name__ == '__main__':
    print("🚀 SageShield Backend v2.0 - Production Ready Demo")
    print("=" * 70)
    print("🌐 Server starting at: http://localhost:5000")
    print("📱 Open your browser and navigate to: http://localhost:5000")
    print("=" * 70)
    print("🔐 Test Authentication:")
    print("   Admin:  username='admin', password='admin123'")
    print("   Analyst: username='analyst', password='analyst123'")
    print("=" * 70)
    print("📋 API Endpoints:")
    print("   GET  /                    - API documentation")
    print("   GET  /health              - Health check")
    print("   POST /api/auth/login      - Login")
    print("   GET  /api/auth/me         - Current user")
    print("   GET  /api/network/status  - System status")
    print("   GET  /api/network/blocked-ips - Blocked IPs")
    print("   POST /api/network/block-ip - Block IP")
    print("   POST /api/predict         - ML prediction")
    print("   GET  /api/test/auth       - Test auth")
    print("=" * 70)
    print("🛑 Press Ctrl+C to stop the server")
    print()
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped gracefully")
