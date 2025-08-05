import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
LOG_CHANNEL_ID = int(os.getenv('LOG_CHANNEL_ID', 0))
GUILD_ID = int(os.getenv('GUILD_ID', 0))

# Protection Settings
MAX_VIOLATIONS = 3  # Maximum violations before removing permissions
VIOLATION_RESET_TIME = 86400  # 24 hours in seconds

# Database
DATABASE_PATH = 'protection_bot.db'

# Colors for embeds
COLORS = {
    'success': 0x00ff00,
    'warning': 0xffff00,
    'error': 0xff0000,
    'info': 0x0099ff
}