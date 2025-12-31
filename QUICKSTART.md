# Quick Start Guide - SeeStar S50 Web Application

## 30-Second Setup

### Linux/macOS
```bash
chmod +x setup.sh && ./setup.sh
```

### Windows
```cmd
setup.bat
```

## Running the Application (3 steps)

### Step 1: Start Backend (Terminal 1)
```bash
cd backend
python main.py
```
✅ Backend runs on http://localhost:8000

### Step 2: Start Frontend (Terminal 2)
```bash
cd frontend
npm start
```
✅ Frontend runs on http://localhost:3000

### Step 3: Open Web Browser
Visit **http://localhost:3000**

## First Time Usage

### 1. Connect to Device
- Enter telescope IP address (e.g., `192.168.1.100`)
- Click "Discover" to find devices
- Click "Connect"

### 2. Control Camera
- Go to Camera tab
- Set exposure time (try 1000ms)
- Click "Start Exposure"
- Wait for image capture
- View preview

### 3. Control Telescope
- Go to Telescope tab
- Monitor live position
- Enter target RA/Dec coordinates
- Click "Go To" to slew
- Use Park/Unpark as needed

## API Documentation

Visit: http://localhost:8000/api/docs

Interactive API documentation with try-it-out feature.

## Troubleshooting

### Backend won't start
```bash
cd backend
pip install -r requirements.txt  # Reinstall deps
python main.py
```

### Frontend won't start
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm start
```

### Can't find telescope
1. Verify telescope IP address
2. Check network connectivity: `ping telescope.local`
3. Verify Alpaca protocol is enabled on telescope
4. Check firewall rules for port 11111

### Empty web page
- Open browser console (F12)
- Check for error messages
- Verify backend is running on port 8000
- Check CORS settings

## Configuration

### Backend (.env)
Create `backend/.env` from `.env.example`:
```bash
cp backend/.env.example backend/.env
```

Edit variables:
- `ALPACA_HOST` - Telescope IP
- `ALPACA_PORT` - Alpaca port (usually 11111)
- `DEBUG` - False for production

### Frontend (environment)
```bash
REACT_APP_API_URL=http://localhost:8000 npm start
```

## Useful Commands

### Backend
```bash
# Development with auto-reload
DEBUG=True python main.py

# Check API documentation
curl http://localhost:8000/api/docs

# Health check
curl http://localhost:8000/api/health
```

### Frontend
```bash
# Production build
npm run build

# Run tests
npm test

# Build for specific API URL
REACT_APP_API_URL=https://api.example.com npm run build
```

## Key Features

### Device Management
- Automatic device discovery on network
- One-click connect/disconnect
- Real-time connection status

### Camera Control
- Start/stop exposures
- Adjust gain and exposure time
- Image preview after capture
- Live progress tracking

### Telescope Control
- Real-time position display
- GoTo to specific coordinates
- Sync position without moving
- Park/unpark functionality
- Enable/disable tracking
- Adjust slew rate

## Mobile Access

Access from phone/tablet on same network:

1. Find your computer IP:
   - Linux/macOS: `ifconfig | grep inet`
   - Windows: `ipconfig`

2. Access web UI from mobile browser:
   - http://YOUR_COMPUTER_IP:3000

## Deployment

For production deployment, see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

## Documentation

- [README.md](README.md) - Full project documentation
- [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) - Architecture overview
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Production deployment
- [API Docs](http://localhost:8000/api/docs) - Interactive API reference

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Port 8000 in use | `lsof -i :8000` then kill process |
| Port 3000 in use | `lsof -i :3000` then kill process |
| Can't connect to device | Check telescope IP, verify Alpaca enabled |
| Blank web page | Check browser console (F12), check CORS |
| Image not loading | Verify camera is connected, check exposure settings |
| Telescope not responding | Verify device is connected, check network |

## Next Steps

1. ✅ Backend and frontend running
2. ✅ Connected to telescope device
3. ✅ Captured first image
4. Go to [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for production setup
5. Configure automatic backups
6. Set up monitoring

## Support

For detailed help:
- Check [README.md](README.md)
- Review API docs at http://localhost:8000/api/docs
- Check application logs for error messages
- See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for troubleshooting

---

**Happy observing!** 🔭
