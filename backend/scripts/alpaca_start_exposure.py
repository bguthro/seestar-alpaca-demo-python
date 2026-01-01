#!/usr/bin/env python3
import sys, traceback
# Add packaged site-packages from venv to path
sys.path.insert(0, 'backend/venv.bak/lib64/python3.13/site-packages')
try:
    from alpaca.camera import Camera
    from alpaca.exceptions import AlpacaRequestException
except Exception as e:
    print('Import error:', e)
    raise

addr = 'seestar.local:32323'
try:
    # Camera signature: Camera(address: str, device_number: int, protocol: str='http')
    cam = Camera('seestar.local:32323', 0, 'http')
    print('Base URL:', cam.base_url)
    # Try Connect first
    try:
        cam._put('connected', Connected=True)
        print('Connected via alpaca client')
    except Exception as e:
        print('Connect via alpaca client failed:', e)
    # Try StartExposure
    try:
        cam.StartExposure(1.0, True)
        print('StartExposure call returned (no exception)')
    except Exception as e:
        print('StartExposure raised:', type(e), e)
        traceback.print_exc()

except Exception as e:
    print('Unexpected error:', e)
    traceback.print_exc()
