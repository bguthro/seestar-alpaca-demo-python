"""
Server configuration and utilities
"""

import os
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class Config:
    """Application configuration"""
    
    # Alpaca Settings
    ALPACA_HOST = os.getenv('ALPACA_HOST', 'localhost')
    ALPACA_PORT = int(os.getenv('ALPACA_PORT', '11111'))
    ALPACA_TIMEOUT = 10
    
    # Device Settings (SeeStar)
    DEVICE_HOST = os.getenv('DEVICE_HOST', 'seestar.local')
    DEVICE_PORT = int(os.getenv('DEVICE_PORT', '32323'))
    
    # Server Settings
    DEBUG = os.getenv('DEBUG', 'False') == 'True'
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', '8000'))
    TRUSTED_HOSTS = os.getenv('TRUSTED_HOSTS', '*').split(',')
    
    # CORS Settings
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')


class DeviceConfig:
    """Device-specific configuration"""
    
    def __init__(self, device_type: str, device_number: int):
        self.device_type = device_type
        self.device_number = device_number
    
    def get_api_endpoint(self, base_url: str, action: str) -> str:
        """Build Alpaca API endpoint"""
        return f"{base_url}/api/v1/{self.device_type}/{self.device_number}/{action}"


def setup_logging():
    """Configure application logging"""
    logging.basicConfig(
        level=Config.LOG_LEVEL,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
