import React, { useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import DeviceConnection from './pages/DeviceConnection';
import CameraControl from './pages/CameraControl';
import TelescopeControl from './pages/TelescopeControl';
import './App.css';

function App() {
  const [connected, setConnected] = useState(false);
  const [deviceHost, setDeviceHost] = useState(null);
  const [devicePort, setDevicePort] = useState(null);
  
  // Construct API URL based on current window location
  const getApiBaseUrl = () => {
    const env = process.env.REACT_APP_API_URL;
    if (env) return env;
    
    // Use the current hostname/IP with port 8000
    const protocol = window.location.protocol;
    const hostname = window.location.hostname;
    return `${protocol}//${hostname}:8000`;
  };
  
  const [apiBaseUrl] = useState(getApiBaseUrl());

  const checkConnection = useCallback(async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/health`);
      const data = await response.json();
      setConnected(data.connected);
    } catch (error) {
      setConnected(false);
    }
  }, [apiBaseUrl]);

  useEffect(() => {
    checkConnection();
    const interval = setInterval(checkConnection, 5000);
    return () => clearInterval(interval);
  }, [checkConnection]);

  return (
    <Router>
      <div className="app">
        <Navigation connected={connected} />
        <div className="main-content">
          <Routes>
            <Route 
              path="/" 
              element={
                <DeviceConnection 
                  onConnected={(host, port) => {
                    setConnected(true);
                    setDeviceHost(host);
                    setDevicePort(port);
                  }}
                  apiBaseUrl={apiBaseUrl}
                />
              }
            />
            <Route 
              path="/camera" 
              element={
                connected ? (
                  <CameraControl apiBaseUrl={apiBaseUrl} deviceHost={deviceHost} devicePort={devicePort} />
                ) : (
                  <div className="not-connected">Please connect to a device first</div>
                )
              }
            />
            <Route 
              path="/telescope" 
              element={
                connected ? (
                  <TelescopeControl apiBaseUrl={apiBaseUrl} />
                ) : (
                  <div className="not-connected">Please connect to a device first</div>
                )
              }
            />
          </Routes>
        </div>
      </div>
    </Router>
  );
}

export default App;
