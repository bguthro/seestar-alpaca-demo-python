import React, { useState, useEffect, useCallback } from 'react';
import { AlertCircle, CheckCircle, Loader, Navigation, Compass } from 'lucide-react';
import '../styles/TelescopeControl.css';

function TelescopeControl({ apiBaseUrl }) {
  const [ra, setRa] = useState(0);
  const [dec, setDec] = useState(0);
  const [targetRa, setTargetRa] = useState('');
  const [targetDec, setTargetDec] = useState('');
  const [tracking, setTracking] = useState(true);
  const [parked, setParked] = useState(false);
  const [slewRate, setSlewRate] = useState(3);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const [slewing, setSlewing] = useState(false);

  const loadPosition = useCallback(async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/telescope/position`);
      const data = await response.json();
      setRa(parseFloat(data.ra).toFixed(4));
      setDec(parseFloat(data.dec).toFixed(4));
    } catch (error) {
      console.error('Failed to load position:', error);
    }
  }, [apiBaseUrl]);

  const loadTrackingStatus = useCallback(async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/telescope/tracking`);
      const data = await response.json();
      setTracking(data.tracking);
    } catch (error) {
      console.error('Failed to load tracking status:', error);
    }
  }, [apiBaseUrl]);

  useEffect(() => {
    loadPosition();
    loadTrackingStatus();
    const interval = setInterval(() => {
      loadPosition();
    }, 2000);
    return () => clearInterval(interval);
  }, [loadPosition, loadTrackingStatus]);

  const handleGoTo = async () => {
    if (!targetRa || !targetDec) {
      setStatus({ type: 'error', message: 'Please enter RA and Dec' });
      return;
    }

    setLoading(true);
    setStatus(null);
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/telescope/goto?ra=${parseFloat(targetRa)}&dec=${parseFloat(targetDec)}`,
        { method: 'POST' }
      );
      if (response.ok) {
        setSlewing(true);
        setStatus({ type: 'success', message: 'Slewing to target...' });
        setTargetRa('');
        setTargetDec('');
      } else {
        setStatus({ type: 'error', message: 'Failed to slew' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    if (!targetRa || !targetDec) {
      setStatus({ type: 'error', message: 'Please enter RA and Dec' });
      return;
    }

    setLoading(true);
    setStatus(null);
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/telescope/sync?ra=${parseFloat(targetRa)}&dec=${parseFloat(targetDec)}`,
        { method: 'POST' }
      );
      if (response.ok) {
        setStatus({ type: 'success', message: 'Synced to coordinates' });
        setTargetRa('');
        setTargetDec('');
      } else {
        setStatus({ type: 'error', message: 'Failed to sync' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const handlePark = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${apiBaseUrl}/api/telescope/park`, {
        method: 'POST'
      });
      if (response.ok) {
        setParked(true);
        setStatus({ type: 'success', message: 'Telescope parked' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const handleUnpark = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${apiBaseUrl}/api/telescope/unpark`, {
        method: 'POST'
      });
      if (response.ok) {
        setParked(false);
        setStatus({ type: 'success', message: 'Telescope unparked' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const toggleTracking = async () => {
    const newTracking = !tracking;
    setLoading(true);
    try {
      const response = await fetch(
        `${apiBaseUrl}/api/telescope/tracking?enabled=${newTracking}`,
        { method: 'POST' }
      );
      if (response.ok) {
        setTracking(newTracking);
        setStatus({ 
          type: 'success', 
          message: `Tracking ${newTracking ? 'enabled' : 'disabled'}` 
        });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const updateSlewRate = async (newRate) => {
    setSlewRate(newRate);
    try {
      await fetch(
        `${apiBaseUrl}/api/telescope/slew-rate?rate=${newRate}`,
        { method: 'POST' }
      );
    } catch (error) {
      console.error('Failed to set slew rate:', error);
    }
  };

  return (
    <div className="telescope-control">
      <div className="control-panel">
        <h1>Telescope Control</h1>

        <div className="position-display">
          <div className="position-card">
            <Compass size={24} className="position-icon" />
            <div className="position-info">
              <div className="position-item">
                <span className="position-label">RA (α):</span>
                <span className="position-value">{ra}h</span>
              </div>
              <div className="position-item">
                <span className="position-label">Dec (δ):</span>
                <span className="position-value">{dec}°</span>
              </div>
            </div>
          </div>

          <div className="status-card">
            <div className="status-item">
              <span className="label">Status:</span>
              <span className={`badge ${slewing ? 'slewing' : 'idle'}`}>
                {slewing ? 'Slewing' : 'Idle'}
              </span>
            </div>
            <div className="status-item">
              <span className="label">Tracking:</span>
              <span className={`badge ${tracking ? 'enabled' : 'disabled'}`}>
                {tracking ? 'On' : 'Off'}
              </span>
            </div>
            <div className="status-item">
              <span className="label">Park:</span>
              <span className={`badge ${parked ? 'parked' : 'unparked'}`}>
                {parked ? 'Parked' : 'Ready'}
              </span>
            </div>
          </div>
        </div>

        <div className="movement-section">
          <h2>Movement</h2>
          
          <div className="input-group">
            <label>Target RA (hours, 0-24)</label>
            <input
              type="number"
              value={targetRa}
              onChange={(e) => setTargetRa(e.target.value)}
              placeholder="0.0"
              min="0"
              max="24"
              step="0.001"
              disabled={loading || parked}
            />
          </div>

          <div className="input-group">
            <label>Target Dec (degrees, -90 to +90)</label>
            <input
              type="number"
              value={targetDec}
              onChange={(e) => setTargetDec(e.target.value)}
              placeholder="0.0"
              min="-90"
              max="90"
              step="0.001"
              disabled={loading || parked}
            />
          </div>

          <div className="button-group">
            <button
              onClick={handleGoTo}
              disabled={loading || parked || !targetRa || !targetDec}
              className="btn btn-primary"
            >
              {loading ? <Loader className="spinner" /> : <Navigation size={20} />}
              Go To
            </button>
            <button
              onClick={handleSync}
              disabled={loading || !targetRa || !targetDec}
              className="btn btn-secondary"
            >
              Sync
            </button>
          </div>
        </div>

        <div className="settings-section">
          <h2>Settings</h2>

          <div className="setting-group">
            <label>Slew Rate: {slewRate}</label>
            <input
              type="range"
              min="0"
              max="4"
              value={slewRate}
              onChange={(e) => updateSlewRate(parseInt(e.target.value))}
              disabled={loading}
              className="slider"
            />
          </div>

          <div className="button-group">
            <button
              onClick={toggleTracking}
              disabled={loading}
              className={`btn ${tracking ? 'btn-primary' : 'btn-secondary'}`}
            >
              {loading ? <Loader className="spinner" /> : ''}
              {tracking ? 'Disable' : 'Enable'} Tracking
            </button>
          </div>

          <div className="button-group">
            {!parked ? (
              <button
                onClick={handlePark}
                disabled={loading}
                className="btn btn-warning"
              >
                {loading ? <Loader className="spinner" /> : ''}
                Park
              </button>
            ) : (
              <button
                onClick={handleUnpark}
                disabled={loading}
                className="btn btn-success"
              >
                {loading ? <Loader className="spinner" /> : ''}
                Unpark
              </button>
            )}
          </div>
        </div>

        {status && (
          <div className={`status-message status-${status.type}`}>
            {status.type === 'success' && <CheckCircle size={20} />}
            {status.type === 'error' && <AlertCircle size={20} />}
            {status.message}
          </div>
        )}
      </div>
    </div>
  );
}

export default TelescopeControl;
