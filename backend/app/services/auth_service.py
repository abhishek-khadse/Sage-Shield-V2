import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from werkzeug.security import check_password_hash
from ..repositories.user_repository import UserRepository
from ..models.database import get_db_session
from flask import current_app

class AuthService:
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
    
    def generate_tokens(self, user_id: int, username: str, role: str) -> Dict[str, str]:
        """Generate access and refresh tokens"""
        now = datetime.utcnow()
        
        # Access token (short-lived)
        access_payload = {
            'user_id': user_id,
            'username': username,
            'role': role,
            'iat': now,
            'exp': now + timedelta(hours=1),  # 1 hour expiry
            'type': 'access'
        }
        
        # Refresh token (long-lived)
        refresh_payload = {
            'user_id': user_id,
            'username': username,
            'iat': now,
            'exp': now + timedelta(days=7),  # 7 days expiry
            'type': 'refresh'
        }
        
        secret_key = self.app.config.get('SECRET_KEY', 'dev-secret-key')
        
        access_token = jwt.encode(access_payload, secret_key, algorithm='HS256')
        refresh_token = jwt.encode(refresh_payload, secret_key, algorithm='HS256')
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer',
            'expires_in': 3600  # 1 hour in seconds
        }
    
    def verify_token(self, token: str, token_type: str = 'access') -> Optional[Dict[str, Any]]:
        """Verify and decode a JWT token"""
        try:
            secret_key = self.app.config.get('SECRET_KEY', 'dev-secret-key')
            payload = jwt.decode(token, secret_key, algorithms=['HS256'])
            
            # Check token type
            if payload.get('type') != token_type:
                return None
            
            # Check expiration
            if datetime.utcnow() > datetime.fromtimestamp(payload['exp']):
                return None
            
            return payload
            
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def refresh_access_token(self, refresh_token: str) -> Optional[Dict[str, str]]:
        """Generate new access token from refresh token"""
        payload = self.verify_token(refresh_token, 'refresh')
        
        if not payload:
            return None
        
        # Get user info to ensure still valid
        session = get_db_session(self.app)
        user_repo = UserRepository(session)
        user = user_repo.get_user_by_id(payload['user_id'])
        session.close()
        
        if not user or not user.is_active:
            return None
        
        # Generate new tokens
        return self.generate_tokens(user.id, user.username, user.role)
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return tokens"""
        session = get_db_session(self.app)
        user_repo = UserRepository(session)
        user = user_repo.authenticate_user(username, password)
        session.close()
        
        if not user:
            return None
        
        # Generate tokens
        tokens = self.generate_tokens(user.id, user.username, user.role)
        
        return {
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'last_login': user.last_login.isoformat() if user.last_login else None
            },
            **tokens
        }
    
    def get_current_user(self, token: str) -> Optional[Dict[str, Any]]:
        """Get current user from token"""
        payload = self.verify_token(token)
        
        if not payload:
            return None
        
        session = get_db_session(self.app)
        user_repo = UserRepository(session)
        user = user_repo.get_user_by_id(payload['user_id'])
        session.close()
        
        if not user or not user.is_active:
            return None
        
        return {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'last_login': user.last_login.isoformat() if user.last_login else None
        }

def require_auth(f):
    """Decorator to require authentication"""
    from functools import wraps
    from flask import request, jsonify, current_app
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid authorization header'}), 401
        
        token = auth_header.split(' ')[1]
        auth_service = AuthService(current_app)
        user = auth_service.get_current_user(token)
        
        if not user:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Add user to request context
        request.current_user = user
        return f(*args, **kwargs)
    
    return decorated_function

def require_role(required_role: str):
    """Decorator to require specific role"""
    def decorator(f):
        from functools import wraps
        from flask import request, jsonify
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(request, 'current_user'):
                return jsonify({'error': 'Authentication required'}), 401
            
            user_role = request.current_user['role']
            
            # Admin can access everything
            if user_role == 'admin':
                return f(*args, **kwargs)
            
            # Check specific role requirement
            if user_role != required_role:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator

def require_admin(f):
    """Decorator to require admin role"""
    return require_role('admin')(f)
