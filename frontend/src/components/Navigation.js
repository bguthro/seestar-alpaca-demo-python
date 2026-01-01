import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Navigation2, Camera, Settings } from 'lucide-react';
import '../App.css';

function Navigation({ connected }) {
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  return (
    <nav className="app-nav">
      <div className="nav-content">
        <div className="nav-title">
          <Navigation2 size={28} />
          SeeStar S50 Control
        </div>
        <ul className="nav-links">
          <li>
            <Link 
              to="/" 
              className={`nav-link ${isActive('/') ? 'active' : ''}`}
            >
              <Settings size={20} style={{ display: 'inline', marginRight: '8px' }} />
              Connect
            </Link>
          </li>
          <li>
            <Link 
              to="/camera" 
              className={`nav-link ${isActive('/camera') ? 'active' : ''}`}
              style={{ opacity: connected ? 1 : 0.5, pointerEvents: connected ? 'auto' : 'none' }}
            >
              <Camera size={20} style={{ display: 'inline', marginRight: '8px' }} />
              Camera
            </Link>
          </li>
          <li>
            <Link 
              to="/telescope" 
              className={`nav-link ${isActive('/telescope') ? 'active' : ''}`}
              style={{ opacity: connected ? 1 : 0.5, pointerEvents: connected ? 'auto' : 'none' }}
            >
              <Navigation2 size={20} style={{ display: 'inline', marginRight: '8px' }} />
              Telescope
            </Link>
          </li>
        </ul>
        <div className={`status-indicator ${connected ? 'connected' : 'disconnected'}`}>
          <div className="status-dot"></div>
          {connected ? 'Connected' : 'Disconnected'}
        </div>
      </div>
    </nav>
  );
}

export default Navigation;
