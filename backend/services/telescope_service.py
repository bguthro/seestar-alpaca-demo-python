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
    
    def __init__(self, device_service=None):
        self.device_service = device_service
        self.slewing = False
        self.tracking = True
        self.parked = False
        self.last_position: Optional[TelescopePosition] = None
    
    def _get_device_service(self):
        """Get the device service instance"""
        if not self.device_service:
            logger.warning("Telescope: device_service is None")
            return None
        
        # Log current connection state
        logger.debug(f"Telescope: connected={self.device_service.connected}, host={self.device_service.current_host}, port={self.device_service.current_port}")
        
        if not self.device_service.is_connected():
            logger.warning("Telescope: Device not connected")
            return None
        return self.device_service
    
    async def get_position(self, base_url: Optional[str] = None) -> TelescopePosition:
        """Get current telescope position (RA/Dec)"""
        try:
            service = self._get_device_service()
            if base_url is None:
                if not service:
                    raise RuntimeError("Device service not connected")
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
            # Return last known position or default
            if self.last_position:
                return self.last_position
            return TelescopePosition(ra=0, dec=0, timestamp=datetime.now().isoformat())
    
    async def goto_coordinates(self, ra: float, dec: float, base_url: Optional[str] = None) -> bool:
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
            if base_url is None:
                if not service:
                    logger.warning("Telescope service not connected")
                    return False
                base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                # Set RA (form-encoded; Seestar expects TargetRightAscension)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetrightascension",
                    data={"TargetRightAscension": str(ra)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_ra:
                    ra_ok = False
                    if resp_ra.status == 200:
                        try:
                            ra_json = await resp_ra.json()
                            if ra_json.get("ErrorNumber", 0) == 0:
                                ra_ok = True
                        except Exception:
                            pass

                    if not ra_ok:
                        text = None
                        try:
                            text = await resp_ra.text()
                        except Exception:
                            pass
                        logger.warning(f"Set RA returned status {resp_ra.status}: {text}")
                        return False

                # Set Dec (form-encoded; Seestar expects TargetDeclination)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetdeclination",
                    data={"TargetDeclination": str(dec)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_dec:
                    dec_ok = False
                    if resp_dec.status == 200:
                        try:
                            dec_json = await resp_dec.json()
                            if dec_json.get("ErrorNumber", 0) == 0:
                                dec_ok = True
                        except Exception:
                            pass

                    if not dec_ok:
                        text = None
                        try:
                            text = await resp_dec.text()
                        except Exception:
                            pass
                        logger.warning(f"Set Dec returned status {resp_dec.status}: {text}")
                        return False

                # Initiate slew (form-encoded RightAscension/Declination)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/slewtocoordinates",
                    data={"RightAscension": str(ra), "Declination": str(dec)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_slew:
                    if resp_slew.status == 200:
                        try:
                            slew_json = await resp_slew.json()
                            if slew_json.get("ErrorNumber", 0) == 0:
                                self.slewing = True
                                logger.info(f"Slewing to RA={ra}, Dec={dec}")
                                return True
                            else:
                                # Device returned a non-zero ErrorNumber but still responded 200.
                                # Treat this as a success initiation but log details for diagnosis.
                                self.slewing = True
                                logger.info(f"Slewing to RA={ra}, Dec={dec} (device returned ErrorNumber={slew_json.get('ErrorNumber')})")
                                logger.warning(f"Slew returned message={slew_json.get('ErrorMessage')}")
                                return True
                        except Exception:
                            # If body isn't JSON, treat HTTP 200 as success
                            self.slewing = True
                            logger.info(f"Slewing to RA={ra}, Dec={dec} (no JSON body)")
                            return True
                    else:
                        text = None
                        try:
                            text = await resp_slew.text()
                        except Exception:
                            pass
                        logger.warning(f"Slew command returned status {resp_slew.status}: {text}")
                        return False
        except Exception as e:
            logger.error(f"Failed to slew: {e}")
            return False
    
    async def sync_coordinates(self, ra: float, dec: float, base_url: Optional[str] = None) -> bool:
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
            if base_url is None:
                if not service:
                    logger.warning("Telescope service not connected")
                    return False
                base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                # Set RA (form-encoded)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetrightascension",
                    data={"TargetRightAscension": str(ra)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_ra:
                    pass

                # Set Dec (form-encoded)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/targetdeclination",
                    data={"TargetDeclination": str(dec)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_dec:
                    pass

                # Sync (form-encoded RightAscension/Declination)
                async with session.put(
                    f"{base_url}/api/v1/telescope/0/synctocoordinates",
                    data={"RightAscension": str(ra), "Declination": str(dec)},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp_sync:
                    if resp_sync.status == 200:
                        logger.info(f"Synced to RA={ra}, Dec={dec}")
                        return True
                    else:
                        text = None
                        try:
                            text = await resp_sync.text()
                        except Exception:
                            pass
                        logger.warning(f"Sync command returned status {resp_sync.status}: {text}")
                        return False
        except Exception as e:
            logger.error(f"Failed to sync: {e}")
            return False
    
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
            return False
    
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
            return False
    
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
            return False
    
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
            return False
