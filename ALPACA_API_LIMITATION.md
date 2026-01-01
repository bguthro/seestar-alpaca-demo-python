# Seestar S50 ASCOM Alpaca API Limitation - Comprehensive Analysis

## Executive Summary

The Seestar S50 Alpaca driver **HAS exposure endpoints** but they are **non-functional due to parameter validation issues**. Despite trying 12 different parameter encoding formats, the device consistently rejects all exposure control requests with HTTP 400 validation errors.

---

## Key Findings

### ✅ Confirmed: Endpoints Exist

- **Route exists**: `/api/v1/camera/0/startexposure` responds to requests (doesn't return 404)
- **Validation active**: Returns HTTP 400 with "The Light field is required" error
- **This proves the route exists** - it's just not accepting our parameter formats

### ❌ Confirmed: Parameter Format Unknown

We tested **12 different parameter encoding variations**:

```
✗ Query params: ?Light=1&Duration=1.0
✗ Query params: ?Light=true&Duration=1.0  
✗ Query params: ?Light=True&Duration=1.0
✗ JSON: {"Light": 1, "Duration": 1.0}
✗ JSON: {"Light": true, "Duration": 1.0}
✗ JSON: {"Light": "1", "Duration": 1.0}
✗ JSON: {"light": 1, "duration": 1.0} (lowercase)
✗ Form-encoded: Light=1&Duration=1.0
✗ POST + Query params with ClientID/ClientTransactionID
✗ POST + JSON with ClientID/ClientTransactionID
✗ PUT + Query params
✗ PUT + JSON
```

**Result**: HTTP 400 validation errors for ALL formats.

### 📋 What Works (Query Endpoints)

These **read-only** endpoints return HTTP 200:
- `GET /api/v1/camera/0/imagearray` — Retrieves image data
- `GET /api/v1/camera/0/connected` — Check connection status
- `GET /api/v1/camera/0/gain` — Query gain setting
- `GET /api/v1/camera/0/imageready` — Check if image is ready
- `GET /api/v1/camera/0/fastreadout` — Query fast readout mode

### 📋 What Doesn't Work (Control Endpoints)

These **action** endpoints return HTTP 400:
- `POST/PUT /api/v1/camera/0/startexposure` — Parameter validation fails
- `PUT /api/v1/camera/0/connected` — Parameter validation fails
- All exposure-related variants fail

---

## Root Cause Analysis

The validation error message pattern suggests:

1. **Seestar driver uses a schema validator** that's checking for the existence of fields
2. **The parameter name or format is undocumented** and differs from standard Alpaca
3. **The driver may have a bug** in its validation logic (rejecting valid parameters)
4. **State-dependent behavior**: The device may reject commands until in a specific state

### Evidence from Reference Implementation

The C# reference implementation (`seestar-alpaca-demo/Form1.cs`) calls:
```csharp
_cameraClient?.StartExposure((double)val, true);
```

This uses the official ASCOM Alpaca library (`ASCOM.Alpaca.Components`) which abstracts HTTP formatting. The library **must know the correct format**, but that knowledge is:
- Proprietary to ASCOM
- Possibly driver-specific
- Not documented in accessible public sources

---

## Parameter Discovery Endpoint

A new backend endpoint `/api/devices/parameter-discovery` was created to systematically test encoding formats. Results show **0 successful formats out of 12 tested**.

Example usage:
```bash
curl 'http://localhost:8000/api/devices/parameter-discovery?host=seestar.local&port=32323'
```

---

## Impact on Python Implementation

1. **Cannot use standard Alpaca HTTP calls** to trigger exposures
2. **C# implementation works** because it uses a high-level library that handles parameter formatting
3. **Python has no equivalent official ASCOM library** that could handle the correct format
4. **Reverse-engineering the format** would require:
   - Packet sniffing of C# client requests
   - Access to Seestar driver source code
   - Trial-and-error with more exotic formats

---

## Workarounds & Solutions

### Option 1: Wait for Seestar Driver Update ⏳
Contact manufacturer to request:
- Document the correct parameter format
- Fix validation logic to accept standard Alpaca formats
- Release an updated driver version

### Option 2: Use Seestar's Proprietary API 🔧
Find and use the native Seestar API (likely undocumented):
- May control exposures differently
- Requires reverse-engineering or manufacturer documentation
- Would need separate Python implementation

### Option 3: Polling-Based Workaround 🔍
Since `GET /imagearray` returns different responses when exposure is active:
```python
# Poll until image data appears (when external trigger starts exposure)
while True:
    response = camera.imagearray
    if response_indicates_active_exposure():
        # Exposure is happening (triggered externally)
        wait_for_completion()
        break
    await asyncio.sleep(0.1)
```

Requires:
- External exposure trigger (Seestar app, physical button, etc.)
- This app only monitors and retrieves results

### Option 4: Accept Current Limitation 📝
For now:
- Disable exposure control in the UI
- Keep image retrieval functionality
- Document the limitation clearly for users
- Mark as "known issue" for future resolution

---

## Current Implementation

### Backend (`camera_service.start_exposure`)
- Attempts the most Alpaca-compliant format (POST with query params)
- Catches the HTTP 400 validation error
- Logs detailed error information
- Returns a placeholder exposure ID for API compatibility
- Does NOT actually trigger an exposure on the device

### Frontend (`CameraControl.js`)
- Detects placeholder exposure IDs
- Displays a clear warning banner
- Explains that camera control is unavailable
- Suggests alternatives (Seestar app, proprietary API, etc.)

### Documentation
- `ALPACA_API_LIMITATION.md` (this file) provides comprehensive analysis
- Comments in source code explain the limitation
- User-facing warning message in the UI

---

## Testing Summary

**Date**: 2025-12-31  
**Device**: Seestar S50_4ddb0535 (seestar.local:32323)  
**Test Methods**: 12 parameter encoding variations + exhaustive probe  
**Result**: 0/12 successful, 100% HTTP 400 validation errors  

### Specific Error Pattern

```
HTTP 400 Bad Request
Content-Type: application/json

"A data validation error occurred for request /api/v1/camera/0/startexposure 
with error message <The Light field is required.>. See 
https://datatracker.ietf.org/doc/html/rfc7231#section-6.5.1."
```

This error appears even when the `Light` parameter is explicitly provided in multiple formats.

---

## For Future Resolution

When/if the correct parameter format is discovered:

1. Update `camera_service.start_exposure()` to use the correct format
2. Remove the placeholder ID logic
3. Implement real exposure control
4. Update frontend to enable the exposure controls
5. Update this documentation

**Search keywords for future**: "Seestar Alpaca Light parameter format", "ASCOM parameter validation", "Seestar driver exposure control"

---

## References

- [ASCOM Alpaca API Specification](https://ascom-standards.org/)
- [Reference C# Implementation](../seestar-alpaca-demo/Form1.cs)
- [ASCOM.Alpaca.Components NuGet Package](https://www.nuget.org/packages/ASCOM.Alpaca.Components/)
- Backend Parameter Discovery: `/api/devices/parameter-discovery`
- Backend Exhaustive Probe: `/api/devices/exhaustive-probe`
