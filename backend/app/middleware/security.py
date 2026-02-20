from flask import request, jsonify, g
from functools import wraps
import re
from typing import Dict, Any
from datetime import datetime

class SecurityHeaders:
    """Security headers middleware"""
    
    @staticmethod
    def add_security_headers(response):
        """Add security headers to response"""
        # Prevent clickjacking
        response.headers['X-Frame-Options'] = 'DENY'
        
        # Prevent MIME type sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'
        
        # Enable XSS protection
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        # Content Security Policy
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        response.headers['Content-Security-Policy'] = csp
        
        # Referrer Policy
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy
        permissions_policy = (
            "geolocation=(), "
            "microphone=(), "
            "camera=(), "
            "payment=(), "
            "usb=(), "
            "magnetometer=(), "
            "gyroscope=(), "
            "accelerometer=()"
        )
        response.headers['Permissions-Policy'] = permissions_policy
        
        # HSTS (only in production with HTTPS)
        if request.is_secure:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response

class InputValidator:
    """Input validation and sanitization"""
    
    # SQL Injection patterns
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)",
        r"(\b(OR|AND)\s+\d+\s*=\s*\d+)",
        r"(\b(OR|AND)\s+['\"][^'\"]*['\"]\s*=\s*['\"][^'\"]*['\"])",
        r"(--|#|\/\*|\*\/)",
        r"(\b(LOAD_FILE|INTO\s+OUTFILE|INTO\s+DUMPFILE)\b)"
    ]
    
    # XSS patterns
    XSS_PATTERNS = [
        r"<\s*script[^>]*>.*?<\s*/\s*script\s*>",
        r"<\s*iframe[^>]*>.*?<\s*/\s*iframe\s*>",
        r"javascript\s*:",
        r"on\w+\s*=",
        r"<\s*img[^>]*src\s*=\s*['\"]\s*javascript:",
        r"<\s*link[^>]*href\s*=\s*['\"]\s*javascript:"
    ]
    
    @staticmethod
    def validate_sql_injection(input_string: str) -> bool:
        """Check for SQL injection patterns"""
        if not input_string:
            return True
        
        input_upper = input_string.upper()
        for pattern in InputValidator.SQL_INJECTION_PATTERNS:
            if re.search(pattern, input_upper, re.IGNORECASE):
                return False
        
        return True
    
    @staticmethod
    def validate_xss(input_string: str) -> bool:
        """Check for XSS patterns"""
        if not input_string:
            return True
        
        for pattern in InputValidator.XSS_PATTERNS:
            if re.search(pattern, input_string, re.IGNORECASE | re.DOTALL):
                return False
        
        return True
    
    @staticmethod
    def sanitize_input(input_string: str) -> str:
        """Basic input sanitization"""
        if not input_string:
            return ""
        
        # Remove null bytes
        sanitized = input_string.replace('\x00', '')
        
        # Trim whitespace
        sanitized = sanitized.strip()
        
        # Limit length
        max_length = 10000
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized

def validate_input(f):
    """Decorator to validate request inputs"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Validate query parameters
        for key, value in request.args.items():
            if not InputValidator.validate_sql_injection(value):
                return jsonify({
                    'error': 'Invalid input detected',
                    'message': 'Potential SQL injection detected',
                    'status': 'error'
                }), 400
            
            if not InputValidator.validate_xss(value):
                return jsonify({
                    'error': 'Invalid input detected',
                    'message': 'Potential XSS detected',
                    'status': 'error'
                }), 400
        
        # Validate JSON body
        if request.is_json:
            try:
                data = request.get_json()
                if data:
                    # Recursively validate all string values in JSON
                    def validate_dict(d):
                        if isinstance(d, dict):
                            for key, value in d.items():
                                if isinstance(value, str):
                                    if not InputValidator.validate_sql_injection(value):
                                        raise ValueError(f"SQL injection detected in field: {key}")
                                    if not InputValidator.validate_xss(value):
                                        raise ValueError(f"XSS detected in field: {key}")
                                elif isinstance(value, (dict, list)):
                                    validate_dict(value)
                        elif isinstance(d, list):
                            for item in d:
                                if isinstance(item, str):
                                    if not InputValidator.validate_sql_injection(item):
                                        raise ValueError("SQL injection detected in array item")
                                    if not InputValidator.validate_xss(item):
                                        raise ValueError("XSS detected in array item")
                                elif isinstance(item, (dict, list)):
                                    validate_dict(item)
                    
                    validate_dict(data)
            except Exception as e:
                return jsonify({
                    'error': 'Invalid input detected',
                    'message': str(e),
                    'status': 'error'
                }), 400
        
        return f(*args, **kwargs)
    
    return decorated_function

def log_security_event(event_type: str, details: Dict[str, Any]):
    """Log security events"""
    from flask import current_app
    
    log_data = {
        'event_type': event_type,
        'timestamp': str(datetime.utcnow()),
        'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
        'user_agent': request.headers.get('User-Agent', ''),
        'endpoint': request.endpoint,
        'method': request.method,
        'details': details
    }
    
    # Log to application logger
    current_app.logger.warning(f"Security Event: {event_type} - {log_data}")
    
    # In production, you might want to send this to a SIEM system
    # or a dedicated security logging service

def detect_suspicious_activity():
    """Detect suspicious activity patterns"""
    suspicious_patterns = [
        # Common attack patterns
        r'\.\./',  # Path traversal
        r'%2e%2e%2f',  # URL encoded path traversal
        r'\.\.\\',  # Windows path traversal
        r'<\?php',  # PHP injection
        r'<%@',  # JSP injection
        r'eval\s*\(',  # Code execution
        r'system\s*\(',  # Command execution
        r'exec\s*\(',  # Command execution
        r'shell_exec\s*\(',  # Command execution
    ]
    
    # Check URL
    url = request.url
    for pattern in suspicious_patterns:
        if re.search(pattern, url, re.IGNORECASE):
            log_security_event('suspicious_url', {
                'url': url,
                'pattern': pattern
            })
            return True
    
    # Check headers
    for header_name, header_value in request.headers.items():
        for pattern in suspicious_patterns:
            if re.search(pattern, header_value, re.IGNORECASE):
                log_security_event('suspicious_header', {
                    'header': header_name,
                    'value': header_value,
                    'pattern': pattern
                })
                return True
    
    return False

def security_middleware(f):
    """Main security middleware decorator"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Detect suspicious activity
        if detect_suspicious_activity():
            return jsonify({
                'error': 'Request blocked',
                'message': 'Suspicious activity detected',
                'status': 'error'
            }), 403
        
        # Validate input
        validation_result = validate_input(lambda: None)()
        if isinstance(validation_result, tuple) and validation_result[1] == 400:
            return validation_result
        
        # Execute the function
        response = f(*args, **kwargs)
        
        # Add security headers
        if hasattr(response, 'headers'):
            SecurityHeaders.add_security_headers(response)
        
        return response
    
    return decorated_function
