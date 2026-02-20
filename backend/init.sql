-- Database initialization script for SageShield
-- This script is executed when the PostgreSQL container starts

-- Create database if it doesn't exist
-- (This is handled by POSTGRES_DB environment variable)

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for better performance
-- These will be created automatically by SQLAlchemy but we can optimize them

-- Network monitoring indexes
CREATE INDEX IF NOT EXISTS idx_blocked_ips_ip_address ON blocked_ips(ip_address);
CREATE INDEX IF NOT EXISTS idx_blocked_ips_is_active ON blocked_ips(is_active);
CREATE INDEX IF NOT EXISTS idx_blocked_ips_blocked_at ON blocked_ips(blocked_at);

CREATE INDEX IF NOT EXISTS idx_network_stats_timestamp ON network_stats(timestamp);
CREATE INDEX IF NOT EXISTS idx_traffic_history_timestamp ON traffic_history(timestamp);
CREATE INDEX IF NOT EXISTS idx_traffic_history_interface ON traffic_history(interface_name);

-- User management indexes
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);

-- Prediction logging indexes
CREATE INDEX IF NOT EXISTS idx_prediction_logs_user_id ON prediction_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_prediction_logs_timestamp ON prediction_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_prediction_logs_prediction ON prediction_logs(prediction);
CREATE INDEX IF NOT EXISTS idx_prediction_logs_ip_address ON prediction_logs(ip_address);

-- Create a default admin user (password: admin123)
-- In production, you should change this password immediately
INSERT INTO users (username, email, password_hash, role, is_active, created_at)
VALUES (
    'admin',
    'admin@sageshield.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj6ukx.LFvOe', -- admin123
    'admin',
    true,
    NOW()
) ON CONFLICT (username) DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO sageshield_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO sageshield_user;
