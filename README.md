# SeeStar S50 Web Control Application

A Python web-based application for controlling a ZWO SeeStar S50 telescope via ASCOM Alpaca protocol.

## Project Structure

```
web-impl/
├── backend/              # FastAPI REST backend
│   ├── main.py          # FastAPI application and routes
│   ├── services/        # Device control services
│   │   ├── device_service.py      # Device discovery and connection
│   │   ├── camera_service.py      # Camera control
│   │   └── telescope_service.py   # Telescope control
│   └── requirements.txt  # Python dependencies
├── frontend/            # React web interface
│   ├── public/          # Static files
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── pages/       # Page components
│   │   ├── styles/      # CSS styling
│   │   └── App.js       # Main app component
│   └── package.json     # Node dependencies
└── libs/                # Shared utility libraries
    ├── image_processor.py    # Image processing utilities
    └── coordinate_utils.py   # Astronomical coordinate utilities
```

## Features

### Device Connection
- Automatic discovery of ASCOM Alpaca devices on the network
- Connect/disconnect from telescope devices
- Real-time connection status monitoring

### Camera Control
- Start/stop exposures
- Adjust gain and exposure time
- Live progress tracking during exposure
- Image capture and preview
- Camera capability information

### Telescope Control
- Real-time position tracking (RA/Dec)
- GoTo commands to specific coordinates
- Sync telescope position without moving
- Park/unpark functionality
- Enable/disable tracking
- Slew rate adjustment

## Backend API

The FastAPI backend provides RESTful endpoints for all telescope operations:

### Health Check
- `GET /api/health` - Server health status

### Device Management
- `GET /api/devices/discover?host={host}` - Discover devices
- `POST /api/devices/connect` - Connect to device
- `POST /api/devices/disconnect` - Disconnect from device
- `GET /api/devices/status` - Get connection status

### Camera Control
- `GET /api/camera/capabilities` - Get camera specs
- `POST /api/camera/expose` - Start exposure
- `GET /api/camera/exposure-status` - Check exposure progress
- `POST /api/camera/stop-exposure` - Stop exposure
- `GET /api/camera/image` - Get last captured image
- `POST /api/camera/gain` - Set camera gain
- `POST /api/camera/exposure-time` - Set exposure time

### Telescope Control
- `GET /api/telescope/position` - Get current RA/Dec
- `POST /api/telescope/goto` - Slew to coordinates
- `POST /api/telescope/sync` - Sync without moving
- `POST /api/telescope/park` - Park telescope
- `POST /api/telescope/unpark` - Unpark telescope
- `GET /api/telescope/tracking` - Get tracking status
- `POST /api/telescope/tracking` - Enable/disable tracking
- `POST /api/telescope/slew-rate` - Set slew rate

## Frontend

React-based web interface with:
- Responsive design for desktop and mobile
- Real-time status updates
- Intuitive controls for all telescope functions
- Live image preview after captures
- Connection management UI

## Installation

### Backend
```bash
cd backend
pip install -r requirements.txt
```

### Frontend
```bash
cd frontend
npm install
```

## Running the Application

### Backend
```bash
cd backend
python main.py
```
The API will be available at `http://localhost:8000`

### Frontend
```bash
cd frontend
npm start
```
The UI will be available at `http://localhost:3000`

## Configuration

### Environment Variables

Backend:
- `ALPACA_HOST` - Target Alpaca device host (default: localhost)
- `ALPACA_PORT` - Target Alpaca device port (default: 11111)

Frontend:
- `REACT_APP_API_URL` - Backend API URL (default: http://localhost:8000)

## Shared Libraries

### `image_processor.py`
Image processing utilities:
- Bayer pattern debayering (RGGB)
- Image normalization
- Histogram equalization

### `coordinate_utils.py`
Astronomical coordinate utilities:
- DMS ↔ Decimal degree conversion
- HMS ↔ Decimal hour conversion
- RA/Dec to Alt/Az conversion
- Angular distance calculation

## Dependencies

**Backend:**
- FastAPI - Web framework
- Uvicorn - ASGI server
- Pydantic - Data validation
- aiohttp - Async HTTP client

**Frontend:**
- React 18 - UI framework
- React Router - Navigation
- Axios - HTTP client
- Lucide React - Icons
- Tailwind CSS - Styling

## License

This is a demonstration application for controlling ZWO SeeStar S50 telescopes.

## References

- [ASCOM Alpaca Protocol](https://www.ascom-standards.org/Standards/AlpacaAPI.html)
- [ZWO SeeStar S50](https://www.zwoast.com/product/seestar-s50/)
- [Python Alpyca Library](https://pypi.org/project/alpyca/)
