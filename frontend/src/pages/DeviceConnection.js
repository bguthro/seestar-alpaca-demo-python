import React, { useState } from 'react';
import { AlertCircle, CheckCircle, Loader } from 'lucide-react';
import '../styles/DeviceConnection.css';

function DeviceConnection({ onConnected, apiBaseUrl }) {
  const [host, setHost] = useState('');
  const [port, setPort] = useState('11111');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const [devices, setDevices] = useState([]);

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
      const data = await response.json();
      if (data.connected) {
        setStatus({ type: 'success', message: `Connected to ${host}:${port}` });
        onConnected();
      } else {
        setStatus({ type: 'error', message: 'Failed to connect' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: `Connection failed: ${error.message}` });
    } finally {
      setLoading(false);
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
        </div>

        {status && (
          <div className={`status-message status-${status.type}`}>
            {status.type === 'success' && <CheckCircle size={20} />}
            {status.type === 'error' && <AlertCircle size={20} />}
            {status.type === 'warning' && <AlertCircle size={20} />}
            {status.message}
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
