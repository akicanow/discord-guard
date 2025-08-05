import aiosqlite
import asyncio
from datetime import datetime, timedelta
from config import DATABASE_PATH, VIOLATION_RESET_TIME

class Database:
    def __init__(self):
        self.db_path = DATABASE_PATH
    
    async def init_db(self):
        """Initialize database tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Whitelist table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS whitelist (
                    user_id INTEGER PRIMARY KEY,
                    added_by INTEGER NOT NULL,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reason TEXT
                )
            ''')
            
            # Violations table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    violation_type TEXT NOT NULL,
                    violation_count INTEGER DEFAULT 1,
                    last_violation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    target_user INTEGER,
                    reason TEXT
                )
            ''')
            
            # Settings table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    guild_id INTEGER PRIMARY KEY,
                    log_channel_id INTEGER,
                    protection_enabled BOOLEAN DEFAULT 1,
                    ban_protection BOOLEAN DEFAULT 1,
                    kick_protection BOOLEAN DEFAULT 1,
                    webhook_protection BOOLEAN DEFAULT 1
                )
            ''')
            
            await db.commit()
    
    async def add_to_whitelist(self, user_id: int, added_by: int, reason: str = None):
        """Add user to whitelist"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                'INSERT OR REPLACE INTO whitelist (user_id, added_by, reason) VALUES (?, ?, ?)',
                (user_id, added_by, reason)
            )
            await db.commit()
    
    async def remove_from_whitelist(self, user_id: int):
        """Remove user from whitelist"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('DELETE FROM whitelist WHERE user_id = ?', (user_id,))
            await db.commit()
    
    async def is_whitelisted(self, user_id: int) -> bool:
        """Check if user is whitelisted"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('SELECT user_id FROM whitelist WHERE user_id = ?', (user_id,))
            result = await cursor.fetchone()
            return result is not None
    
    async def get_whitelist(self):
        """Get all whitelisted users"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('SELECT * FROM whitelist ORDER BY added_at DESC')
            return await cursor.fetchall()
    
    async def add_violation(self, user_id: int, violation_type: str, target_user: int = None, reason: str = None):
        """Add or update violation for user"""
        async with aiosqlite.connect(self.db_path) as db:
            # Check if user has recent violations
            cursor = await db.execute(
                'SELECT violation_count FROM violations WHERE user_id = ? AND violation_type = ? AND datetime(last_violation) > datetime("now", "-{} seconds")'.format(VIOLATION_RESET_TIME),
                (user_id, violation_type)
            )
            result = await cursor.fetchone()
            
            if result:
                # Update existing violation
                new_count = result[0] + 1
                await db.execute(
                    'UPDATE violations SET violation_count = ?, last_violation = CURRENT_TIMESTAMP, target_user = ?, reason = ? WHERE user_id = ? AND violation_type = ?',
                    (new_count, target_user, reason, user_id, violation_type)
                )
            else:
                # Create new violation record
                await db.execute(
                    'INSERT INTO violations (user_id, violation_type, target_user, reason) VALUES (?, ?, ?, ?)',
                    (user_id, violation_type, target_user, reason)
                )
                new_count = 1
            
            await db.commit()
            return new_count
    
    async def get_violation_count(self, user_id: int, violation_type: str) -> int:
        """Get current violation count for user"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                'SELECT violation_count FROM violations WHERE user_id = ? AND violation_type = ? AND datetime(last_violation) > datetime("now", "-{} seconds")'.format(VIOLATION_RESET_TIME),
                (user_id, violation_type)
            )
            result = await cursor.fetchone()
            return result[0] if result else 0
    
    async def reset_violations(self, user_id: int, violation_type: str = None):
        """Reset violations for user"""
        async with aiosqlite.connect(self.db_path) as db:
            if violation_type:
                await db.execute('DELETE FROM violations WHERE user_id = ? AND violation_type = ?', (user_id, violation_type))
            else:
                await db.execute('DELETE FROM violations WHERE user_id = ?', (user_id,))
            await db.commit()
    
    async def get_settings(self, guild_id: int):
        """Get guild settings"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('SELECT * FROM settings WHERE guild_id = ?', (guild_id,))
            return await cursor.fetchone()
    
    async def update_settings(self, guild_id: int, **kwargs):
        """Update guild settings"""
        async with aiosqlite.connect(self.db_path) as db:
            # Insert or update settings
            await db.execute(
                '''INSERT OR REPLACE INTO settings 
                   (guild_id, log_channel_id, protection_enabled, ban_protection, kick_protection, webhook_protection) 
                   VALUES (?, ?, ?, ?, ?, ?)''',
                (
                    guild_id,
                    kwargs.get('log_channel_id'),
                    kwargs.get('protection_enabled', 1),
                    kwargs.get('ban_protection', 1),
                    kwargs.get('kick_protection', 1),
                    kwargs.get('webhook_protection', 1)
                )
            )
            await db.commit()

# Global database instance
db = Database()