#!/usr/bin/env python3
"""
User Management System with intentional bugs for demonstration
"""

import hashlib
import json
import os
import sqlite3
from typing import List, Dict, Optional

class UserManager:
    def __init__(self, db_path: str = "users.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with users table"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt for security"""
        import secrets
        salt = secrets.token_hex(16)
        return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt
    
    def create_user(self, username: str, password: str, email: str = None) -> bool:
        """Create a new user"""
        try:
            # Input validation
            if not username or not username.strip():
                return False
            if not password or len(password) < 6:
                return False
            
            password_hash = self.hash_password(password)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, password_hash, email) VALUES (?, ?, ?)",
                (username, password_hash, email)
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def authenticate_user(self, username: str, password: str) -> bool:
        """Authenticate user with username and password"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,)
        )
        result = cursor.fetchone()
        conn.close()
        
        if result:
            stored_hash = result[0]
            # Security fix: Proper password verification with salt
            if ":" in stored_hash:
                hash_part, salt = stored_hash.split(":", 1)
                provided_hash = hashlib.sha256((password + salt).encode()).hexdigest()
                return hash_part == provided_hash
            else:
                # Legacy support for old MD5 hashes (should be migrated)
                return stored_hash == hashlib.md5(password.encode()).hexdigest()
        return False
    
    def get_all_users(self) -> List[Dict]:
        """Get all users from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, created_at FROM users")
        
        # Performance fix: Use list comprehension and fetchall() efficiently
        columns = ['id', 'username', 'email', 'created_at']
        users = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return users
    
    def search_users(self, query: str) -> List[Dict]:
        """Search users by username or email"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Security fix: Use parameterized queries to prevent SQL injection
        sql = "SELECT id, username, email FROM users WHERE username LIKE ? OR email LIKE ?"
        search_pattern = f"%{query}%"
        cursor.execute(sql, (search_pattern, search_pattern))
        
        # Performance fix: Use list comprehension
        columns = ['id', 'username', 'email']
        users = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return users
    
    def delete_user(self, user_id: int) -> bool:
        """Delete a user by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        affected_rows = cursor.rowcount
        conn.commit()
        conn.close()
        
        # LOGIC BUG: Should return True if user was deleted, False otherwise
        return affected_rows > 0

def main():
    """Demo function to test the user management system"""
    manager = UserManager()
    
    # Test user creation
    print("Creating users...")
    manager.create_user("alice", "password123", "alice@example.com")
    manager.create_user("bob", "secret456", "bob@example.com")
    manager.create_user("", "empty_user", "empty@example.com")  # This should fail but won't
    
    # Test authentication
    print("Testing authentication...")
    print(f"Alice auth: {manager.authenticate_user('alice', 'password123')}")
    print(f"Bob auth: {manager.authenticate_user('bob', 'wrong_password')}")
    
    # Test search (vulnerable to SQL injection)
    print("Searching users...")
    results = manager.search_users("alice")
    print(f"Search results: {results}")
    
    # Test getting all users
    print("All users:")
    all_users = manager.get_all_users()
    for user in all_users:
        print(f"  {user}")

if __name__ == "__main__":
    main()