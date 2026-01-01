"""
SeeStar S50 Alpaca Telescope Control - FastAPI Backend
Provides REST API for controlling a SeeStar S50 telescope via ASCOM Alpaca protocol
"""

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel
from typing import Optional, List
import logging
import asyncio
from contextlib import asynccontextmanager

from config import Config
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
    camera_service = CameraService(device_service=device_service)
    telescope_service = TelescopeService(device_service=device_service)
    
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

# Configure TrustedHost middleware to allow off-box access
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]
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


@app.get("/api/devices/config")
async def get_device_config() -> dict:
    """Get default device configuration"""
    return {
        "host": Config.DEVICE_HOST,
        "port": Config.DEVICE_PORT
    }

async def _build_device_debug_info(host: Optional[str] = None, port: Optional[int] = None) -> dict:
    """Build detailed debug information about device connection."""
    import aiohttp
    import random

    target_host = host if host else (device_service.current_host if device_service else None)
    target_port = port if port else (device_service.current_port if device_service else None)

    debug_info = {
        "connected": device_service.is_connected() if device_service else False,
        "host": device_service.current_host if device_service else None,
        "port": device_service.current_port if device_service else None,
        "base_url": f"http://{device_service.current_host}:{device_service.current_port}" if (device_service and device_service.current_host) else None,
        "endpoints": {},
        "target_probe": {
            "host": target_host,
            "port": target_port
        }
    }

    if not target_host or not target_port:
        return debug_info

    base_url = f"http://{target_host}:{target_port}"
    client_id = random.randint(1, 65535)
    client_transaction_id = 0

    def next_params(extra: Optional[dict] = None) -> dict:
        nonlocal client_transaction_id
        client_transaction_id += 1
        params = {"ClientID": client_id, "ClientTransactionID": client_transaction_id}
        if extra:
            params.update(extra)
        return params

    camera_device_number = None

    # Try to fetch configured devices to show what device types/numbers exist
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{base_url}/management/v1/configureddevices", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status == 200:
                    try:
                        cfg = await resp.json()
                    except Exception:
                        cfg = await resp.text()
                        try:
                            import json as _json
                            cfg = _json.loads(cfg)
                        except Exception:
                            pass
                    debug_info["configured_devices"] = cfg
                    if isinstance(cfg, dict) and isinstance(cfg.get("Value"), list):
                        for d in cfg.get("Value", []):
                            if str(d.get("DeviceType", "")).lower() == "camera":
                                camera_device_number = int(d.get("DeviceNumber", 0))
                                break
                else:
                    debug_info["configured_devices"] = {"status": resp.status}
    except Exception as e:
        debug_info["configured_devices"] = {"error": str(e)}

    # Probe likely camera device numbers if not discovered
    camera_probe = []
    connect_probe = []
    if camera_device_number is None:
        async with aiohttp.ClientSession() as session:
            for candidate in range(0, 4):
                try:
                    url = f"{base_url}/api/v1/camera/{candidate}/connected"
                    async with session.get(url, params=next_params(), timeout=aiohttp.ClientTimeout(total=2)) as resp:
                        status = resp.status
                        try:
                            body = await resp.text()
                        except Exception:
                            body = None
                    camera_probe.append({
                        "device_number": candidate,
                        "status": status,
                        "ok": status < 300,
                        "body": body
                    })
                    # Attempt to connect when endpoint exists but is not connected
                    if status < 300:
                        try:
                            async with session.put(
                                url,
                                params=next_params({"Connected": "true"}),
                                timeout=aiohttp.ClientTimeout(total=2)
                            ) as connect_resp:
                                connect_status = connect_resp.status
                                try:
                                    connect_body = await connect_resp.text()
                                except Exception:
                                    connect_body = None
                            connect_probe.append({
                                "device_number": candidate,
                                "status": connect_status,
                                "ok": connect_status < 300,
                                "body": connect_body
                            })
                        except Exception as e:
                            connect_probe.append({
                                "device_number": candidate,
                                "status": 0,
                                "ok": False,
                                "error": str(e)
                            })
                    if status < 300 and camera_device_number is None:
                        camera_device_number = candidate
                except Exception as e:
                    camera_probe.append({
                        "device_number": candidate,
                        "status": 0,
                        "ok": False,
                        "error": str(e)
                    })

    if camera_device_number is None:
        camera_device_number = 0

    debug_info["camera_device_number"] = camera_device_number
    debug_info["client_id"] = client_id
    if camera_probe:
        debug_info["camera_probe"] = camera_probe
    if connect_probe:
        debug_info["camera_connect_probe"] = connect_probe

    endpoints_to_test = [
        (f"/api/v1/camera/{camera_device_number}/connected", None),
        (f"/api/v1/camera/{camera_device_number}/imageready", None),
        (f"/api/v1/camera/{camera_device_number}/gain", None),
        (f"/api/v1/camera/{camera_device_number}/fastreadout", None),
        (f"/api/v1/camera/{camera_device_number}/imagearray", None),
        ("/api/v1/telescope/0/rightascension", None),
        ("/api/v1/telescope/0/declination", None),
    ]

    async with aiohttp.ClientSession() as session:
        for endpoint, params in endpoints_to_test:
            try:
                url = f"{base_url}{endpoint}"
                async with session.get(url, params=next_params(params), timeout=aiohttp.ClientTimeout(total=2)) as response:
                    status = response.status
                    try:
                        body = await response.text()
                    except Exception:
                        body = None

                debug_info["endpoints"][endpoint] = {
                    "status": status,
                    "ok": status < 300,
                    "body": body
                }
            except Exception as e:
                debug_info["endpoints"][endpoint] = {
                    "status": 0,
                    "ok": False,
                    "error": str(e)
                }

    return debug_info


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
async def start_exposure(duration: float, light_frame: bool = True, host: Optional[str] = None, port: Optional[int] = None) -> dict:
    """Start a camera exposure"""
    try:
        logger.info(f"API start_exposure called with duration={duration}, light_frame={light_frame} (type={type(light_frame)}) host={host} port={port}")
        base_url = None
        if host and port:
            base_url = f"http://{host}:{port}"
        exposure_id = await camera_service.start_exposure(duration, light_frame, base_url=base_url)
        return {
            "exposure_id": exposure_id,
            "duration": duration,
            "light_frame": light_frame
        }
    except Exception as e:
        logger.error(f"Failed to start exposure: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/camera/exposure-status")
async def get_exposure_status(host: Optional[str] = None, port: Optional[int] = None) -> dict:
    """Get current exposure status"""
    try:
        base_url = None
        if host and port:
            base_url = f"http://{host}:{port}"
        return await camera_service.get_exposure_status(base_url=base_url)
    except Exception as e:
        logger.error(f"Failed to get exposure status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/camera/stop-exposure")
async def stop_exposure(host: Optional[str] = None, port: Optional[int] = None) -> dict:
    """Stop current exposure"""
    try:
        base_url = None
        if host and port:
            base_url = f"http://{host}:{port}"
        await camera_service.stop_exposure(base_url=base_url)
        return {"stopped": True}
    except Exception as e:
        logger.error(f"Failed to stop exposure: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/camera/image")
async def get_last_image(host: Optional[str] = None, port: Optional[int] = None) -> CameraImage:
    """Retrieve the last captured image"""
    try:
        base_url = None
        if host and port:
            base_url = f"http://{host}:{port}"
        image_data = await camera_service.get_last_image(base_url=base_url)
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


@app.get("/api/devices/debug")
async def get_device_debug_info(host: Optional[str] = None, port: Optional[int] = None) -> dict:
    """Get detailed debug information about a device connection.

    If `host` and `port` are provided they are used to probe that device directly
    without relying on the global `device_service` connection. If omitted, the
    global `device_service` state is used when available.
    """
    return await _build_device_debug_info(host=host, port=port)


@app.get("/api/devices/exhaustive-probe")
async def exhaustive_camera_probe(host: str, port: int = 32323, device_number: int = 0) -> dict:
    """Exhaustively probe all possible camera endpoint variants to discover what routes the device supports.
    
    Tests common Alpaca camera actions with various name cases and HTTP methods.
    """
    import aiohttp
    
    base_url = f"http://{host}:{port}"
    
    # Common camera action names to test (lowercase, capitalized, etc.)
    action_variants = [
        # Standard Alpaca
        "capabilities", "Capabilities",
        "percentcomplete", "PercentComplete",
        "imagearray", "ImageArray",
        "imagearrayvariator", "ImageArrayVariator",
        # Exposure-related (many variants)
        "exposurestart", "ExposureStart", "exposureStartNew", "ExposureStartNew",
        "exposurestop", "ExposureStop",
        "exposurenew", "ExposureNew",
        "exposure", "Exposure",
        # Status/control
        "connected", "Connected",
        "gain", "Gain",
        "exposuretime", "ExposureTime",
        # Less common
        "imageready", "ImageReady",
        "lastimage", "LastImage",
        "fastreadout", "FastReadout",
    ]
    
    results = {
        "host": host,
        "port": port,
        "device_number": device_number,
        "base_url": base_url,
        "successful_routes": [],  # Any 200-299 status
        "client_error_routes": [],  # 4xx
        "server_error_routes": [],  # 5xx
        "all_probes": {}
    }
    
    async with aiohttp.ClientSession() as session:
        for action in action_variants:
            path = f"/api/v1/camera/{device_number}/{action}"
            url = f"{base_url}{path}"
            
            for http_method in ["GET", "POST", "PUT"]:
                method_func = getattr(session, http_method.lower())
                probe_key = f"{http_method} {path}"
                
                try:
                    async with method_func(url, timeout=aiohttp.ClientTimeout(total=1)) as resp:
                        status = resp.status
                        try:
                            body = await resp.text()
                        except Exception:
                            body = None
                        
                        probe_result = {
                            "status": status,
                            "method": http_method,
                            "path": path,
                            "ok": status < 300,
                            "body": body[:200] if body else None  # Truncate body for readability
                        }
                        
                        results["all_probes"][probe_key] = probe_result
                        
                        # Categorize
                        if 200 <= status < 300:
                            results["successful_routes"].append(probe_key)
                        elif 400 <= status < 500:
                            results["client_error_routes"].append(probe_key)
                        elif status >= 500:
                            results["server_error_routes"].append(probe_key)
                        
                except asyncio.TimeoutError:
                    results["all_probes"][probe_key] = {"status": 0, "method": http_method, "path": path, "error": "timeout"}
                except Exception as e:
                    results["all_probes"][probe_key] = {"status": 0, "method": http_method, "path": path, "error": str(e)}
    
    return results


@app.get("/api/telescope/position")
async def get_telescope_position(host: str = None, port: int = 32323) -> dict:
    """Return current telescope position (RA/Dec)"""
    try:
        if host:
            base_url = f"http://{host}:{port}"
            pos = await telescope_service.get_position(base_url=base_url)
        else:
            pos = await telescope_service.get_position()
        return {"ra": pos.ra, "dec": pos.dec, "timestamp": pos.timestamp}
    except Exception as e:
        logger.error(f"Failed to get telescope position: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/goto")
async def telescope_goto(ra: float, dec: float, host: str = None, port: int = 32323) -> dict:
    """Slew telescope to RA/Dec"""
    try:
        if host:
            base_url = f"http://{host}:{port}"
            success = await telescope_service.goto_coordinates(ra, dec, base_url=base_url)
        else:
            success = await telescope_service.goto_coordinates(ra, dec)
        return {"slewing": success}
    except Exception as e:
        logger.error(f"Failed to slew telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/telescope/sync")
async def telescope_sync(ra: float, dec: float, host: str = None, port: int = 32323) -> dict:
    """Sync telescope coordinates without moving"""
    try:
        if host:
            base_url = f"http://{host}:{port}"
            success = await telescope_service.sync_coordinates(ra, dec, base_url=base_url)
        else:
            success = await telescope_service.sync_coordinates(ra, dec)
        return {"synced": success}
    except Exception as e:
        logger.error(f"Failed to sync telescope: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/devices/parameter-discovery")
async def parameter_discovery(host: str, port: int = 32323, device_number: int = 0) -> dict:
    """Systematically test parameter encoding formats for startexposure endpoint.
    
    The Seestar driver returns validation errors on the Light/Duration parameters.
    This endpoint tests many encoding variations to find the correct format.
    """
    import aiohttp
    
    base_url = f"http://{host}:{port}"
    results = {
        "host": host,
        "port": port,
        "device_number": device_number,
        "base_url": base_url,
        "successful_formats": [],
        "failed_formats": [],
        "best_guess": None
    }
    
    # Test parameters
    duration = 1.0
    light_frame = True
    
    # Generate test cases with different parameter encodings
    test_cases = [
        # (description, method, endpoint, headers, body_or_params)
        ("Query params: Light=1&Duration=1.0", "POST", "/api/v1/camera/0/startexposure", 
         {}, {"Light": "1", "Duration": "1.0"}),
        ("Query params: Light=true&Duration=1.0", "POST", "/api/v1/camera/0/startexposure",
         {}, {"Light": "true", "Duration": "1.0"}),
        ("Query params: Light=True&Duration=1.0", "POST", "/api/v1/camera/0/startexposure",
         {}, {"Light": "True", "Duration": "1.0"}),
         
        ("JSON: {Light: 1, Duration: 1.0}", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, {"Light": 1, "Duration": 1.0}),
        ("JSON: {Light: true, Duration: 1.0}", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, {"Light": True, "Duration": 1.0}),
        ("JSON: {Light: '1', Duration: 1.0}", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, {"Light": "1", "Duration": 1.0}),
        ("JSON: {light: 1, duration: 1.0}", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, {"light": 1, "duration": 1.0}),
        
        ("PUT Query: Light=1&Duration=1.0", "PUT", "/api/v1/camera/0/startexposure",
         {}, {"Light": "1", "Duration": "1.0"}),
        ("PUT JSON: {Light: 1, Duration: 1.0}", "PUT", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, {"Light": 1, "Duration": 1.0}),
         
        # Try Alpaca property names (ClientID, ClientTransactionID often required)
        ("POST Query with IDs: Light=1&Duration=1.0&ClientID=1&ClientTransactionID=1", "POST", 
         "/api/v1/camera/0/startexposure", {}, 
         {"Light": "1", "Duration": "1.0", "ClientID": "1", "ClientTransactionID": "1"}),
        ("POST JSON with IDs", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/json"}, 
         {"Light": 1, "Duration": 1.0, "ClientID": 1, "ClientTransactionID": 1}),
         
        # Form-encoded
        ("Form-encoded: Light=1&Duration=1.0", "POST", "/api/v1/camera/0/startexposure",
         {"Content-Type": "application/x-www-form-urlencoded"}, 
         "Light=1&Duration=1.0"),
    ]
    
    async with aiohttp.ClientSession() as session:
        for desc, method, endpoint, headers, body_or_params in test_cases:
            try:
                url = f"{base_url}{endpoint}"
                method_func = getattr(session, method.lower())
                timeout = aiohttp.ClientTimeout(total=2)
                
                # Send request based on content type
                if headers.get("Content-Type") == "application/json":
                    async with method_func(url, json=body_or_params, headers=headers, timeout=timeout) as resp:
                        status = resp.status
                        try:
                            body = await resp.text()
                        except:
                            body = None
                elif headers.get("Content-Type") == "application/x-www-form-urlencoded":
                    async with method_func(url, data=body_or_params, headers=headers, timeout=timeout) as resp:
                        status = resp.status
                        try:
                            body = await resp.text()
                        except:
                            body = None
                else:
                    # Use query params
                    async with method_func(url, params=body_or_params, headers=headers, timeout=timeout) as resp:
                        status = resp.status
                        try:
                            body = await resp.text()
                        except:
                            body = None
                
                result = {
                    "description": desc,
                    "method": method,
                    "status": status,
                    "success": 200 <= status < 300,
                    "body_sample": body[:100] if body else None
                }
                
                if result["success"]:
                    results["successful_formats"].append(result)
                else:
                    results["failed_formats"].append(result)
                    
            except Exception as e:
                results["failed_formats"].append({
                    "description": desc,
                    "method": method,
                    "error": str(e)
                })
    
    # Set best guess based on results
    if results["successful_formats"]:
        results["best_guess"] = results["successful_formats"][0]["description"]
    else:
        # If nothing works, provide a reasonable default
        results["best_guess"] = "Query params: Light=1&Duration=1.0 with POST (most likely)"
        results["recommendation"] = (
            "No successful format found. Ensure the camera is in a state where it can "
            "accept exposure commands. The device may require 'connected' to be True first."
        )
    
    return results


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
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        server_header=False
    )
