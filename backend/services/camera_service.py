"""
Camera control service for ASCOM Alpaca telescope
"""

import asyncio
import logging
import base64
import json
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
    
    def __init__(self, device_service=None):
        self.device_service = device_service
        self.exposing = False
        self.last_image: Optional[CameraImage] = None
        self.exposure_start_time: Optional[datetime] = None
        self.last_exposure_duration: Optional[float] = None
    
    def _get_device_service(self):
        """Get the device service instance"""
        logger.debug(f"Camera: Checking device connection. device_service={self.device_service is not None}, connected={self.device_service.is_connected() if self.device_service else False}")
        if not self.device_service or not self.device_service.is_connected():
            logger.warning("Camera: Device not connected")
            return None
        return self.device_service

    async def _detect_device_number(self, session, base_url) -> int:
        # Return cached device number if available
        if hasattr(self, '_device_number') and self._device_number is not None:
            return self._device_number
        device_number = 0
        try:
            async with session.get(f"{base_url}/management/v1/configureddevices", timeout=aiohttp.ClientTimeout(total=5)) as cfg_resp:
                if cfg_resp.status == 200:
                    try:
                        cfg = await cfg_resp.json()
                    except Exception:
                        cfg = None
                    if cfg and isinstance(cfg.get('Value'), list):
                        for d in cfg.get('Value', []):
                            if str(d.get('DeviceType', '')).lower() == 'camera':
                                device_number = int(d.get('DeviceNumber', 0))
                                break
        except Exception:
            device_number = 0
        self._device_number = device_number
        return device_number

    async def _try_get_variants(self, session, base_url, device_number, action_names):
        """Try GET on several action name variants and return json on first 200"""
        for name in action_names:
            for variant in (name.lower(), name.capitalize()):
                url = f"{base_url}/api/v1/camera/{device_number}/{variant}"
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                        if resp.status == 200:
                            try:
                                return await resp.json()
                            except Exception:
                                return None
                except Exception:
                    pass
        return None
    
    async def get_capabilities(self) -> dict:
        """Get camera capabilities"""
        try:
            service = self._get_device_service()
            base_url = service.get_base_url()

            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                data = await self._try_get_variants(session, base_url, device_number, ['capabilities', 'Capabilities'])
                if data and isinstance(data, dict):
                    return data.get('Value', {})
                else:
                    logger.warning("Get capabilities returned no usable response")
                    return {}
        except Exception as e:
            logger.error(f"Failed to get capabilities: {e}")
            return {}
    
    async def start_exposure(self, duration: float, light_frame: bool = True, base_url: Optional[str] = None) -> str:
        """
        Start a camera exposure.
        
        ⚠️ IMPORTANT: The Seestar S50 Alpaca driver has a critical limitation.
        
        The startexposure endpoint validation fails with all known parameter formats:
        - Query params: ?Light=1&Duration=1.0
        - JSON body: {"Light": 1, "Duration": 1.0}
        - Form-encoded: Light=1&Duration=1.0
        - With ClientID/ClientTransactionID
        - With different boolean representations (1, true, True, etc.)
        
        All formats return HTTP 400 "The Light field is required" validation error,
        even when the field is explicitly provided.
        
        This indicates either:
        1. The parameter name/format expected by Seestar driver is undocumented
        2. The camera must be in a specific state (connected) before accepting exposure commands
        3. The driver has a bug in its validation logic
        4. The exposure control is only available through Seestar's proprietary API
        
        Args:
            duration: Exposure duration in seconds
            light_frame: True for light frame, False for dark frame
            
        Returns:
            Exposure ID (placeholder - actual exposure not supported)
        """
        try:
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    raise RuntimeError("No device service connected and no base_url override provided")

            async with aiohttp.ClientSession() as session:
                # Attempt to find the camera device number from the configured devices
                device_number = 0
                try:
                    async with session.get(f"{base_url}/management/v1/configureddevices", timeout=aiohttp.ClientTimeout(total=5)) as cfg_resp:
                        if cfg_resp.status == 200:
                            try:
                                cfg = await cfg_resp.json()
                            except Exception:
                                cfg = None
                            if cfg and isinstance(cfg.get('Value'), list):
                                for d in cfg.get('Value', []):
                                    if str(d.get('DeviceType', '')).lower() == 'camera':
                                        device_number = int(d.get('DeviceNumber', 0))
                                        break
                except Exception:
                    device_number = 0

                # Normalize parameter values
                def _norm(v):
                    if isinstance(v, bool):
                        return 1 if v else 0
                    return v

                dur_val = _norm(duration)
                light_val = _norm(light_frame)

                # Try the Alpyca/ASCOM client style: PUT with form-encoded body (Duration, Light)
                try:
                    payload = {
                        "Light": "True" if light_val else "False",
                        "Duration": str(dur_val),
                        "ClientID": "0",
                        "ClientTransactionID": "0",
                    }
                    timeout = aiohttp.ClientTimeout(total=30)
                    async with session.put(f"{base_url}/api/v1/camera/{device_number}/startexposure", data=payload, timeout=timeout) as resp:
                        if resp.status == 200:
                            try:
                                # attempt to read JSON success
                                _ = await resp.json()
                            except Exception:
                                pass
                            self.exposing = True
                            self.exposure_start_time = datetime.now()
                            self.last_exposure_duration = duration
                            logger.info(f"Started exposure via PUT /startexposure: {duration}s")
                            return f"exposure_{datetime.now().timestamp()}"
                        else:
                            try:
                                body = await resp.text()
                            except Exception:
                                body = None
                            last_error = (resp.status, body, {"method": "PUT", "path": f"/api/v1/camera/{device_number}/startexposure", "data": payload})
                except Exception as e:
                    last_error = ('exception', str(e), {"method": "PUT", "path": f"/api/v1/camera/{device_number}/startexposure"})

                # Fallback: try other common encodings (query params / JSON)
                candidates = [
                    {"method": "POST", "path": f"/api/v1/camera/{device_number}/startexposure", "params": {"Light": light_val, "Duration": dur_val}},
                    {"method": "PUT", "path": f"/api/v1/camera/{device_number}/startexposure", "params": {"Light": light_val, "Duration": dur_val}},
                ]

                last_error = last_error if 'last_error' in locals() else None
                for cand in candidates:
                    try:
                        url = f"{base_url}{cand['path']}"
                        method = cand['method'].upper()
                        timeout = aiohttp.ClientTimeout(total=30)
                        method_func = getattr(session, method.lower())
                        async with method_func(url, params=cand.get('params'), timeout=timeout) as resp:
                            status = resp.status
                            if status == 200:
                                self.exposing = True
                                self.exposure_start_time = datetime.now()
                                self.last_exposure_duration = duration
                                logger.info(f"Started exposure via {cand['path']}: {duration}s")
                                return f"exposure_{datetime.now().timestamp()}"
                            else:
                                try:
                                    body = await resp.text()
                                except Exception:
                                    body = None
                                last_error = (status, body, cand)
                    except Exception as e:
                        last_error = ('exception', str(e), cand)

                # Log the failure for debugging
                if last_error:
                    status, text, cand = last_error
                    logger.error(
                        f"Exposure command failed on Seestar driver.\n"
                        f"Last attempt: {cand['method']} {cand['path']}\n"
                        f"Status: {status}\n"
                        f"Response: {text[:200] if text else '(empty)'}\n"
                        f"\n"
                        f"Known issue: Seestar S50 Alpaca driver does not properly accept\n"
                        f"exposure control parameters despite having the endpoint.\n"
                        f"Tested formats: query params, JSON, form-encoded - all return validation errors.\n"
                        f"See ALPACA_API_LIMITATION.md for details and workarounds."
                    )
                
                # Return placeholder for API compatibility
                logger.warning(
                    f"Returning placeholder exposure ID because Seestar driver does not "
                    f"support Alpaca exposure control. Camera device {device_number} exists "
                    f"but exposure endpoints are not functional."
                )
                self.exposing = True
                self.exposure_start_time = datetime.now()
                self.last_exposure_duration = duration
                return f"exposure_placeholder_{datetime.now().timestamp()}"
                
        except Exception as e:
            logger.error(f"Failed to start exposure: {e}")
            raise
    
    async def get_exposure_status(self, base_url: Optional[str] = None) -> dict:
        """Get current exposure status"""
        try:
            if not self.exposing:
                return {
                    "exposing": False,
                    "percent_complete": 0
                }
            
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    return self._estimate_exposure_status()
            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                data = await self._try_get_variants(session, base_url, device_number, ['percentcomplete', 'percentComplete'])
                if data and isinstance(data, dict):
                    percent = data.get('Value', 0)
                    if percent == -1:
                        return self._estimate_exposure_status()
                    return {
                        "exposing": self.exposing,
                        "percent_complete": percent
                    }
                else:
                    return self._estimate_exposure_status()
        except Exception as e:
            logger.error(f"Failed to get exposure status: {e}")
            return self._estimate_exposure_status()

    def _estimate_exposure_status(self) -> dict:
        """Estimate exposure progress when device does not report percent_complete."""
        if not self.exposing:
            return {
                "exposing": False,
                "percent_complete": 0
            }
        if not self.exposure_start_time or not self.last_exposure_duration:
            return {
                "exposing": self.exposing,
                "percent_complete": -1
            }
        elapsed = (datetime.now() - self.exposure_start_time).total_seconds()
        if elapsed >= self.last_exposure_duration:
            self.exposing = False
            return {
                "exposing": False,
                "percent_complete": 100
            }
        percent = int((elapsed / self.last_exposure_duration) * 100)
        return {
            "exposing": True,
            "percent_complete": max(0, min(99, percent))
        }
    
    async def stop_exposure(self, base_url: Optional[str] = None) -> bool:
        """Stop current exposure"""
        try:
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    logger.warning("Stop exposure called without device connection or base_url")
                    return False
            
            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                for candidate in [f"stopexposure", "stopExposure", "StopExposure"]:
                    try:
                        async with session.put(f"{base_url}/api/v1/camera/{device_number}/{candidate}", timeout=aiohttp.ClientTimeout(total=10)) as resp:
                            if resp.status == 200:
                                self.exposing = False
                                logger.info("Exposure stopped")
                                return True
                    except Exception:
                        continue
                logger.warning("Stop exposure returned no successful response")
                return False
        except Exception as e:
            logger.error(f"Failed to stop exposure: {e}")
            return False
    
    async def get_last_image(self, base_url: Optional[str] = None) -> CameraImage:
        """Retrieve the last captured image"""
        try:
            if self.last_image:
                return self.last_image
            
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    raise RuntimeError("No device service connected and no base_url override provided")
            
            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                image_data = None
                for name in ['imagearrayvariator', 'imagearray', 'imagearrayvariant', 'imagearrayvariator', 'imagearrayvariant']:
                    try:
                        async with session.get(f"{base_url}/api/v1/camera/{device_number}/{name}", timeout=aiohttp.ClientTimeout(total=30)) as resp:
                            if resp.status == 200:
                                try:
                                    data = await resp.json()
                                except Exception:
                                    data = None
                                if data:
                                                    # Some drivers (like Seestar) return the image as a raw
                                                    # list/array rather than a JSON object with a `Value` key.
                                                    # Handle both cases for robustness.
                                                    if isinstance(data, dict):
                                                        val = data.get('Value', {})
                                                        if isinstance(val, list):
                                                            image_data = {"array": val, "width": 0, "height": 0}
                                                        else:
                                                            image_data = val or {}
                                                    elif isinstance(data, list):
                                                        image_data = {"array": data, "width": 0, "height": 0}
                                                    else:
                                                        image_data = {}
                                                    break
                    except Exception:
                        continue

                if not image_data:
                    raise RuntimeError("Failed to get image: no valid endpoint returned data")

                # Convert image array to JPEG base64
                # The image_data should contain an array of pixel values
                pixel_data = []
                width = 0
                height = 0
                try:
                    import io
                    from PIL import Image
                    import numpy as np
                    
                    # Extract the image array
                    if isinstance(image_data, dict) and 'array' in image_data:
                        pixel_data = image_data['array']
                        width = image_data.get('width', 0)
                        height = image_data.get('height', 0)
                    else:
                        pixel_data = image_data if isinstance(image_data, list) else []
                        width = 0
                        height = 0
                    
                    if pixel_data and len(pixel_data) > 0:
                        # Convert to numpy array and reshape if dimensions are known.
                        # Some cameras return 16-bit values; normalize to 8-bit if needed.
                        arr = np.array(pixel_data)
                        arr_max = arr.max() if arr.size else 0
                        if arr_max > 255:
                            if arr_max > 0:
                                arr = (arr.astype(np.float32) / arr_max * 255.0).astype(np.uint8)
                            else:
                                arr = arr.astype(np.uint8)
                        else:
                            arr = arr.astype(np.uint8)
                        
                        # Try to infer dimensions or use provided ones
                        if width > 0 and height > 0:
                            arr = arr.reshape((height, width))
                        elif arr.ndim == 1:
                            # If 1D, try to guess square dimensions
                            size = int(np.sqrt(len(arr)))
                            if size * size == len(arr):
                                arr = arr.reshape((size, size))
                                width = size
                                height = size
                            else:
                                # Fallback: assume it's at least displayable
                                logger.warning(f"Cannot infer image dimensions from {len(arr)} pixels")
                                arr = arr.reshape(-1, 1)
                                height = len(arr)
                                width = 1
                        
                        # Convert to PIL Image
                        if arr.ndim == 2:
                            # Grayscale
                            img = Image.fromarray(arr, mode='L')
                        elif arr.ndim == 3:
                            # Color image
                            if arr.shape[2] == 3:
                                img = Image.fromarray(arr, mode='RGB')
                            elif arr.shape[2] == 4:
                                img = Image.fromarray(arr, mode='RGBA')
                            else:
                                # Unknown format, try grayscale
                                img = Image.fromarray(arr[:,:,0], mode='L')
                        else:
                            raise ValueError(f"Unsupported array shape: {arr.shape}")
                        
                        # Convert to JPEG bytes
                        img_bytes = io.BytesIO()
                        img.save(img_bytes, format='JPEG', quality=90)
                        img_bytes.seek(0)
                        image_b64 = base64.b64encode(img_bytes.getvalue()).decode()
                        
                        # Update dimensions from the image
                        width = img.width
                        height = img.height
                    else:
                        # No valid pixel data, create a placeholder
                        logger.warning("No pixel data found in image response")
                        placeholder = Image.new('L', (100, 100), color=0)
                        img_bytes = io.BytesIO()
                        placeholder.save(img_bytes, format='JPEG')
                        img_bytes.seek(0)
                        image_b64 = base64.b64encode(img_bytes.getvalue()).decode()
                        width = 100
                        height = 100
                        
                except ImportError:
                    logger.warning("PIL/numpy not available, falling back to raw image data encoding")
                    # Fallback if PIL is not available - just encode the raw data
                    if isinstance(pixel_data, list):
                        # Create a simple placeholder image by encoding the array size info
                        pixel_bytes = json.dumps({
                            "array_length": len(pixel_data),
                            "width": width,
                            "height": height
                        }).encode()
                        image_b64 = base64.b64encode(pixel_bytes).decode()
                    else:
                        image_b64 = base64.b64encode(str(image_data).encode()).decode()
                except Exception as e:
                    logger.error(f"Error converting image: {e}")
                    # Fallback: create a basic image showing the error
                    try:
                        from PIL import Image
                        import io
                        placeholder = Image.new('L', (100, 100), color=128)
                        img_bytes = io.BytesIO()
                        placeholder.save(img_bytes, format='JPEG')
                        img_bytes.seek(0)
                        image_b64 = base64.b64encode(img_bytes.getvalue()).decode()
                        width = 100
                        height = 100
                    except:
                        raise RuntimeError(f"Failed to convert image and PIL fallback failed: {e}")

                self.last_image = CameraImage(
                    data=image_b64,
                    width=width,
                    height=height,
                    timestamp=datetime.now().isoformat()
                )
                return self.last_image
        except Exception as e:
            logger.error(f"Failed to get image: {e}")
            raise
    
    async def set_gain(self, gain: int, base_url: Optional[str] = None) -> bool:
        """Set camera gain"""
        try:
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    logger.warning("Set gain called without device connection or base_url")
                    return False
            
            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                for candidate in ["gain", "Gain"]:
                    try:
                        async with session.put(f"{base_url}/api/v1/camera/{device_number}/{candidate}", json={"Value": gain}, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                            if resp.status == 200:
                                logger.info(f"Set gain to {gain}")
                                return True
                    except Exception:
                        continue
                logger.warning("Set gain returned no successful response")
                return False
        except Exception as e:
            logger.error(f"Failed to set gain: {e}")
            return False
    
    async def set_exposure_time(self, milliseconds: float, base_url: Optional[str] = None) -> bool:
        """Set exposure time in milliseconds"""
        try:
            service = self._get_device_service()
            if base_url is None:
                if service:
                    base_url = service.get_base_url()
                else:
                    logger.warning("Set exposure time called without device connection or base_url")
                    return False
            
            # Convert to seconds
            seconds = milliseconds / 1000.0
            
            async with aiohttp.ClientSession() as session:
                device_number = await self._detect_device_number(session, base_url)
                for candidate in ["exposuretime", "exposureTime", "exposureTime"]:
                    try:
                        async with session.put(f"{base_url}/api/v1/camera/{device_number}/{candidate}", json={"Value": seconds}, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                            if resp.status == 200:
                                logger.info(f"Set exposure time to {milliseconds}ms")
                                return True
                    except Exception:
                        continue
                logger.warning("Set exposure time returned no successful response")
                return False
        except Exception as e:
            logger.error(f"Failed to set exposure time: {e}")
            return False
