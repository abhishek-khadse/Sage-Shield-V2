import logging
import logging.handlers
import json
import os
from datetime import datetime
from typing import Dict, Any
from flask import request, g
import traceback

class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add request context if available
        if request:
            log_entry.update({
                'request': {
                    'method': request.method,
                    'url': request.url,
                    'endpoint': request.endpoint,
                    'user_agent': request.headers.get('User-Agent', ''),
                    'remote_addr': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
                }
            })
            
            # Add user context if available
            if hasattr(request, 'current_user'):
                log_entry['user'] = {
                    'id': request.current_user.get('id'),
                    'username': request.current_user.get('username'),
                    'role': request.current_user.get('role')
                }
        
        # Add exception details if present
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        # Add extra fields
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
        
        return json.dumps(log_entry)

class SecurityLogger:
    """Specialized logger for security events"""
    
    def __init__(self, logger_name='security'):
        self.logger = logging.getLogger(logger_name)
    
    def log_authentication_event(self, event_type: str, username: str, success: bool, 
                                ip_address: str = None, details: Dict[str, Any] = None):
        """Log authentication events"""
        log_data = {
            'event_type': 'authentication',
            'auth_event': event_type,
            'username': username,
            'success': success,
            'ip_address': ip_address or request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
            'user_agent': request.headers.get('User-Agent', ''),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if details:
            log_data['details'] = details
        
        if success:
            self.logger.info(f"Authentication success: {event_type} for {username}", extra={'extra_fields': log_data})
        else:
            self.logger.warning(f"Authentication failed: {event_type} for {username}", extra={'extra_fields': log_data})
    
    def log_authorization_event(self, event_type: str, user_id: int, username: str, 
                               resource: str, action: str, success: bool, 
                               details: Dict[str, Any] = None):
        """Log authorization events"""
        log_data = {
            'event_type': 'authorization',
            'authz_event': event_type,
            'user_id': user_id,
            'username': username,
            'resource': resource,
            'action': action,
            'success': success,
            'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if details:
            log_data['details'] = details
        
        if success:
            self.logger.info(f"Authorization success: {username} -> {action} {resource}", extra={'extra_fields': log_data})
        else:
            self.logger.warning(f"Authorization failed: {username} -> {action} {resource}", extra={'extra_fields': log_data})
    
    def log_security_violation(self, violation_type: str, severity: str, 
                              description: str, details: Dict[str, Any] = None):
        """Log security violations"""
        log_data = {
            'event_type': 'security_violation',
            'violation_type': violation_type,
            'severity': severity,
            'description': description,
            'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
            'user_agent': request.headers.get('User-Agent', ''),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if details:
            log_data['details'] = details
        
        if severity in ['high', 'critical']:
            self.logger.error(f"Security violation: {violation_type} - {description}", extra={'extra_fields': log_data})
        else:
            self.logger.warning(f"Security violation: {violation_type} - {description}", extra={'extra_fields': log_data})

class AuditLogger:
    """Specialized logger for audit events"""
    
    def __init__(self, logger_name='audit'):
        self.logger = logging.getLogger(logger_name)
    
    def log_data_access(self, user_id: int, username: str, resource: str, 
                       action: str, record_id: str = None, details: Dict[str, Any] = None):
        """Log data access events"""
        log_data = {
            'event_type': 'data_access',
            'user_id': user_id,
            'username': username,
            'resource': resource,
            'action': action,
            'record_id': record_id,
            'ip_address': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if details:
            log_data['details'] = details
        
        self.logger.info(f"Data access: {username} -> {action} {resource}", extra={'extra_fields': log_data})
    
    def log_system_event(self, event_type: str, description: str, 
                        severity: str = 'info', details: Dict[str, Any] = None):
        """Log system events"""
        log_data = {
            'event_type': 'system',
            'system_event': event_type,
            'description': description,
            'severity': severity,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if details:
            log_data['details'] = details
        
        if severity == 'error':
            self.logger.error(f"System event: {event_type} - {description}", extra={'extra_fields': log_data})
        elif severity == 'warning':
            self.logger.warning(f"System event: {event_type} - {description}", extra={'extra_fields': log_data})
        else:
            self.logger.info(f"System event: {event_type} - {description}", extra={'extra_fields': log_data})

def setup_logging(app):
    """Setup structured logging for the application"""
    
    # Create logs directory if it doesn't exist
    log_dir = app.config.get('LOG_DIR', 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, app.config.get('LOG_LEVEL', 'INFO')))
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler for development
    if app.config.get('ENV') == 'development':
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s %(levelname)s [%(name)s] %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    
    # File handler for application logs
    app_log_file = os.path.join(log_dir, 'app.log')
    app_handler = logging.handlers.RotatingFileHandler(
        app_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(StructuredFormatter())
    root_logger.addHandler(app_handler)
    
    # Security log file
    security_log_file = os.path.join(log_dir, 'security.log')
    security_handler = logging.handlers.RotatingFileHandler(
        security_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10
    )
    security_handler.setLevel(logging.WARNING)
    security_handler.setFormatter(StructuredFormatter())
    
    security_logger = logging.getLogger('security')
    security_logger.addHandler(security_handler)
    security_logger.setLevel(logging.WARNING)
    
    # Audit log file
    audit_log_file = os.path.join(log_dir, 'audit.log')
    audit_handler = logging.handlers.RotatingFileHandler(
        audit_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10
    )
    audit_handler.setLevel(logging.INFO)
    audit_handler.setFormatter(StructuredFormatter())
    
    audit_logger = logging.getLogger('audit')
    audit_logger.addHandler(audit_handler)
    audit_logger.setLevel(logging.INFO)
    
    # Error log file
    error_log_file = os.path.join(log_dir, 'error.log')
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(StructuredFormatter())
    
    error_logger = logging.getLogger('error')
    error_logger.addHandler(error_handler)
    error_logger.setLevel(logging.ERROR)
    
    # Set Flask app logger
    app.logger.handlers.clear()
    app.logger.addHandler(app_handler)
    app.logger.setLevel(logging.INFO)
    
    # Create logger instances
    app.security_logger = SecurityLogger()
    app.audit_logger = AuditLogger()
    
    app.logger.info("Logging system initialized")

def log_request_response(f):
    """Decorator to log requests and responses"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = datetime.utcnow()
        
        # Log request
        request_data = {
            'method': request.method,
            'url': request.url,
            'endpoint': request.endpoint,
            'user_agent': request.headers.get('User-Agent', ''),
            'remote_addr': request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
        }
        
        if hasattr(request, 'current_user'):
            request_data['user'] = {
                'id': request.current_user.get('id'),
                'username': request.current_user.get('username'),
                'role': request.current_user.get('role')
            }
        
        # Execute function
        try:
            response = f(*args, **kwargs)
            
            # Calculate duration
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            # Log response
            response_data = {
                'status_code': getattr(response, 'status_code', 200),
                'duration_ms': duration * 1000
            }
            
            if hasattr(response, 'get_json') and callable(response.get_json):
                try:
                    json_data = response.get_json()
                    if json_data and isinstance(json_data, dict):
                        response_data['response_type'] = 'json'
                        response_data['status'] = json_data.get('status')
                except:
                    pass
            
            # Log to audit logger
            from flask import current_app
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_data_access(
                    user_id=request.current_user.get('id') if hasattr(request, 'current_user') else None,
                    username=request.current_user.get('username') if hasattr(request, 'current_user') else 'anonymous',
                    resource=request.endpoint or 'unknown',
                    action=request.method,
                    details={
                        'request': request_data,
                        'response': response_data
                    }
                )
            
            return response
            
        except Exception as e:
            # Log error
            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()
            
            from flask import current_app
            current_app.logger.error(
                f"Request failed: {request.method} {request.url}",
                extra={
                    'extra_fields': {
                        'request': request_data,
                        'error': str(e),
                        'duration_ms': duration * 1000,
                        'traceback': traceback.format_exc()
                    }
                }
            )
            
            raise
    
    return decorated_function
