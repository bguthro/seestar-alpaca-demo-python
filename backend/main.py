"""
SeeStar S50 Alpaca Telescope Control - FastAPI Backend
Provides REST API for controlling a SeeStar S50 telescope via ASCOM Alpaca protocol
"""

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import logging
from contextlib import asynccontextmanager

from services.device_service import DeviceService
from services.camera_service import CameraService
from services.telescope_service import TelescopeService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global services
device_service = None
camera_service = None
telescope_service = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    global device_service, camera_service, telescope_service
    
    # Startup
    logger.info("Starting SeeStar Alpaca Server")
    device_service = DeviceService()
    camera_service = CameraService()
    telescope_service = TelescopeService()
    
    yield
    
    # Shutdown
    logger.info("Shutting down SeeStar Alpaca Server")
    if device_service:
        await device_service.disconnect_all()


app = FastAPI(
    title="SeeStar S50 Alpaca Control",
    description="REST API for controlling SeeStar S50 telescope via ASCOM Alpaca",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Models
# ============================================================================

class DeviceInfo(BaseModel):
    host: str
    port: int = 11111
    device_type: str = "telescope"
    device_number: int = 0


class ConnectRequest(BaseModel):
    host: str
    port: int = 11111


class CameraImage(BaseModel):
    data: str  # Base64 encoded image data
    width: int
    height: int
    timestamp: str


class TelescopePosition(BaseModel):
    ra: float
    dec: float
    timestamp: str


# ============================================================================
# Device Discovery and Connection Endpoints
# ============================================================================

@app.get("/api/devices/discover")
async def discover_devices(host: str) -> List[DeviceInfo]:
    """Discover ASCOM Alpaca devices on the network"""
    try:
        devices = await device_service.discover_devices(host)
        return devices
    except Exception as e:
        logger.error(f"Device discovery failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/devices/connect")
async def connect_device(request: ConnectRequest) -> dict:
    """Connect to an ASCOM Alpaca device"""
    try:
        success = await device_service.connect(request.host, request.port)
        return {
            "connected": success,
            "host": request.host,
            "port": request.port
        }
    except Exception as e:
        logger.error(f"Connection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/devices/disconnect")
async def disconnect_device() -> dict:
    """Disconnect from the ASCOM Alpaca device"""
    try:
        await device_service.disconnect()
        return {"disconnected": True}
    except Exception as e:
        logger.error(f"Disconnection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/devices/status")
async def get_device_status() -> dict:
    """Get current device connection status"""
    return {
        "connected": device_service.is_connected(),
        "host": device_service.current_host,
        "port": device_service.current_port
    }


# ============================================================================
# Camera Control Endpoints
# ============================================================================

@app.get("/api/camera/capabilities")
async def get_camera_capabilities() -> dict:
    """Get camera capabilities and settings"""
    try:
        return await camera_service.get_capabilities()
    except Exception as e:
        logger.error(f"Failed to get camera capabilities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/camera/expose")
async def start_exposure(duration: float, light_frame: bool = True) -> dict:
    """Start a camera exposure"""
    try:
        exposure_id = await camera_service.start_exposure(duration, light_frame)
        return {
            "exposure_id": exposure_id,
            "duration": duration,
            "light_frame": light_frame
        }
    except Exception as e:
        logger.error(f"Failed to start exposure: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/camera/exposure-status")
async def get_exposure_status() -> dict:
    """Get current exposure status"""
    try:
        return await camera_service.get_exposure_status()
    except Exception as e:
        logger.error(f"Failed to get exposure status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/camera/stop-exposure")
async def stop_exposure() -> dict:
    """Stop current exposure"""
    try:
        await camera_service.stop_exposure()
        return {"stopped": True}
    except Exception as e:
        logger.error(f"Failed to stop exposure: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/camera/image")
async def get_last_image() -> CameraImage:
    """Retrieve the last captured image"""
    try:
        image_data = await camera_service.get_last_image()
        return image_data
    except Exception as e:
        logger.error(f"Failed to get image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/camera/gain")
async def set_camera_gain(gain: int) -> dict:
    """Set camera gain value"""
    try:
        await camera_service.set_gain(gain)
        return {"gain": gain}
    except Exception as e:
        logger.error(f"Failed to set gain: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/camera/exposure-time")
async def set_exposure_time(milliseconds: float) -> dict:
    """Set camera exposure time in milliseconds"""
    try:
        await camera_service.set_exposure_time(milliseconds)
        return {"exposure_time_ms": milliseconds}
    except Exception as e:
        logger.error(f"Failed to set exposure time: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Telescope Control Endpoints
# ============================================================================

@app.get("/api/telescope/position")
async def get_telescope_position() -> TelescopePosition:
    """Get current telescope RA/Dec position"""
    try:
        return await telescope_service.get_position()
    except Exception as e:
        logger.error(f"Failed to get telescope position: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/goto")
async def goto_coordinates(ra: float, dec: float) -> dict:
    """Move telescope to specified RA/Dec coordinates"""
    try:
        await telescope_service.goto_coordinates(ra, dec)
        return {
            "ra": ra,
            "dec": dec,
            "slewing": True
        }
    except Exception as e:
        logger.error(f"Failed to move telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/sync")
async def sync_coordinates(ra: float, dec: float) -> dict:
    """Sync telescope to specified coordinates without moving"""
    try:
        await telescope_service.sync_coordinates(ra, dec)
        return {
            "ra": ra,
            "dec": dec,
            "synced": True
        }
    except Exception as e:
        logger.error(f"Failed to sync telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/park")
async def park_telescope() -> dict:
    """Park the telescope"""
    try:
        await telescope_service.park()
        return {"parked": True}
    except Exception as e:
        logger.error(f"Failed to park telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/unpark")
async def unpark_telescope() -> dict:
    """Unpark the telescope"""
    try:
        await telescope_service.unpark()
        return {"parked": False}
    except Exception as e:
        logger.error(f"Failed to unpark telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/slew-rate")
async def set_slew_rate(rate: int) -> dict:
    """Set telescope slew rate (0-4)"""
    try:
        await telescope_service.set_slew_rate(rate)
        return {"slew_rate": rate}
    except Exception as e:
        logger.error(f"Failed to set slew rate: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/telescope/tracking")
async def get_tracking_status() -> dict:
    """Get telescope tracking status"""
    try:
        return await telescope_service.get_tracking_status()
    except Exception as e:
        logger.error(f"Failed to get tracking status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/tracking")
async def set_tracking(enabled: bool) -> dict:
    """Enable or disable telescope tracking"""
    try:
        await telescope_service.set_tracking(enabled)
        return {"tracking": enabled}
    except Exception as e:
        logger.error(f"Failed to set tracking: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Health Check
# ============================================================================

@app.get("/api/health")
async def health_check() -> dict:
    """Health check endpoint"""
    return {
        "status": "healthy",
        "connected": device_service.is_connected() if device_service else False
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
