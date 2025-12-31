"""
Camera control service for ASCOM Alpaca telescope
"""

import asyncio
import logging
import base64
from typing import Optional
from datetime import datetime
import aiohttp
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Import device service (will be injected at runtime)
device_service = None


class CameraImage(BaseModel):
    data: str  # Base64 encoded
    width: int
    height: int
    timestamp: str


class CameraService:
    """Manages camera operations via ASCOM Alpaca"""
    
    def __init__(self):
        self.exposing = False
        self.last_image: Optional[CameraImage] = None
        self.exposure_start_time: Optional[datetime] = None
    
    def _get_device_service(self):
        """Get the global device service instance"""
        from main import device_service
        if not device_service or not device_service.is_connected():
            raise RuntimeError("Device not connected")
        return device_service
    
    async def get_capabilities(self) -> dict:
        """Get camera capabilities"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{base_url}/api/v1/camera/0/capabilities",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get('Value', {})
                    else:
                        logger.warning(f"Get capabilities returned status {resp.status}")
                        return {}
        except Exception as e:
            logger.error(f"Failed to get capabilities: {e}")
            return {}
    
    async def start_exposure(self, duration: float, light_frame: bool = True) -> str:
        """
        Start a camera exposure
        
        Args:
            duration: Exposure duration in seconds
            light_frame: True for light frame, False for dark frame
            
        Returns:
            Exposure ID
        """
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                params = {
                    "Duration": duration,
                    "Light": light_frame
                }
                async with session.put(
                    f"{base_url}/api/v1/camera/0/exposurestartnew",
                    json=params,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        self.exposing = True
                        self.exposure_start_time = datetime.now()
                        logger.info(f"Started exposure: {duration}s")
                        return f"exposure_{datetime.now().timestamp()}"
                    else:
                        logger.warning(f"Start exposure returned status {resp.status}")
                        raise RuntimeError(f"Failed to start exposure: {resp.status}")
        except Exception as e:
            logger.error(f"Failed to start exposure: {e}")
            raise
    
    async def get_exposure_status(self) -> dict:
        """Get current exposure status"""
        try:
            if not self.exposing:
                return {
                    "exposing": False,
                    "percent_complete": 0
                }
            
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{base_url}/api/v1/camera/0/percentcomplete",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        percent = data.get('Value', 0)
                        return {
                            "exposing": self.exposing,
                            "percent_complete": percent
                        }
                    else:
                        return {
                            "exposing": self.exposing,
                            "percent_complete": -1
                        }
        except Exception as e:
            logger.error(f"Failed to get exposure status: {e}")
            return {
                "exposing": self.exposing,
                "percent_complete": -1
            }
    
    async def stop_exposure(self) -> bool:
        """Stop current exposure"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/camera/0/stopexposure",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        self.exposing = False
                        logger.info("Exposure stopped")
                        return True
                    else:
                        logger.warning(f"Stop exposure returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to stop exposure: {e}")
            return False
    
    async def get_last_image(self) -> CameraImage:
        """Retrieve the last captured image"""
        try:
            if self.last_image:
                return self.last_image
            
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{base_url}/api/v1/camera/0/imagearrayvariator",
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        image_data = data.get('Value', {})
                        
                        # Convert image array to base64
                        # This is a placeholder - actual implementation depends on image format
                        image_b64 = base64.b64encode(
                            str(image_data).encode()
                        ).decode()
                        
                        self.last_image = CameraImage(
                            data=image_b64,
                            width=image_data.get('width', 0),
                            height=image_data.get('height', 0),
                            timestamp=datetime.now().isoformat()
                        )
                        return self.last_image
                    else:
                        raise RuntimeError(f"Failed to get image: {resp.status}")
        except Exception as e:
            logger.error(f"Failed to get image: {e}")
            raise
    
    async def set_gain(self, gain: int) -> bool:
        """Set camera gain"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/camera/0/gain",
                    json={"Value": gain},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        logger.info(f"Set gain to {gain}")
                        return True
                    else:
                        logger.warning(f"Set gain returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to set gain: {e}")
            return False
    
    async def set_exposure_time(self, milliseconds: float) -> bool:
        """Set exposure time in milliseconds"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()
            
            # Convert to seconds
            seconds = milliseconds / 1000.0
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{base_url}/api/v1/camera/0/exposuretime",
                    json={"Value": seconds},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        logger.info(f"Set exposure time to {milliseconds}ms")
                        return True
                    else:
                        logger.warning(f"Set exposure time returned status {resp.status}")
                        return False
        except Exception as e:
            logger.error(f"Failed to set exposure time: {e}")
            return False
