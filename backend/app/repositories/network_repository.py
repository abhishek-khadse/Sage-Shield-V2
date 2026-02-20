from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from ..models.database import BlockedIP, NetworkStats, TrafficHistory

class NetworkRepository:
    def __init__(self, session: Session):
        self.session = session
    
    # Blocked IPs operations
    def block_ip(self, ip_address: str, reason: str, blocked_by: str = 'system') -> BlockedIP:
        """Block an IP address"""
        existing = self.session.query(BlockedIP).filter(
            BlockedIP.ip_address == ip_address,
            BlockedIP.is_active == True
        ).first()
        
        if existing:
            existing.reason = reason
            existing.blocked_at = datetime.utcnow()
            existing.blocked_by = blocked_by
        else:
            blocked_ip = BlockedIP(
                ip_address=ip_address,
                reason=reason,
                blocked_by=blocked_by
            )
            self.session.add(blocked_ip)
        
        self.session.commit()
        return existing or blocked_ip
    
    def unblock_ip(self, ip_address: str, unblocked_by: str = 'system') -> Optional[BlockedIP]:
        """Unblock an IP address"""
        blocked_ip = self.session.query(BlockedIP).filter(
            BlockedIP.ip_address == ip_address,
            BlockedIP.is_active == True
        ).first()
        
        if blocked_ip:
            blocked_ip.is_active = False
            blocked_ip.unblocked_at = datetime.utcnow()
            blocked_ip.unblocked_by = unblocked_by
            self.session.commit()
        
        return blocked_ip
    
    def get_blocked_ips(self) -> List[BlockedIP]:
        """Get all active blocked IPs"""
        return self.session.query(BlockedIP).filter(
            BlockedIP.is_active == True
        ).order_by(desc(BlockedIP.blocked_at)).all()
    
    def is_ip_blocked(self, ip_address: str) -> bool:
        """Check if an IP is blocked"""
        return self.session.query(BlockedIP).filter(
            BlockedIP.ip_address == ip_address,
            BlockedIP.is_active == True
        ).first() is not None
    
    # Network stats operations
    def save_network_stats(self, stats_data: Dict[str, Any]) -> NetworkStats:
        """Save network statistics"""
        stats = NetworkStats(**stats_data)
        self.session.add(stats)
        self.session.commit()
        return stats
    
    def get_recent_network_stats(self, hours: int = 24) -> List[NetworkStats]:
        """Get recent network statistics"""
        since = datetime.utcnow() - timedelta(hours=hours)
        return self.session.query(NetworkStats).filter(
            NetworkStats.timestamp >= since
        ).order_by(desc(NetworkStats.timestamp)).all()
    
    # Traffic history operations
    def save_traffic_history(self, interface_data: List[Dict[str, Any]]) -> List[TrafficHistory]:
        """Save traffic history for multiple interfaces"""
        history_entries = []
        timestamp = datetime.utcnow()
        
        for data in interface_data:
            entry = TrafficHistory(
                timestamp=timestamp,
                interface_name=data['interface_name'],
                bytes_sent=data['bytes_sent'],
                bytes_recv=data['bytes_recv'],
                packets_sent=data['packets_sent'],
                packets_recv=data['packets_recv']
            )
            self.session.add(entry)
            history_entries.append(entry)
        
        self.session.commit()
        return history_entries
    
    def get_traffic_history(self, hours: int = 1, interface_name: Optional[str] = None) -> List[TrafficHistory]:
        """Get traffic history"""
        since = datetime.utcnow() - timedelta(hours=hours)
        query = self.session.query(TrafficHistory).filter(
            TrafficHistory.timestamp >= since
        )
        
        if interface_name:
            query = query.filter(TrafficHistory.interface_name == interface_name)
        
        return query.order_by(TrafficHistory.timestamp).all()
    
    def cleanup_old_data(self, days: int = 30):
        """Clean up old data to prevent database bloat"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Delete old network stats
        self.session.query(NetworkStats).filter(
            NetworkStats.timestamp < cutoff_date
        ).delete()
        
        # Delete old traffic history
        self.session.query(TrafficHistory).filter(
            TrafficHistory.timestamp < cutoff_date
        ).delete()
        
        self.session.commit()
