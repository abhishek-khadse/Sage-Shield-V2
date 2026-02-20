# SageShield Backend Migration Guide

## Overview
This guide explains how to migrate from the original SageShield backend to the new production-ready version with proper architecture, authentication, and security features.

## Key Changes

### 1. Architecture Refactoring
- **Before**: Global mutable state, mixed concerns
- **After**: Layered architecture (Routes → Services → Repositories → Models)

### 2. Authentication & Authorization
- **Before**: No authentication
- **After**: JWT-based auth with role-based access control (Admin, Analyst)

### 3. Database
- **Before**: In-memory storage
- **After**: PostgreSQL with SQLAlchemy ORM

### 4. Security
- **Before**: Basic CORS only
- **After**: Rate limiting, input validation, security headers, audit logging

### 5. Model Loading
- **Before**: Simple joblib.load()
- **After**: Secure loading with integrity validation

## API Changes

### New Authentication Endpoints
```
POST /api/auth/login          - User login
POST /api/auth/refresh        - Refresh access token
GET  /api/auth/me            - Get current user info
GET  /api/auth/users         - List all users (admin only)
POST /api/auth/users         - Create user (admin only)
PUT  /api/auth/users/<id>    - Update user (admin only)
DELETE /api/auth/users/<id>  - Deactivate user (admin only)
```

### Updated Network Endpoints
All network endpoints now require authentication:
```
GET  /api/network/status     - System status (auth required)
GET  /api/network/stats      - Network stats (auth required)
GET  /api/network/traffic    - Network traffic (auth required)
GET  /api/network/blocked-ips - Blocked IPs (auth required)
POST /api/network/block-ip   - Block IP (analyst+ role required)
POST /api/network/unblock-ip/<ip> - Unblock IP (analyst+ role required)
```

### Updated Prediction Endpoints
```
POST /api/predict            - Make prediction (auth required)
GET  /api/model/info         - Model info (auth required)
GET  /api/predictions/history - User prediction history (auth required)
GET  /api/predictions/stats  - User prediction stats (auth required)
```

## Frontend Integration Required

### 1. Authentication Flow
```javascript
// Login
const loginResponse = await fetch('/api/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username, password })
});
const { access_token, refresh_token, user } = await loginResponse.json();

// Store tokens
localStorage.setItem('access_token', access_token);
localStorage.setItem('refresh_token', refresh_token);

// Use token in API calls
const headers = {
  'Authorization': `Bearer ${access_token}`,
  'Content-Type': 'application/json'
};
```

### 2. Token Refresh
```javascript
// Auto-refresh expired access token
const refreshTokens = async () => {
  const refresh_token = localStorage.getItem('refresh_token');
  const response = await fetch('/api/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token })
  });
  const { access_token } = await response.json();
  localStorage.setItem('access_token', access_token);
};
```

### 3. Updated API Calls
All existing API calls need to include the Authorization header:
```javascript
// Before
const response = await fetch('/api/network/stats');

// After
const response = await fetch('/api/network/stats', {
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  }
});
```

### 4. Error Handling
New error format:
```javascript
{
  "error": "Error message",
  "details": "Additional details",
  "status": "error"
}
```

## Setup Instructions

### 1. Environment Setup
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your configuration
# Set SECRET_KEY, DATABASE_URL, etc.
```

### 2. Database Setup
```bash
# Using Docker Compose (recommended)
docker-compose up -d postgres

# Or manual PostgreSQL setup
createdb sageshield
psql sageshield < init.sql
```

### 3. Install Dependencies
```bash
pip install -r requirements_production.txt
```

### 4. Run Application
```bash
# Development
python run_secure.py

# Production
export FLASK_ENV=production
gunicorn --config gunicorn.conf.py run_secure:app
```

### 5. Docker Deployment
```bash
# Build and run with Docker Compose
docker-compose up -d

# Or build and run manually
docker build -t sageshield-backend .
docker run -p 5000:5000 --env-file .env sageshield-backend
```

## Default Credentials
- **Username**: admin
- **Password**: admin123

⚠️ **Important**: Change the default admin password immediately after first login!

## Model Configuration
1. Place your model file in the `model/` directory
2. Calculate SHA-256 hash: `sha256sum model/RFC_spyder_Classifier.joblib`
3. Set `MODEL_HASH` in your environment variables

## Migration Checklist
- [ ] Update frontend to handle authentication
- [ ] Add Authorization headers to all API calls
- [ ] Implement token refresh mechanism
- [ ] Update error handling for new response format
- [ ] Configure environment variables
- [ ] Set up PostgreSQL database
- [ ] Test all endpoints with authentication
- [ ] Update deployment configuration
- [ ] Change default admin password
- [ ] Configure model integrity hash

## Breaking Changes
1. **Authentication Required**: All endpoints now require valid JWT tokens
2. **Response Format**: All responses now follow consistent format with `data` and `status` fields
3. **Error Handling**: Errors return structured JSON with proper HTTP status codes
4. **Rate Limiting**: Endpoints have rate limits to prevent abuse
5. **CORS**: More restrictive CORS configuration in production

## Rollback Plan
If you need to rollback to the original version:
1. Keep a backup of the original `app.py` and related files
2. Restore original files
3. Update frontend to remove authentication headers
4. Restart application with original configuration

## Support
For issues during migration:
1. Check logs in the `logs/` directory
2. Verify environment variables are set correctly
3. Ensure database is accessible
4. Test authentication flow first
5. Check network connectivity between frontend and backend
