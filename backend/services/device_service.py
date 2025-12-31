"""
Device discovery and connection management service
"""

import asyncio
import logging
from typing import List, Optional
import aiohttp
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class DeviceInfo(BaseModel):
    host: str
    port: int
    device_type: str
    device_number: int


class DeviceService:
    """Manages device discovery and connections"""
    
    def __init__(self):
        self.connected = False
        self.current_host: Optional[str] = None
        self.current_port: Optional[int] = None
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def discover_devices(self, host: str) -> List[DeviceInfo]:
        """
        Discover ASCOM Alpaca devices on a host
        
        Args:
            host: IP address of the Alpaca server
            
        Returns:
            List of discovered device information
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"http://{host}:11111/management/v1/configureddevices"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        devices = []
                        for device in data.get('Value', []):
                            devices.append(DeviceInfo(
                                host=host,
                                port=11111,
                                device_type=device.get('DeviceType'),
                                device_number=device.get('DeviceNumber')
                            ))
                        return devices
                    else:
                        logger.warning(f"Discovery request returned status {resp.status}")
                        return []
        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
            return []
    
    async def connect(self, host: str, port: int = 11111) -> bool:
        """
        Connect to an ASCOM Alpaca device
        
        Args:
            host: IP address of the device
            port: Port number (default 11111)
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Test connection
            async with aiohttp.ClientSession() as session:
                url = f"http://{host}:{port}/management/v1/configureddevices"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        self.current_host = host
                        self.current_port = port
                        self.connected = True
                        logger.info(f"Connected to device at {host}:{port}")
                        return True
                    else:
                        logger.warning(f"Connection test returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from the device"""
        try:
            self.connected = False
            self.current_host = None
            self.current_port = None
            logger.info("Disconnected from device")
            return True
        except Exception as e:
            logger.error(f"Disconnection failed: {e}")
            return False
    
    async def disconnect_all(self):
        """Cleanup all connections"""
        await self.disconnect()
        if self._session:
            await self._session.close()
    
    def is_connected(self) -> bool:
        """Check if currently connected"""
        return self.connected
    
    def get_base_url(self) -> str:
        """Get the base URL for API requests"""
        if not self.current_host or not self.current_port:
            raise RuntimeError("Not connected to device")
        return f"http://{self.current_host}:{self.current_port}"
