from flask import request, jsonify, g
from functools import wraps
import time
from collections import defaultdict, deque
from typing import Dict, Deque
import threading

class RateLimiter:
    def __init__(self):
        # Store rate limit data per IP
        self.clients: Dict[str, Dict[str, Deque]] = defaultdict(lambda: defaultdict(deque))
        self.lock = threading.Lock()
        
        # Default rate limits (requests per window)
        self.default_limits = {
            'login': {'requests': 5, 'window': 300},  # 5 login attempts per 5 minutes
            'prediction': {'requests': 100, 'window': 3600},  # 100 predictions per hour
            'default': {'requests': 1000, 'window': 3600}  # 1000 requests per hour
        }
    
    def is_allowed(self, client_ip: str, endpoint: str, limit_config: Dict = None) -> bool:
        """Check if client is allowed to make request"""
        if limit_config is None:
            limit_config = self.default_limits.get(endpoint, self.default_limits['default'])
        
        max_requests = limit_config['requests']
        window_seconds = limit_config['window']
        current_time = time.time()
        
        with self.lock:
            client_data = self.clients[client_ip][endpoint]
            
            # Remove old requests outside the window
            while client_data and client_data[0] < current_time - window_seconds:
                client_data.popleft()
            
            # Check if under limit
            if len(client_data) < max_requests:
                client_data.append(current_time)
                return True
            
            return False
    
    def get_remaining_requests(self, client_ip: str, endpoint: str) -> int:
        """Get remaining requests for client"""
        limit_config = self.default_limits.get(endpoint, self.default_limits['default'])
        max_requests = limit_config['requests']
        window_seconds = limit_config['window']
        current_time = time.time()
        
        with self.lock:
            client_data = self.clients[client_ip][endpoint]
            
            # Remove old requests outside the window
            while client_data and client_data[0] < current_time - window_seconds:
                client_data.popleft()
            
            return max(0, max_requests - len(client_data))
    
    def get_reset_time(self, client_ip: str, endpoint: str) -> int:
        """Get time when rate limit resets"""
        limit_config = self.default_limits.get(endpoint, self.default_limits['default'])
        window_seconds = limit_config['window']
        
        with self.lock:
            client_data = self.clients[client_ip][endpoint]
            
            if not client_data:
                return 0
            
            oldest_request = client_data[0]
            reset_time = oldest_request + window_seconds
            
            return max(0, int(reset_time - time.time()))

# Global rate limiter instance
rate_limiter = RateLimiter()

def rate_limit(endpoint: str = 'default', custom_limit: Dict = None):
    """Decorator to apply rate limiting to routes"""
    def decorator(f):
        from functools import wraps
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get client IP
            client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            if client_ip and ',' in client_ip:
                client_ip = client_ip.split(',')[0].strip()
            
            # Check rate limit
            if not rate_limiter.is_allowed(client_ip, endpoint, custom_limit):
                remaining = rate_limiter.get_remaining_requests(client_ip, endpoint)
                reset_time = rate_limiter.get_reset_time(client_ip, endpoint)
                
                response = jsonify({
                    'error': 'Rate limit exceeded',
                    'message': f'Too many requests. Try again in {reset_time} seconds.',
                    'remaining': remaining,
                    'reset_time': reset_time,
                    'status': 'error'
                })
                
                response.headers.update({
                    'X-RateLimit-Limit': str(custom_limit.get('requests', rate_limiter.default_limits.get(endpoint, {}).get('requests', 1000))),
                    'X-RateLimit-Remaining': str(remaining),
                    'X-RateLimit-Reset': str(reset_time),
                    'Retry-After': str(reset_time)
                })
                
                return response, 429
            
            # Add rate limit headers to successful response
            remaining = rate_limiter.get_remaining_requests(client_ip, endpoint)
            reset_time = rate_limiter.get_reset_time(client_ip, endpoint)
            
            # Store response to add headers later
            response = f(*args, **kwargs)
            
            if hasattr(response, 'headers'):
                response.headers.update({
                    'X-RateLimit-Limit': str(custom_limit.get('requests', rate_limiter.default_limits.get(endpoint, {}).get('requests', 1000))),
                    'X-RateLimit-Remaining': str(remaining),
                    'X-RateLimit-Reset': str(reset_time)
                })
            
            return response
        
        return decorated_function
    return decorator

# Specific rate limit decorators for common endpoints
def login_rate_limit(f):
    """Rate limiting for login endpoints"""
    return rate_limit('login')(f)

def prediction_rate_limit(f):
    """Rate limiting for prediction endpoints"""
    return rate_limit('prediction')(f)

def admin_rate_limit(f):
    """Stricter rate limiting for admin endpoints"""
    admin_limits = {'requests': 50, 'window': 3600}  # 50 requests per hour
    return rate_limit('admin', admin_limits)(f)
