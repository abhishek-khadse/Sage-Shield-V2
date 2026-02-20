# SageShield Backend - Production Ready

## Overview
This is the production-ready version of the SageShield backend with enterprise-grade security, authentication, and architecture.

## 🚀 Features

### Security & Authentication
- **JWT-based Authentication** with access/refresh tokens
- **Role-based Access Control** (Admin, Analyst roles)
- **Rate Limiting** to prevent abuse
- **Input Validation** with SQL injection and XSS protection
- **Security Headers** (CSP, HSTS, XSS protection)
- **Audit Logging** for all security events

### Architecture
- **Layered Architecture**: Routes → Services → Repositories → Models
- **PostgreSQL Database** with SQLAlchemy ORM
- **Structured Logging** with JSON format
- **Dependency Injection** for testability
- **No Global Mutable State**

### ML Model Security
- **Integrity Validation** with SHA-256 hashing
- **Secure Model Loading** preventing unsafe deserialization
- **Input Validation** for feature vectors
- **Prediction Auditing** and logging

### Production Features
- **Docker Support** with multi-stage builds
- **Gunicorn Configuration** for production deployment
- **Environment-based Configuration**
- **Health Checks** and monitoring
- **Graceful Shutdown** handling

## 📋 Prerequisites

- Python 3.11+
- PostgreSQL 12+
- Redis (optional, for rate limiting)
- Docker & Docker Compose (optional)

## 🛠️ Installation

### 1. Clone and Setup
```bash
cd backend
cp .env.example .env
# Edit .env with your configuration
```

### 2. Install Dependencies
```bash
pip install -r requirements_production.txt
```

### 3. Database Setup
```bash
# Option 1: Docker Compose (recommended)
docker-compose up -d postgres

# Option 2: Manual PostgreSQL
createdb sageshield
psql sageshield < init.sql
```

### 4. Model Setup
```bash
# Place your model in the model/ directory
cp your-model.joblib model/RFC_spyder_Classifier.joblib

# Calculate model hash for integrity validation
sha256sum model/RFC_spyder_Classifier.joblib
# Add the hash to MODEL_HASH in .env
```

## 🚀 Running the Application

### Development Mode
```bash
python run_secure.py
```

### Production Mode
```bash
export FLASK_ENV=production
gunicorn --config gunicorn.conf.py run_secure:app
```

### Docker Deployment
```bash
# Build and run all services
docker-compose up -d

# Check logs
docker-compose logs -f backend
```

## 🔐 Configuration

### Environment Variables
```bash
# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key-here

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/sageshield

# Model
MODEL_PATH=model/RFC_spyder_Classifier.joblib
MODEL_HASH=your-model-sha256-hash

# CORS
CORS_ORIGINS=https://yourdomain.com

# Logging
LOG_LEVEL=INFO
LOG_DIR=logs
```

### Production Settings
```bash
# Force HTTPS
FORCE_HTTPS=true

# Restrict CORS origins
CORS_ORIGINS=https://app.yourdomain.com,https://admin.yourdomain.com

# Enable metrics
ENABLE_METRICS=true

# Production logging
LOG_LEVEL=WARNING
```

## 📚 API Documentation

### Authentication
```bash
# Login
POST /api/auth/login
{
  "username": "admin",
  "password": "admin123"
}

# Response
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin"
  }
}
```

### Network Monitoring
```bash
# All endpoints require Authorization header
Authorization: Bearer <access_token>

# System Status
GET /api/network/status

# Network Statistics
GET /api/network/stats

# Network Traffic
GET /api/network/traffic

# Blocked IPs
GET /api/network/blocked-ips
POST /api/network/block-ip
POST /api/network/unblock-ip/<ip>
```

### Predictions
```bash
# Make Prediction
POST /api/predict
{
  "features": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
}

# Model Information
GET /api/model/info

# Prediction History
GET /api/predictions/history
GET /api/predictions/stats
```

## 🧪 Testing

### Run All Tests
```bash
python test_endpoints.py
```

### Test Categories
- Health check endpoints
- Authentication flow
- Network monitoring
- Prediction functionality
- Admin operations
- Security features

## 🔒 Security Features

### Authentication & Authorization
- JWT tokens with configurable expiration
- Role-based access control
- Secure password hashing
- Session management

### Input Protection
- SQL injection prevention
- XSS protection
- Input validation with Pydantic
- Request size limits

### Rate Limiting
- Per-endpoint rate limits
- IP-based throttling
- Configurable windows
- Redis backend support

### Security Headers
- Content Security Policy
- HSTS (HTTPS only)
- XSS Protection
- Frame Options

### Audit Logging
- Structured JSON logs
- Security event tracking
- User action auditing
- Error monitoring

## 📊 Monitoring & Logging

### Log Files
- `logs/app.log` - Application logs
- `logs/security.log` - Security events
- `logs/audit.log` - Audit trail
- `logs/error.log` - Error logs

### Health Checks
```bash
# Application health
GET /health

# Database connectivity
# Checked automatically in health endpoint
```

### Metrics (Optional)
```bash
# Enable in production
ENABLE_METRICS=true
# Metrics available on port 9090
```

## 🚀 Deployment

### Docker Production
```bash
# Build production image
docker build -t sageshield-backend .

# Run with environment file
docker run -p 5000:5000 --env-file .env sageshield-backend
```

### Kubernetes
```yaml
# Example deployment configuration
apiVersion: apps/v1
kind: Deployment
metadata:
  name: sageshield-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: sageshield-backend
  template:
    metadata:
      labels:
        app: sageshield-backend
    spec:
      containers:
      - name: backend
        image: sageshield-backend:latest
        ports:
        - containerPort: 5000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
```

### Nginx Reverse Proxy
```nginx
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🔧 Maintenance

### Database Maintenance
```bash
# Clean up old data (automated in service)
DELETE FROM network_stats WHERE timestamp < NOW() - INTERVAL '30 days';
DELETE FROM traffic_history WHERE timestamp < NOW() - INTERVAL '30 days';
```

### Log Rotation
```bash
# Configured in application
# Logs rotate at 10MB with 10 backups
# Manual rotation if needed
logrotate -f /etc/logrotate.d/sageshield
```

### Backup Strategy
```bash
# Database backup
pg_dump sageshield > backup_$(date +%Y%m%d).sql

# Model backup
cp model/RFC_spyder_Classifier.joblib backup/model_$(date +%Y%m%d).joblib
```

## 🚨 Troubleshooting

### Common Issues

#### Database Connection
```bash
# Check PostgreSQL status
docker-compose logs postgres

# Test connection
psql $DATABASE_URL
```

#### Authentication Issues
```bash
# Check JWT secret
echo $JWT_SECRET_KEY

# Verify token
python -c "
import jwt
token = 'your-token-here'
print(jwt.decode(token, 'your-secret', algorithms=['HS256']))
"
```

#### Model Loading
```bash
# Check model file
ls -la model/
file model/RFC_spyder_Classifier.joblib

# Verify hash
sha256sum model/RFC_spyder_Classifier.joblib
```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python run_secure.py
```

## 📝 Migration from Original

See [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) for detailed migration instructions.

### Key Changes
1. All endpoints now require authentication
2. New response format with consistent structure
3. Rate limiting and security headers added
4. Database persistence instead of in-memory storage

### Frontend Updates Required
- Add authentication flow
- Include Authorization headers
- Handle token refresh
- Update error handling

## 🤝 Contributing

1. Follow the layered architecture
2. Add tests for new features
3. Update documentation
4. Follow security best practices

## 📄 License

[Your License Here]

## 🆘 Support

For issues and questions:
1. Check the logs in `logs/` directory
2. Review this documentation
3. Run the test suite
4. Check the migration guide

---

**Version**: 2.0.0  
**Last Updated**: 2024  
**Status**: Production Ready ✅
