import React, { useState, useEffect } from 'react';
import { AlertCircle, CheckCircle, Loader, Pause, Play, Download } from 'lucide-react';
import '../styles/CameraControl.css';

function CameraControl({ apiBaseUrl }) {
  const [exposing, setExposing] = useState(false);
  const [exposureProgress, setExposureProgress] = useState(0);
  const [gain, setGain] = useState(50);
  const [exposureTime, setExposureTime] = useState(1000);
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [image, setImage] = useState(null);
  const [capabilities, setCapabilities] = useState(null);

  useEffect(() => {
    loadCapabilities();
  }, []);

  useEffect(() => {
    let interval;
    if (exposing) {
      interval = setInterval(checkExposureStatus, 500);
    }
    return () => clearInterval(interval);
  }, [exposing]);

  const loadCapabilities = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/camera/capabilities`);
      const data = await response.json();
      setCapabilities(data);
    } catch (error) {
      console.error('Failed to load capabilities:', error);
    }
  };

  const checkExposureStatus = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/camera/exposure-status`);
      const data = await response.json();
      setExposureProgress(data.percent_complete);
      if (data.percent_complete === 100) {
        setExposing(false);
        await getImage();
      }
    } catch (error) {
      console.error('Failed to check exposure status:', error);
    }
  };

  const startExposure = async () => {
    setLoading(true);
    setStatus(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/camera/expose?duration=${exposureTime / 1000}&light_frame=true`, {
        method: 'POST'
      });
      if (response.ok) {
        setExposing(true);
        setExposureProgress(0);
        setStatus({ type: 'success', message: 'Exposure started' });
      } else {
        setStatus({ type: 'error', message: 'Failed to start exposure' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const stopExposure = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${apiBaseUrl}/api/camera/stop-exposure`, {
        method: 'POST'
      });
      if (response.ok) {
        setExposing(false);
        setStatus({ type: 'success', message: 'Exposure stopped' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: error.message });
    } finally {
      setLoading(false);
    }
  };

  const getImage = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/camera/image`);
      const data = await response.json();
      setImage(data);
    } catch (error) {
      console.error('Failed to get image:', error);
    }
  };

  const updateGain = async (newGain) => {
    setGain(newGain);
    try {
      await fetch(`${apiBaseUrl}/api/camera/gain?gain=${newGain}`, {
        method: 'POST'
      });
    } catch (error) {
      console.error('Failed to set gain:', error);
    }
  };

  const updateExposureTime = async (newTime) => {
    setExposureTime(newTime);
    try {
      await fetch(`${apiBaseUrl}/api/camera/exposure-time?milliseconds=${newTime}`, {
        method: 'POST'
      });
    } catch (error) {
      console.error('Failed to set exposure time:', error);
    }
  };

  return (
    <div className="camera-control">
      <div className="control-panel">
        <h1>Camera Control</h1>

        <div className="preview-section">
          {image ? (
            <div className="image-container">
              <img 
                src={`data:image/jpeg;base64,${image.data}`}
                alt="Last capture"
                className="image-preview"
              />
              <div className="image-info">
                <p>Size: {image.width} × {image.height}</p>
                <p>Time: {new Date(image.timestamp).toLocaleTimeString()}</p>
              </div>
            </div>
          ) : (
            <div className="no-image">
              <Download size={48} />
              <p>No image captured yet</p>
            </div>
          )}
        </div>

        <div className="settings-section">
          <h2>Exposure Settings</h2>
          
          <div className="setting-group">
            <label>Exposure Time: {exposureTime}ms</label>
            <input
              type="range"
              min="10"
              max="30000"
              value={exposureTime}
              onChange={(e) => updateExposureTime(parseInt(e.target.value))}
              disabled={exposing}
              className="slider"
            />
            <input
              type="number"
              value={exposureTime}
              onChange={(e) => updateExposureTime(parseInt(e.target.value))}
              disabled={exposing}
              min="10"
              max="30000"
              className="number-input"
            />
          </div>

          <div className="setting-group">
            <label>Gain: {gain}</label>
            <input
              type="range"
              min="0"
              max="100"
              value={gain}
              onChange={(e) => updateGain(parseInt(e.target.value))}
              disabled={exposing}
              className="slider"
            />
            <input
              type="number"
              value={gain}
              onChange={(e) => updateGain(parseInt(e.target.value))}
              disabled={exposing}
              min="0"
              max="100"
              className="number-input"
            />
          </div>

          {exposing && (
            <div className="progress-section">
              <div className="progress-label">
                <span>Exposure in progress</span>
                <span>{exposureProgress}%</span>
              </div>
              <div className="progress-bar">
                <div 
                  className="progress-fill" 
                  style={{ width: `${exposureProgress}%` }}
                ></div>
              </div>
            </div>
          )}

          <div className="button-group">
            {!exposing ? (
              <button
                onClick={startExposure}
                disabled={loading}
                className="btn btn-primary"
              >
                {loading ? <Loader className="spinner" /> : <Play size={20} />}
                Start Exposure
              </button>
            ) : (
              <button
                onClick={stopExposure}
                disabled={loading}
                className="btn btn-danger"
              >
                {loading ? <Loader className="spinner" /> : <Pause size={20} />}
                Stop Exposure
              </button>
            )}
          </div>

          {status && (
            <div className={`status-message status-${status.type}`}>
              {status.type === 'success' && <CheckCircle size={20} />}
              {status.type === 'error' && <AlertCircle size={20} />}
              {status.message}
            </div>
          )}
        </div>

        {capabilities && (
          <div className="capabilities-section">
            <h2>Camera Info</h2>
            <div className="capabilities-grid">
              {Object.entries(capabilities).map(([key, value]) => (
                <div key={key} className="capability-item">
                  <strong>{key}:</strong>
                  <span>{String(value)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default CameraControl;
