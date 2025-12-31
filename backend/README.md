# SeeStar S50 Web Application

A full-stack Python web application for controlling the ZWO SeeStar S50 telescope via ASCOM Alpaca protocol.

## Overview

This application provides a modern web interface for telescope control with:
- **Backend**: FastAPI REST API with asynchronous ASCOM Alpaca communication
- **Frontend**: React web interface with responsive design
- **Shared Libraries**: Image processing and astronomical coordinate utilities

## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 14+
- ZWO SeeStar S50 telescope
- ASCOM Alpaca compatible equipment

### Installation

Linux/macOS:
```bash
chmod +x setup.sh
./setup.sh
```

Windows:
```cmd
setup.bat
```

Manual setup:
```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### Running

**Terminal 1 - Backend:**
```bash
cd backend
python main.py
# API available at http://localhost:8000
# Documentation at http://localhost:8000/api/docs
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
# UI available at http://localhost:3000
```

## Architecture

### Backend (`/backend`)
FastAPI application providing RESTful API endpoints for:
- Device discovery and connection management
- Camera control (exposure, gain, image capture)
- Telescope movement and tracking
- Health monitoring

**Services:**
- `device_service.py` - Device discovery and connection
- `camera_service.py` - Camera operations
- `telescope_service.py` - Telescope control

### Frontend (`/frontend`)
React application with pages for:
- Device connection management
- Camera control with live preview
- Telescope position and movement
- Real-time status monitoring

**Components:**
- `Navigation.js` - Header with status indicator
- `DeviceConnection.js` - Connect to telescope
- `CameraControl.js` - Exposure and image controls
- `TelescopeControl.js` - Position and movement

### Shared Libraries (`/libs`)
Python utilities for image and coordinate processing:
- `image_processor.py` - Debayering, normalization, equalization
- `coordinate_utils.py` - Astronomical coordinate conversions

## API Endpoints

### Health
- `GET /api/health` - Server status

### Device Management
- `GET /api/devices/discover` - Discover Alpaca devices
- `POST /api/devices/connect` - Connect to device
- `POST /api/devices/disconnect` - Disconnect
- `GET /api/devices/status` - Connection status

### Camera
- `GET /api/camera/capabilities` - Camera specs
- `POST /api/camera/expose` - Start exposure
- `GET /api/camera/exposure-status` - Exposure progress
- `POST /api/camera/stop-exposure` - Stop exposure
- `GET /api/camera/image` - Get captured image
- `POST /api/camera/gain` - Set gain
- `POST /api/camera/exposure-time` - Set exposure time

### Telescope
- `GET /api/telescope/position` - Get RA/Dec
- `POST /api/telescope/goto` - Slew to coordinates
- `POST /api/telescope/sync` - Sync position
- `POST /api/telescope/park` - Park
- `POST /api/telescope/unpark` - Unpark
- `GET /api/telescope/tracking` - Tracking status
- `POST /api/telescope/tracking` - Enable/disable tracking
- `POST /api/telescope/slew-rate` - Set slew rate

## Configuration

Backend environment variables (`.env`):
```
DEBUG=False
LOG_LEVEL=INFO
ALPACA_HOST=localhost
ALPACA_PORT=11111
HOST=0.0.0.0
PORT=8000
CORS_ORIGINS=http://localhost:3000
```

Frontend configuration:
- `REACT_APP_API_URL` - Backend API URL (default: http://localhost:8000)

## Development

### Backend Development
```bash
cd backend
pip install -r requirements.txt
DEBUG=True python main.py
```

### Frontend Development
```bash
cd frontend
npm install
npm start
```

### Building for Production

Backend:
```bash
cd backend
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
```

Frontend:
```bash
cd frontend
npm run build
```

## Technology Stack

**Backend:**
- FastAPI - Modern async web framework
- Uvicorn - ASGI application server
- Pydantic - Data validation
- aiohttp - Async HTTP client

**Frontend:**
- React 18 - UI framework
- React Router 6 - Navigation
- Axios - HTTP client
- Lucide React - Icons
- CSS3 - Styling

**Shared:**
- Python 3.8+ - Programming language

## Testing

Run backend tests:
```bash
cd backend
pytest
```

Run frontend tests:
```bash
cd frontend
npm test
```

## Troubleshooting

### Cannot connect to device
1. Verify device IP address and port are correct
2. Ensure device has Alpaca protocol enabled
3. Check firewall settings
4. Verify network connectivity to device

### Image capture fails
1. Verify camera is connected to telescope
2. Check exposure time settings (should be > 0ms)
3. Ensure device has sufficient storage space
4. Check camera permissions in ASCOM

### API connection issues
1. Verify backend is running on port 8000
2. Check CORS settings in backend config
3. Verify frontend REACT_APP_API_URL environment variable
4. Check network connectivity between frontend and backend

## License

This is a demonstration application for educational and personal use.

## References

- [ASCOM Alpaca Protocol](https://www.ascom-standards.org/Standards/AlpacaAPI.html)
- [ZWO SeeStar S50](https://www.zwoast.com/product/seestar-s50/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
