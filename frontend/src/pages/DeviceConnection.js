import React, { useState } from 'react';
import { AlertCircle, CheckCircle, Loader } from 'lucide-react';
import '../styles/DeviceConnection.css';

function DeviceConnection({ onConnected, apiBaseUrl }) {
  const [host, setHost] = useState('seestar.local');
  const [port, setPort] = useState('32323');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const [devices, setDevices] = useState([]);
  const [debugInfo, setDebugInfo] = useState(null);
  const [showDebug, setShowDebug] = useState(false);

  const handleDiscover = async () => {
    if (!host) {
      setStatus({ type: 'error', message: 'Please enter a host address' });
      return;
    }

    setLoading(true);
    setStatus(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/devices/discover?host=${host}`);
      const data = await response.json();
      setDevices(data);
      if (data.length > 0) {
        setStatus({ type: 'success', message: `Found ${data.length} device(s)` });
      } else {
        setStatus({ type: 'warning', message: 'No devices found' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: `Discovery failed: ${error.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async () => {
    if (!host) {
      setStatus({ type: 'error', message: 'Please enter a host address' });
      return;
    }

    setLoading(true);
    setStatus(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/devices/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ host, port: parseInt(port) })
      });
      // consume response body (not used) to complete request
      await response.json();
      
      // Fetch debug info to get actual connection status
      const debugResponse = await fetch(`${apiBaseUrl}/api/devices/debug`);
      const debugData = await debugResponse.json();
      
      if (debugData.connected) {
        setStatus({ type: 'success', message: `Connected to ${host}:${port}` });
        setDebugInfo(debugData);
        setShowDebug(true);
        onConnected();
      } else {
        setStatus({ type: 'error', message: 'Connection failed - device not responding' });
        setDebugInfo(debugData);
        setShowDebug(true);
      }
    } catch (error) {
      setStatus({ type: 'error', message: `Connection failed: ${error.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleShowDebug = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/devices/debug`);
      const data = await response.json();
      setDebugInfo(data);
      setShowDebug(true);
    } catch (error) {
      setDebugInfo({ error: error.message });
      setShowDebug(true);
    }
  };

  return (
    <div className="device-connection">
      <div className="connection-card">
        <h1>Device Connection</h1>
        
        <div className="input-group">
          <label>Host Address</label>
          <input
            type="text"
            placeholder="e.g., 192.168.1.100"
            value={host}
            onChange={(e) => setHost(e.target.value)}
            disabled={loading}
          />
        </div>

        <div className="input-group">
          <label>Port</label>
          <input
            type="number"
            value={port}
            onChange={(e) => setPort(e.target.value)}
            disabled={loading}
            min="1"
            max="65535"
          />
        </div>

        <div className="button-group">
          <button
            onClick={handleDiscover}
            disabled={loading || !host}
            className="btn btn-secondary"
          >
            {loading ? <Loader className="spinner" /> : 'Discover'}
          </button>
          <button
            onClick={handleConnect}
            disabled={loading || !host}
            className="btn btn-primary"
          >
            {loading ? <Loader className="spinner" /> : 'Connect'}
          </button>
          <button
            onClick={handleShowDebug}
            disabled={loading}
            className="btn btn-secondary"
          >
            Debug
          </button>
        </div>

        {status && (
          <div className={`status-message status-${status.type}`}>
            {status.type === 'success' && <CheckCircle size={20} />}
            {status.type === 'error' && <AlertCircle size={20} />}
            {status.type === 'warning' && <AlertCircle size={20} />}
            {status.message}
          </div>
        )}

        {showDebug && debugInfo && (
          <div className="debug-panel">
            <div className="debug-content">
              <h3>Connection Debug Info</h3>
              {debugInfo.error ? (
                <div className="debug-item">Error: {debugInfo.error}</div>
              ) : (
                <>
                  <div className="debug-item">
                    <strong>Connected:</strong> {debugInfo.connected ? '✓ Yes' : '✗ No'}
                  </div>
                  <div className="debug-item">
                    <strong>Host:</strong> {debugInfo.host}
                  </div>
                  <div className="debug-item">
                    <strong>Port:</strong> {debugInfo.port}
                  </div>
                  <div className="debug-item">
                    <strong>Base URL:</strong> {debugInfo.base_url}
                  </div>
                  {debugInfo.target_probe && (
                    <div className="debug-item">
                      <strong>Probe Target:</strong> {debugInfo.target_probe.host}:{debugInfo.target_probe.port}
                    </div>
                  )}
                  {typeof debugInfo.camera_device_number === 'number' && (
                    <div className="debug-item">
                      <strong>Camera Device #:</strong> {debugInfo.camera_device_number}
                    </div>
                  )}
                  {typeof debugInfo.client_id === 'number' && (
                    <div className="debug-item">
                      <strong>Client ID:</strong> {debugInfo.client_id}
                    </div>
                  )}
                  {debugInfo.configured_devices && (
                    <div className="debug-section">
                      <strong>Configured Devices:</strong>
                      <pre className="debug-json">
                        {JSON.stringify(debugInfo.configured_devices, null, 2)}
                      </pre>
                    </div>
                  )}
                  {debugInfo.camera_probe && (
                    <div className="debug-section">
                      <strong>Camera Device Probe:</strong>
                      {debugInfo.camera_probe.map((probe) => (
                        <div key={probe.device_number} className="endpoint-item">
                          <span className={`endpoint-status ${probe.status < 300 ? 'success' : 'failed'}`}>
                            {probe.status < 300 ? '✓' : '✗'} {probe.status}
                          </span>
                          <span>camera/{probe.device_number}/connected</span>
                        </div>
                      ))}
                    </div>
                  )}
                  {debugInfo.camera_connect_probe && (
                    <div className="debug-section">
                      <strong>Camera Connect Probe:</strong>
                      {debugInfo.camera_connect_probe.map((probe) => (
                        <div key={probe.device_number} className="endpoint-item">
                          <span className={`endpoint-status ${probe.status < 300 ? 'success' : 'failed'}`}>
                            {probe.status < 300 ? '✓' : '✗'} {probe.status}
                          </span>
                          <span>camera/{probe.device_number}/connected (PUT)</span>
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="debug-section">
                    <strong>Endpoint Tests:</strong>
                    {debugInfo.endpoints && Object.entries(debugInfo.endpoints).map(([endpoint, status]) => (
                      <div key={endpoint} className="endpoint-item">
                        <span className={`endpoint-status ${status.status < 300 ? 'success' : 'failed'}`}>
                          {status.status < 300 ? '✓' : '✗'} {status.status}
                        </span>
                        <span>{endpoint}</span>
                        {status.body && (
                          <span className="endpoint-body">{status.body}</span>
                        )}
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        {devices.length > 0 && (
          <div className="devices-list">
            <h2>Discovered Devices</h2>
            {devices.map((device, index) => (
              <div key={index} className="device-item">
                <div className="device-info">
                  <strong>{device.device_type}</strong>
                  <span className="device-number">#{device.device_number}</span>
                </div>
                <span className="device-host">{device.host}:{device.port}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default DeviceConnection;
