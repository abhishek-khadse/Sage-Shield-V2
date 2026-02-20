from pydantic import BaseModel, validator, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import re

class PredictionRequest(BaseModel):
    features: List[float] = Field(..., description="List of feature values for prediction")
    
    @validator('features')
    def validate_features(cls, v):
        if not v:
            raise ValueError('Features list cannot be empty')
        
        if len(v) > 1000:  # Reasonable limit
            raise ValueError('Too many features provided')
        
        # Check for valid numeric values
        for i, feature in enumerate(v):
            if not isinstance(feature, (int, float)):
                raise ValueError(f'Feature at index {i} is not numeric: {feature}')
            
            if abs(feature) > 1e10:  # Reasonable range check
                raise ValueError(f'Feature at index {i} has extreme value: {feature}')
        
        return v

class BlockIPRequest(BaseModel):
    ip: str = Field(..., description="IP address to block")
    reason: str = Field(default="Manual block", description="Reason for blocking")
    
    @validator('ip')
    def validate_ip(cls, v):
        # Basic IPv4 validation
        ipv4_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        ipv6_pattern = r'^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$'
        
        if not (re.match(ipv4_pattern, v) or re.match(ipv6_pattern, v)):
            raise ValueError(f'Invalid IP address format: {v}')
        
        # Additional IPv4 validation
        if re.match(ipv4_pattern, v):
            parts = v.split('.')
            for part in parts:
                if int(part) > 255:
                    raise ValueError(f'Invalid IPv4 address: {v}')
        
        return v
    
    @validator('reason')
    def validate_reason(cls, v):
        if len(v) > 500:
            raise ValueError('Reason too long (max 500 characters)')
        return v

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80, description="Username")
    password: str = Field(..., min_length=6, max_length=128, description="Password")
    
    @validator('username')
    def validate_username(cls, v):
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Username can only contain alphanumeric characters and underscores')
        return v

class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token")

class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80, description="Username")
    email: str = Field(..., description="Email address")
    password: str = Field(..., min_length=6, max_length=128, description="Password")
    role: str = Field(default="analyst", description="User role")
    
    @validator('email')
    def validate_email(cls, v):
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError('Invalid email format')
        return v
    
    @validator('role')
    def validate_role(cls, v):
        if v not in ['admin', 'analyst']:
            raise ValueError('Role must be either "admin" or "analyst"')
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Username can only contain alphanumeric characters and underscores')
        return v

class UpdateUserRequest(BaseModel):
    email: Optional[str] = Field(None, description="Email address")
    role: Optional[str] = Field(None, description="User role")
    is_active: Optional[bool] = Field(None, description="User active status")
    
    @validator('email')
    def validate_email(cls, v):
        if v is not None:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, v):
                raise ValueError('Invalid email format')
        return v
    
    @validator('role')
    def validate_role(cls, v):
        if v is not None and v not in ['admin', 'analyst']:
            raise ValueError('Role must be either "admin" or "analyst"')
        return v

class NetworkStatsQuery(BaseModel):
    hours: Optional[int] = Field(default=24, ge=1, le=168, description="Hours of history to retrieve")
    interface: Optional[str] = Field(None, description="Specific interface name")

class CleanupRequest(BaseModel):
    days: Optional[int] = Field(default=30, ge=1, le=365, description="Days of data to keep")

# Response schemas (for documentation and validation)
class PredictionResponse(BaseModel):
    prediction: int = Field(..., description="Predicted class (0 or 1)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    status: str = Field(default="success", description="Request status")
    model_hash: Optional[str] = Field(None, description="Model integrity hash")

class BlockIPResponse(BaseModel):
    message: str = Field(..., description="Success message")
    ip: str = Field(..., description="Blocked IP address")

class SystemStatusResponse(BaseModel):
    status: str = Field(..., description="System status")
    cpu: Dict[str, Any] = Field(..., description="CPU information")
    memory: Dict[str, Any] = Field(..., description="Memory information")
    disk: Dict[str, Any] = Field(..., description="Disk information")
    network: Dict[str, Any] = Field(..., description="Network information")
    system: Dict[str, Any] = Field(..., description="System information")
    timestamp: str = Field(..., description="Status timestamp")

class AuthResponse(BaseModel):
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="Bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")
    user: Dict[str, Any] = Field(..., description="User information")

class ErrorResponse(BaseModel):
    error: str = Field(..., description="Error message")
    status: str = Field(default="error", description="Error status")
    details: Optional[str] = Field(None, description="Additional error details")
