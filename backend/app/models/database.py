from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from datetime import datetime
import os

Base = declarative_base()

class BlockedIP(Base):
    __tablename__ = 'blocked_ips'
    
    id = Column(Integer, primary_key=True)
    ip_address = Column(String(45), unique=True, nullable=False, index=True)
    reason = Column(Text)
    blocked_at = Column(DateTime, default=datetime.utcnow)
    blocked_by = Column(String(100))
    is_active = Column(Boolean, default=True)
    unblocked_at = Column(DateTime, nullable=True)
    unblocked_by = Column(String(100), nullable=True)

class NetworkStats(Base):
    __tablename__ = 'network_stats'
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    bytes_sent = Column(Integer, default=0)
    bytes_recv = Column(Integer, default=0)
    packets_sent = Column(Integer, default=0)
    packets_recv = Column(Integer, default=0)
    error_in = Column(Integer, default=0)
    error_out = Column(Integer, default=0)
    drop_in = Column(Integer, default=0)
    drop_out = Column(Integer, default=0)

class TrafficHistory(Base):
    __tablename__ = 'traffic_history'
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    interface_name = Column(String(100), nullable=False)
    bytes_sent = Column(Integer, default=0)
    bytes_recv = Column(Integer, default=0)
    packets_sent = Column(Integer, default=0)
    packets_recv = Column(Integer, default=0)

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default='analyst')  # admin, analyst
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

class PredictionLog(Base):
    __tablename__ = 'prediction_logs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=True, index=True)
    features = Column(Text)  # JSON string
    prediction = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    ip_address = Column(String(45), nullable=True)

# Database initialization
def init_db(app):
    database_url = os.environ.get('DATABASE_URL', 'postgresql://user:password@localhost/sageshield')
    
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    
    session_factory = sessionmaker(bind=engine)
    Session = scoped_session(session_factory)
    
    app.config['DATABASE_ENGINE'] = engine
    app.config['DATABASE_SESSION'] = Session
    
    return Session

def get_db_session(app):
    return app.config['DATABASE_SESSION']()
