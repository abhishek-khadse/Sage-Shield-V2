from flask import Blueprint, request, jsonify
from ..services.auth_service import AuthService, require_auth, require_admin
from ..schemas.request_schemas import (
    LoginRequest, RefreshTokenRequest, CreateUserRequest, 
    UpdateUserRequest, ErrorResponse
)
from ..repositories.user_repository import UserRepository
from ..models.database import get_db_session
from pydantic import ValidationError

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return tokens"""
    try:
        data = request.get_json()
        login_data = LoginRequest(**data)
        
        auth_service = AuthService()
        result = auth_service.authenticate_user(
            login_data.username, 
            login_data.password
        )
        
        if not result:
            return jsonify({
                'error': 'Invalid username or password',
                'status': 'error'
            }), 401
        
        return jsonify(result), 200
        
    except ValidationError as e:
        return jsonify({
            'error': 'Validation error',
            'details': str(e),
            'status': 'error'
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Authentication failed',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token using refresh token"""
    try:
        data = request.get_json()
        refresh_data = RefreshTokenRequest(**data)
        
        auth_service = AuthService()
        tokens = auth_service.refresh_access_token(refresh_data.refresh_token)
        
        if not tokens:
            return jsonify({
                'error': 'Invalid or expired refresh token',
                'status': 'error'
            }), 401
        
        return jsonify(tokens), 200
        
    except ValidationError as e:
        return jsonify({
            'error': 'Validation error',
            'details': str(e),
            'status': 'error'
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Token refresh failed',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """Get current user information"""
    try:
        return jsonify({
            'user': request.current_user,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get user information',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/users', methods=['GET'])
@require_admin
def get_users():
    """Get all users (admin only)"""
    try:
        session = get_db_session()
        user_repo = UserRepository(session)
        users = user_repo.get_all_users()
        
        user_list = []
        for user in users:
            user_list.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            })
        
        session.close()
        
        return jsonify({
            'users': user_list,
            'count': len(user_list),
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get users',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/users', methods=['POST'])
@require_admin
def create_user():
    """Create a new user (admin only)"""
    try:
        data = request.get_json()
        user_data = CreateUserRequest(**data)
        
        session = get_db_session()
        user_repo = UserRepository(session)
        
        # Check if user already exists
        existing_user = user_repo.get_user_by_username(user_data.username)
        if existing_user:
            session.close()
            return jsonify({
                'error': 'Username already exists',
                'status': 'error'
            }), 409
        
        existing_email = user_repo.get_user_by_email(user_data.email)
        if existing_email:
            session.close()
            return jsonify({
                'error': 'Email already exists',
                'status': 'error'
            }), 409
        
        # Create user
        user = user_repo.create_user(
            username=user_data.username,
            email=user_data.email,
            password=user_data.password,
            role=user_data.role
        )
        
        result = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat()
        }
        
        session.close()
        
        return jsonify({
            'user': result,
            'message': 'User created successfully',
            'status': 'success'
        }), 201
        
    except ValidationError as e:
        return jsonify({
            'error': 'Validation error',
            'details': str(e),
            'status': 'error'
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Failed to create user',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@require_admin
def update_user(user_id):
    """Update user information (admin only)"""
    try:
        data = request.get_json()
        update_data = UpdateUserRequest(**data)
        
        session = get_db_session()
        user_repo = UserRepository(session)
        
        user = user_repo.get_user_by_id(user_id)
        if not user:
            session.close()
            return jsonify({
                'error': 'User not found',
                'status': 'error'
            }), 404
        
        # Update user fields
        if update_data.email is not None:
            # Check if email is already taken by another user
            existing_email = user_repo.get_user_by_email(update_data.email)
            if existing_email and existing_email.id != user_id:
                session.close()
                return jsonify({
                    'error': 'Email already exists',
                    'status': 'error'
                }), 409
            user.email = update_data.email
        
        if update_data.role is not None:
            user.role = update_data.role
        
        if update_data.is_active is not None:
            user.is_active = update_data.is_active
        
        session.commit()
        
        result = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat(),
            'last_login': user.last_login.isoformat() if user.last_login else None
        }
        
        session.close()
        
        return jsonify({
            'user': result,
            'message': 'User updated successfully',
            'status': 'success'
        }), 200
        
    except ValidationError as e:
        return jsonify({
            'error': 'Validation error',
            'details': str(e),
            'status': 'error'
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Failed to update user',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/users/<int:user_id>', methods=['DELETE'])
@require_admin
def delete_user(user_id):
    """Deactivate user (admin only)"""
    try:
        session = get_db_session()
        user_repo = UserRepository(session)
        
        user = user_repo.deactivate_user(user_id)
        if not user:
            session.close()
            return jsonify({
                'error': 'User not found',
                'status': 'error'
            }), 404
        
        session.close()
        
        return jsonify({
            'message': f'User {user.username} deactivated successfully',
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to deactivate user',
            'details': str(e),
            'status': 'error'
        }), 500

@auth_bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """Logout user (client-side token removal)"""
    return jsonify({
        'message': 'Logout successful',
        'status': 'success'
    }), 200
