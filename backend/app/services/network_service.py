import psutil
import platform
import socket
import time
import threading
from datetime import datetime, timedelta
from collections import deque
from typing import Dict, List, Any, Optional
from ..repositories.network_repository import NetworkRepository
from ..models.database import get_db_session
from flask import current_app

class NetworkMonitorService:
    def __init__(self, app=None):
        self.app = app
        self._stop_event = threading.Event()
        self._thread = None
        self.last_net_io = None
        self.last_time = None
        
        # In-memory cache for real-time data (limited size)
        self.TRAFFIC_HISTORY_SIZE = 60
        self.traffic_cache = {
            'timestamps': deque(maxlen=self.TRAFFIC_HISTORY_SIZE),
            'bytes_sent': deque(maxlen=self.TRAFFIC_HISTORY_SIZE),
            'bytes_recv': deque(maxlen=self.TRAFFIC_HISTORY_SIZE),
            'packets_sent': deque(maxlen=self.TRAFFIC_HISTORY_SIZE),
            'packets_recv': deque(maxlen=self.TRAFFIC_HISTORY_SIZE)
        }
        
        self.current_stats = {
            'bytes_sent': 0,
            'bytes_recv': 0,
            'packets_sent': 0,
            'packets_recv': 0,
            'error_in': 0,
            'error_out': 0,
            'drop_in': 0,
            'drop_out': 0
        }
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
    
    def start_monitoring(self):
        """Start the network monitoring thread"""
        if self._thread is None or not self._thread.is_alive():
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self._thread.start()
    
    def stop_monitoring(self):
        """Stop the network monitoring thread"""
        if self._thread and self._thread.is_alive():
            self._stop_event.set()
            self._thread.join(timeout=5)
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        self.last_net_io = psutil.net_io_counters()
        self.last_time = time.time()
        
        while not self._stop_event.is_set():
            try:
                current_net_io = psutil.net_io_counters()
                current_time = time.time()
                time_diff = current_time - self.last_time
                
                if time_diff > 0:
                    # Calculate rates
                    bytes_sent_rate = (current_net_io.bytes_sent - self.last_net_io.bytes_sent) / time_diff
                    bytes_recv_rate = (current_net_io.bytes_recv - self.last_net_io.bytes_recv) / time_diff
                    packets_sent_rate = (current_net_io.packets_sent - self.last_net_io.packets_sent) / time_diff
                    packets_recv_rate = (current_net_io.packets_recv - self.last_net_io.packets_recv) / time_diff
                    
                    # Update current stats
                    self.current_stats.update({
                        'bytes_sent': bytes_sent_rate,
                        'bytes_recv': bytes_recv_rate,
                        'packets_sent': packets_sent_rate,
                        'packets_recv': packets_recv_rate,
                        'error_in': current_net_io.errin,
                        'error_out': current_net_io.errout,
                        'drop_in': current_net_io.dropin,
                        'drop_out': current_net_io.dropout
                    })
                    
                    # Update cache
                    timestamp = datetime.now().strftime('%H:%M:%S')
                    self.traffic_cache['timestamps'].append(timestamp)
                    self.traffic_cache['bytes_sent'].append(bytes_sent_rate / 1024)  # KB/s
                    self.traffic_cache['bytes_recv'].append(bytes_recv_rate / 1024)  # KB/s
                    self.traffic_cache['packets_sent'].append(packets_sent_rate)
                    self.traffic_cache['packets_recv'].append(packets_recv_rate)
                    
                    # Save to database periodically (every 10 samples)
                    if len(self.traffic_cache['timestamps']) % 10 == 0:
                        self._save_stats_to_db()
                    
                    self.last_net_io = current_net_io
                    self.last_time = current_time
                
                time.sleep(1)
                
            except Exception as e:
                if self.app:
                    self.app.logger.error(f"Error in network monitor: {e}")
                time.sleep(5)
    
    def _save_stats_to_db(self):
        """Save current stats to database"""
        try:
            session = get_db_session(self.app)
            repo = NetworkRepository(session)
            
            stats_data = {
                'bytes_sent': int(self.current_stats['bytes_sent']),
                'bytes_recv': int(self.current_stats['bytes_recv']),
                'packets_sent': int(self.current_stats['packets_sent']),
                'packets_recv': int(self.current_stats['packets_recv']),
                'error_in': self.current_stats['error_in'],
                'error_out': self.current_stats['error_out'],
                'drop_in': self.current_stats['drop_in'],
                'drop_out': self.current_stats['drop_out']
            }
            
            repo.save_network_stats(stats_data)
            session.close()
            
        except Exception as e:
            if self.app:
                self.app.logger.error(f"Error saving stats to DB: {e}")
    
    def get_current_stats(self) -> Dict[str, Any]:
        """Get current network statistics"""
        return self.current_stats.copy()
    
    def get_traffic_history(self) -> Dict[str, List]:
        """Get traffic history from cache"""
        return {
            'timestamps': list(self.traffic_cache['timestamps']),
            'bytes_sent': list(self.traffic_cache['bytes_sent']),
            'bytes_recv': list(self.traffic_cache['bytes_recv']),
            'packets_sent': list(self.traffic_cache['packets_sent']),
            'packets_recv': list(self.traffic_cache['packets_recv'])
        }

class NetworkService:
    def __init__(self, app=None):
        self.app = app
        self.monitor = NetworkMonitorService(app)
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        self.monitor.init_app(app)
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        try:
            # CPU information
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_freq = psutil.cpu_freq()
            
            # Memory information
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk information
            disk = psutil.disk_usage('/')
            
            # Network information
            net_io = psutil.net_io_counters()
            net_ifs = psutil.net_if_addrs()
            
            # System information
            boot_time = psutil.boot_time()
            uptime = time.time() - boot_time
            
            return {
                'status': 'connected',
                'last_checked': datetime.now().isoformat(),
                'uptime': uptime,
                'cpu': {
                    'percent': cpu_percent,
                    'cores': psutil.cpu_count(logical=True),
                    'physical_cores': psutil.cpu_count(logical=False),
                    'freq': cpu_freq.current if cpu_freq else None
                },
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'used': memory.used,
                    'percent': memory.percent,
                    'swap_total': swap.total,
                    'swap_used': swap.used,
                    'swap_percent': swap.percent
                },
                'disk': {
                    'total': disk.total,
                    'used': disk.used,
                    'free': disk.free,
                    'percent': disk.percent
                },
                'network': {
                    'bytes_sent': net_io.bytes_sent,
                    'bytes_recv': net_io.bytes_recv,
                    'packets_sent': net_io.packets_sent,
                    'packets_recv': net_io.packets_recv,
                    'error_in': net_io.errin,
                    'error_out': net_io.errout,
                    'drop_in': net_io.dropin,
                    'drop_out': net_io.dropout,
                    'interfaces': list(net_ifs.keys())
                },
                'system': {
                    'os': platform.system(),
                    'release': platform.release(),
                    'version': platform.version(),
                    'machine': platform.machine(),
                    'processor': platform.processor(),
                    'hostname': socket.gethostname(),
                    'ip_address': socket.gethostbyname(socket.gethostname()),
                    'boot_time': boot_time
                }
            }
        except Exception as e:
            raise Exception(f"Error getting system status: {str(e)}")
    
    def get_network_stats(self) -> Dict[str, Any]:
        """Get detailed network statistics"""
        try:
            # Get current network connections
            connections = psutil.net_connections(kind='inet')
            
            # Get network interface stats
            net_io = psutil.net_io_counters()
            net_if_stats = psutil.net_if_stats()
            
            # Get active connections
            active_connections = [
                conn for conn in connections 
                if conn.status == 'ESTABLISHED' 
                and conn.raddr and conn.raddr != ()
            ]
            
            # Get interface details
            interfaces = []
            for name, stats in net_if_stats.items():
                if stats.isup:
                    addrs = psutil.net_if_addrs().get(name, [])
                    ipv4 = next((addr.address for addr in addrs if addr.family == socket.AF_INET), None)
                    interfaces.append({
                        'name': name,
                        'ip_address': ipv4,
                        'is_up': stats.isup,
                        'speed': stats.speed,
                        'mtu': stats.mtu
                    })
            
            # Get current stats from monitor
            current_stats = self.monitor.get_current_stats()
            
            return {
                'total_connections': len(connections),
                'active_connections': len(active_connections),
                'bytes_sent': net_io.bytes_sent,
                'bytes_received': net_io.bytes_recv,
                'bytes_sent_rate': current_stats['bytes_sent'],
                'bytes_received_rate': current_stats['bytes_recv'],
                'packets_sent': net_io.packets_sent,
                'packets_received': net_io.packets_recv,
                'packets_sent_rate': current_stats['packets_sent'],
                'packets_received_rate': current_stats['packets_recv'],
                'error_count': net_io.errin + net_io.errout,
                'drop_count': net_io.dropin + net_io.dropout,
                'interfaces': interfaces,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            raise Exception(f"Error getting network stats: {str(e)}")
    
    def get_network_traffic(self) -> Dict[str, Any]:
        """Get network traffic data"""
        try:
            # Get per-interface stats
            net_io = psutil.net_io_counters(pernic=True)
            interfaces = {}
            
            for iface, io in net_io.items():
                interfaces[iface] = {
                    'bytes_sent': io.bytes_sent,
                    'bytes_recv': io.bytes_recv,
                    'packets_sent': io.packets_sent,
                    'packets_recv': io.packets_recv,
                    'errin': io.errin,
                    'errout': io.errout,
                    'dropin': io.dropin,
                    'dropout': io.dropout
                }
            
            # Get traffic history from monitor
            history = self.monitor.get_traffic_history()
            current_rate = self.monitor.get_current_stats()
            
            return {
                'interfaces': interfaces,
                'history': history,
                'current_rate': current_rate,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            raise Exception(f"Error getting network traffic: {str(e)}")
    
    def block_ip(self, ip_address: str, reason: str, blocked_by: str = 'system') -> bool:
        """Block an IP address"""
        try:
            session = get_db_session(self.app)
            repo = NetworkRepository(session)
            repo.block_ip(ip_address, reason, blocked_by)
            session.close()
            return True
        except Exception as e:
            raise Exception(f"Error blocking IP: {str(e)}")
    
    def unblock_ip(self, ip_address: str, unblocked_by: str = 'system') -> bool:
        """Unblock an IP address"""
        try:
            session = get_db_session(self.app)
            repo = NetworkRepository(session)
            result = repo.unblock_ip(ip_address, unblocked_by)
            session.close()
            return result is not None
        except Exception as e:
            raise Exception(f"Error unblocking IP: {str(e)}")
    
    def get_blocked_ips(self) -> List[Dict[str, Any]]:
        """Get all blocked IPs"""
        try:
            session = get_db_session(self.app)
            repo = NetworkRepository(session)
            blocked_ips = repo.get_blocked_ips()
            
            # Get active connections for status
            connections = psutil.net_connections(kind='inet')
            active_ips = {}
            for conn in connections:
                if conn.raddr and conn.raddr != ():
                    ip = conn.raddr.ip
                    if ip not in active_ips:
                        active_ips[ip] = 0
                    active_ips[ip] += 1
            
            result = []
            for blocked_ip in blocked_ips:
                result.append({
                    'id': blocked_ip.id,
                    'ip': blocked_ip.ip_address,
                    'reason': blocked_ip.reason,
                    'blocked_at': blocked_ip.blocked_at.isoformat(),
                    'blocked_by': blocked_ip.blocked_by,
                    'is_active': blocked_ip.is_active,
                    'is_currently_active': blocked_ip.ip_address in active_ips,
                    'active_connections': active_ips.get(blocked_ip.ip_address, 0)
                })
            
            session.close()
            return result
        except Exception as e:
            raise Exception(f"Error getting blocked IPs: {str(e)}")
    
    def is_ip_blocked(self, ip_address: str) -> bool:
        """Check if an IP is blocked"""
        try:
            session = get_db_session(self.app)
            repo = NetworkRepository(session)
            result = repo.is_ip_blocked(ip_address)
            session.close()
            return result
        except Exception as e:
            raise Exception(f"Error checking IP status: {str(e)}")
