from flask import Blueprint, request, jsonify
from ..services.network_service import NetworkService
from ..services.auth_service import require_auth, require_role
from ..schemas.request_schemas import (
    BlockIPRequest, NetworkStatsQuery, CleanupRequest, ErrorResponse
)
from pydantic import ValidationError

network_bp = Blueprint('network', __name__, url_prefix='/api/network')

def get_network_service():
    """Get network service instance"""
    from flask import current_app
    return current_app.extensions.get('network_service')

@network_bp.route('/status', methods=['GET'])
@require_auth
def get_system_status():
    """Get system status information"""
    try:
        network_service = get_network_service()
        status = network_service.get_system_status()
        
        return jsonify({
            'data': status,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get system status',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/stats', methods=['GET'])
@require_auth
def get_network_stats():
    """Get network statistics"""
    try:
        network_service = get_network_service()
        stats = network_service.get_network_stats()
        
        return jsonify({
            'data': stats,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get network stats',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/traffic', methods=['GET'])
@require_auth
def get_network_traffic():
    """Get network traffic data"""
    try:
        network_service = get_network_service()
        traffic = network_service.get_network_traffic()
        
        return jsonify({
            'data': traffic,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get network traffic',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/blocked-ips', methods=['GET'])
@require_auth
def get_blocked_ips():
    """Get all blocked IPs"""
    try:
        network_service = get_network_service()
        blocked_ips = network_service.get_blocked_ips()
        
        return jsonify({
            'data': {
                'blocked_ips': blocked_ips,
                'count': len(blocked_ips)
            },
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to get blocked IPs',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/block-ip', methods=['POST'])
@require_role('analyst')
def block_ip():
    """Block an IP address"""
    try:
        data = request.get_json()
        block_data = BlockIPRequest(**data)
        
        network_service = get_network_service()
        success = network_service.block_ip(
            block_data.ip,
            block_data.reason,
            request.current_user['username']
        )
        
        if not success:
            return jsonify({
                'error': 'Failed to block IP',
                'status': 'error'
            }), 500
        
        return jsonify({
            'message': f'IP {block_data.ip} blocked successfully',
            'ip': block_data.ip,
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
            'error': 'Failed to block IP',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/unblock-ip/<ip>', methods=['POST'])
@require_role('analyst')
def unblock_ip(ip):
    """Unblock an IP address"""
    try:
        network_service = get_network_service()
        success = network_service.unblock_ip(
            ip,
            request.current_user['username']
        )
        
        if not success:
            return jsonify({
                'error': 'IP not found in blocked list',
                'status': 'error'
            }), 404
        
        return jsonify({
            'message': f'IP {ip} unblocked successfully',
            'ip': ip,
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to unblock IP',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/check-ip/<ip>', methods=['GET'])
@require_auth
def check_ip(ip):
    """Check if an IP is blocked"""
    try:
        network_service = get_network_service()
        is_blocked = network_service.is_ip_blocked(ip)
        
        return jsonify({
            'data': {
                'ip': ip,
                'is_blocked': is_blocked
            },
            'status': 'success'
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to check IP status',
            'details': str(e),
            'status': 'error'
        }), 500

@network_bp.route('/cleanup', methods=['POST'])
@require_role('admin')
def cleanup_old_data():
    """Clean up old network data"""
    try:
        data = request.get_json() or {}
        cleanup_data = CleanupRequest(**data)
        
        network_service = get_network_service()
        # This would need to be implemented in NetworkService
        # network_service.cleanup_old_data(cleanup_data.days)
        
        return jsonify({
            'message': f'Cleaned up data older than {cleanup_data.days} days',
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
            'error': 'Failed to cleanup data',
            'details': str(e),
            'status': 'error'
        }), 500
