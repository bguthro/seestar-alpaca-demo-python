"""
Telescope control service for ASCOM Alpaca
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional
import aiohttp
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class TelescopePosition(BaseModel):
    ra: float
    dec: float
    timestamp: str


class TelescopeService:
    """Manages telescope operations via ASCOM Alpaca"""
    
    def __init__(self):
        self.slewing = False
        self.tracking = True
        self.parked = False
        self.last_position: Optional[TelescopePosition] = None
    
    def _get_device_service(self):
        """Get the global device service instance"""
        from main import device_service
        if not device_service or not device_service.is_connected():
            raise RuntimeError("Device not connected")
        return device_service
    
    async def get_position(self) -> TelescopePosition:
        """Get current telescope position (RA/Dec)"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                # Get RA
                async with session.get(
                    f"{base_url}/api/v1/telescope/0/rightascension",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_ra:
                    ra_data = await resp_ra.json() if resp_ra.status == 200 else {}
                
                # Get Dec
                async with session.get(
                    f"{base_url}/api/v1/telescope/0/declination",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_dec:
                    dec_data = await resp_dec.json() if resp_dec.status == 200 else {}
                
                ra = ra_data.get('Value', 0.0)
                dec = dec_data.get('Value', 0.0)
                
                position = TelescopePosition(
                    ra=ra,
                    dec=dec,
                    timestamp=datetime.now().isoformat()
                )
                self.last_position = position
                return position
        except Exception as e:
            logger.error(f"Failed to get position: {e}")
            raise
    
    async def goto_coordinates(self, ra: float, dec: float) -> bool:
        """
        Move telescope to specified RA/Dec coordinates
        
        Args:
            ra: Right Ascension in hours (0-24)
            dec: Declination in degrees (-90 to +90)
            
        Returns:
            True if slew initiated
        """
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                # Set RA
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetrightascension",
                    json={"Value": ra},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_ra:
                    if resp_ra.status != 200:
                        logger.warning(f"Set RA returned status {resp_ra.status}")
                
                # Set Dec
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetdeclination",
                    json={"Value": dec},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_dec:
                    if resp_dec.status != 200:
                        logger.warning(f"Set Dec returned status {resp_dec.status}")
                
                # Initiate slew
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/slewtocoordinates",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_slew:
                    if resp_slew.status == 200:
                        self.slewing = True
                        logger.info(f"Slewing to RA={ra}, Dec={dec}")
                        return True
                    else:
                        logger.warning(f"Slew command returned status {resp_slew.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to slew: {e}")
            raise
    
    async def sync_coordinates(self, ra: float, dec: float) -> bool:
        """
        Sync telescope to coordinates without moving
        
        Args:
            ra: Right Ascension in hours (0-24)
            dec: Declination in degrees (-90 to +90)
            
        Returns:
            True if sync successful
        """
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                # Set RA
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetrightascension",
                    json={"Value": ra},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_ra:
                    pass
                
                # Set Dec
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetdeclination",
                    json={"Value": dec},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_dec:
                    pass
                
                # Sync
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/synctocoordinates",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_sync:
                    if resp_sync.status == 200:
                        logger.info(f"Synced to RA={ra}, Dec={dec}")
                        return True
                    else:
                        logger.warning(f"Sync command returned status {resp_sync.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to sync: {e}")
            raise
    
    async def park(self) -> bool:
        """Park the telescope"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/park",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        self.parked = True
                        logger.info("Telescope parked")
                        return True
                    else:
                        logger.warning(f"Park command returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to park: {e}")
            raise
    
    async def unpark(self) -> bool:
        """Unpark the telescope"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/unpark",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        self.parked = False
                        logger.info("Telescope unparked")
                        return True
                    else:
                        logger.warning(f"Unpark command returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to unpark: {e}")
            raise
    
    async def set_slew_rate(self, rate: int) -> bool:
        """
        Set telescope slew rate
        
        Args:
            rate: Slew rate index (0-4, typically 0=max, 4=min)
            
        Returns:
            True if successful
        """
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            if not 0 <= rate <= 4:
                raise ValueError("Slew rate must be between 0 and 4")
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/slewrate",
                    json={"Value": rate},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        logger.info(f"Set slew rate to {rate}")
                        return True
                    else:
                        logger.warning(f"Set slew rate returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to set slew rate: {e}")
            raise
    
    async def get_tracking_status(self) -> dict:
        """Get telescope tracking status"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{base_url}/api/v1/telescope/0/tracking",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.tracking = data.get('Value', False)
                        return {"tracking": self.tracking}
                    else:
                        return {"tracking": self.tracking}
        except Exception as e:
            logger.error(f"Failed to get tracking status: {e}")
            return {"tracking": self.tracking}
    
    async def set_tracking(self, enabled: bool) -> bool:
        """Enable or disable telescope tracking"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/tracking",
                    json={"Value": enabled},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        self.tracking = enabled
                        logger.info(f"Tracking {'enabled' if enabled else 'disabled'}")
                        return True
                    else:
                        logger.warning(f"Set tracking returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to set tracking: {e}")
            raise
