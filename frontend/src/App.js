import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import DeviceConnection from './pages/DeviceConnection';
import CameraControl from './pages/CameraControl';
import TelescopeControl from './pages/TelescopeControl';
import './App.css';

function App() {
  const [connected, setConnected] = useState(false);
  const [apiBaseUrl] = useState(process.env.REACT_APP_API_URL || 'http://localhost:8000');

  useEffect(() => {
    checkConnection();
    const interval = setInterval(checkConnection, 5000);
    return () => clearInterval(interval);
  }, []);

  const checkConnection = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/health`);
      const data = await response.json();
      setConnected(data.connected);
    } catch (error) {
      setConnected(false);
    }
  };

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
                  onConnected={() => setConnected(true)}
                  apiBaseUrl={apiBaseUrl}
                />
              }
            />
            <Route 
              path="/camera" 
              element={
                connected ? (
                  <CameraControl apiBaseUrl={apiBaseUrl} />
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
