from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime
from typing import Optional, List
from werkzeug.security import generate_password_hash, check_password_hash
from ..models.database import User

class UserRepository:
    def __init__(self, session: Session):
        self.session = session
    
    def create_user(self, username: str, email: str, password: str, role: str = 'analyst') -> User:
        """Create a new user"""
        password_hash = generate_password_hash(password)
        
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role
        )
        
        self.session.add(user)
        self.session.commit()
        return user
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.session.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.session.query(User).filter(User.username == username).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.session.query(User).filter(User.email == email).first()
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username/password"""
        user = self.get_user_by_username(username)
        
        if user and user.is_active and check_password_hash(user.password_hash, password):
            user.last_login = datetime.utcnow()
            self.session.commit()
            return user
        
        return None
    
    def update_last_login(self, user_id: int):
        """Update user's last login time"""
        user = self.get_user_by_id(user_id)
        if user:
            user.last_login = datetime.utcnow()
            self.session.commit()
    
    def get_all_users(self) -> List[User]:
        """Get all users"""
        return self.session.query(User).order_by(User.created_at).all()
    
    def update_user_role(self, user_id: int, role: str) -> Optional[User]:
        """Update user role"""
        user = self.get_user_by_id(user_id)
        if user:
            user.role = role
            self.session.commit()
        return user
    
    def deactivate_user(self, user_id: int) -> Optional[User]:
        """Deactivate a user"""
        user = self.get_user_by_id(user_id)
        if user:
            user.is_active = False
            self.session.commit()
        return user
    
    def activate_user(self, user_id: int) -> Optional[User]:
        """Activate a user"""
        user = self.get_user_by_id(user_id)
        if user:
            user.is_active = True
            self.session.commit()
        return user
