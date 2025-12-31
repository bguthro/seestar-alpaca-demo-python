# SeeStar S50 Web Application - Deployment Guide

## Overview

This guide covers deploying the SeeStar S50 Python web application to various environments.

## Prerequisites

- Python 3.8+ (backend)
- Node.js 14+ (frontend)
- ZWO SeeStar S50 telescope with Alpaca support
- Network connectivity to the telescope device

## Development Environment

### Quick Setup

**Linux/macOS:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```cmd
setup.bat
```

### Manual Setup

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

pip install -r requirements.txt
python main.py
```

**Frontend:**
```bash
cd frontend
npm install
npm start
```

## Production Deployment

### Backend Deployment

#### Option 1: Docker

Create `Dockerfile` in the backend directory:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t seestar-backend .
docker run -p 8000:8000 \
  -e ALPACA_HOST=telescope.local \
  -e ALPACA_PORT=11111 \
  seestar-backend
```

#### Option 2: Gunicorn (ASGI)

```bash
pip install gunicorn

gunicorn -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile - \
  main:app
```

#### Option 3: Systemd Service

Create `/etc/systemd/system/seestar-backend.service`:

```ini
[Unit]
Description=SeeStar S50 Backend API
After=network.target

[Service]
Type=simple
User=seestar
WorkingDirectory=/opt/seestar/backend
Environment="PATH=/opt/seestar/backend/venv/bin"
ExecStart=/opt/seestar/backend/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable seestar-backend
sudo systemctl start seestar-backend
sudo systemctl status seestar-backend
```

### Frontend Deployment

#### Build Production Bundle

```bash
cd frontend
npm run build
```

This creates an optimized `build/` directory.

#### Option 1: Static Hosting (AWS S3, Netlify, Vercel)

```bash
npm run build
# Deploy the contents of build/ directory
```

#### Option 2: Serve with Backend

Copy frontend build to backend's static directory:

```bash
cp -r frontend/build backend/static
```

Add to `main.py`:

```python
from fastapi.staticfiles import StaticFiles

# Serve frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")
```

#### Option 3: Nginx Reverse Proxy

```nginx
upstream backend {
    server localhost:8000;
}

server {
    listen 80;
    server_name telescope.example.com;

    # Frontend
    location / {
        root /var/www/seestar-frontend;
        try_files $uri $uri/ /index.html;
    }

    # API
    location /api/ {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Environment Configuration

### Backend (.env)

```bash
# Server
DEBUG=False
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=8000

# Alpaca Device
ALPACA_HOST=telescope.local
ALPACA_PORT=11111

# CORS
CORS_ORIGINS=https://telescope.example.com,https://app.example.com
```

### Frontend (.env.production)

```bash
REACT_APP_API_URL=https://api.telescope.example.com
```

## Docker Compose Setup

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
    ports:
      - "8000:8000"
    environment:
      DEBUG: "False"
      ALPACA_HOST: telescope
      ALPACA_PORT: 11111
    depends_on:
      - telescope

  frontend:
    build:
      context: ./frontend
    ports:
      - "3000:80"
    environment:
      REACT_APP_API_URL: http://backend:8000
    depends_on:
      - backend

  telescope:
    image: zwo/alpaca-simulator  # If using simulator
    ports:
      - "11111:11111"
```

Run:
```bash
docker-compose up
```

## SSL/TLS Configuration

### Let's Encrypt with Certbot

```bash
sudo certbot certonly --standalone -d telescope.example.com

# Configure Nginx to use certificates
sudo certbot install --nginx --cert-name telescope.example.com
```

### Self-Signed Certificate

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes
```

### Update Nginx

```nginx
server {
    listen 443 ssl;
    server_name telescope.example.com;

    ssl_certificate /etc/letsencrypt/live/telescope.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/telescope.example.com/privkey.pem;

    # ... rest of config
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name telescope.example.com;
    return 301 https://$server_name$request_uri;
}
```

## Load Balancing

For multiple telescopes or high availability:

```yaml
services:
  backend-1:
    build: ./backend
    ports:
      - "8001:8000"
    environment:
      ALPACA_HOST: telescope1

  backend-2:
    build: ./backend
    ports:
      - "8002:8000"
    environment:
      ALPACA_HOST: telescope2

  nginx:
    image: nginx:latest
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - backend-1
      - backend-2
```

## Monitoring & Logging

### Backend Logging

```python
# Configure in main.py
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('seestar.log'),
        logging.StreamHandler()
    ]
)
```

### Health Checks

Monitor backend health:

```bash
curl http://localhost:8000/api/health
```

### Log Rotation

Configure logrotate:

```bash
# /etc/logrotate.d/seestar
/opt/seestar/backend/seestar.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0640 seestar seestar
}
```

## Backup & Recovery

### Database Backups (if implemented)

```bash
# Daily backup
0 2 * * * /usr/local/bin/backup-seestar.sh
```

### Configuration Backups

```bash
cp -r /opt/seestar /backup/seestar-$(date +%Y%m%d)
```

## Troubleshooting Deployment

### Backend Won't Start

```bash
# Check Python version
python --version

# Check dependencies
pip list

# Run with verbose logging
LOG_LEVEL=DEBUG python main.py
```

### Can't Connect to Device

```bash
# Test network connectivity
ping telescope.local

# Test Alpaca endpoint
curl http://telescope.local:11111/management/v1/configureddevices

# Check firewall
sudo ufw allow 11111
```

### Frontend Shows Blank Page

1. Check browser console for errors (F12)
2. Verify API URL in environment variables
3. Check CORS settings in backend
4. Verify backend is running and accessible

### Port Already in Use

```bash
# Find process using port
lsof -i :8000    # Backend
lsof -i :3000    # Frontend

# Kill process
kill -9 <PID>
```

## Performance Optimization

### Backend

```python
# Use connection pooling
from aiohttp import TCPConnector, ClientSession

connector = TCPConnector(limit=100)
session = ClientSession(connector=connector)

# Add caching
from functools import lru_cache

@lru_cache(maxsize=128)
async def get_capabilities():
    ...
```

### Frontend

```bash
# Enable code splitting
npm run build

# Use service workers for offline support
# Create public/service-worker.js
```

## Security Considerations

1. **API Authentication** - Add if needed:
   ```python
   from fastapi.security import HTTPBearer
   security = HTTPBearer()
   
   @app.get("/api/data")
   async def get_data(credentials: HTTPAuthCredentials = Depends(security)):
       ...
   ```

2. **Rate Limiting**:
   ```bash
   pip install slowapi
   ```

3. **Input Validation** - Already implemented with Pydantic

4. **HTTPS/TLS** - Configure as shown above

5. **CORS Whitelist** - Restrict to known origins

## Maintenance Tasks

### Regular Updates

```bash
# Backend dependencies
cd backend
pip install --upgrade -r requirements.txt

# Frontend dependencies
cd frontend
npm update
```

### Version Control

```bash
git tag v1.0.0
git push origin v1.0.0
```

### Documentation Updates

Keep deployment documentation in sync with changes.

## Support & Help

For deployment issues:

1. Check the main README.md
2. Review logs: `journalctl -u seestar-backend -f`
3. Verify network connectivity to telescope
4. Check firewall rules
5. Consult ASCOM Alpaca documentation

## Next Steps

After deployment:

1. [ ] Configure automated backups
2. [ ] Set up monitoring and alerts
3. [ ] Test failover/recovery procedures
4. [ ] Document local configuration
5. [ ] Create runbook for operations team
6. [ ] Schedule regular security updates

---

**Deployment Guide Version**: 1.0
**Last Updated**: 2025-12-31
