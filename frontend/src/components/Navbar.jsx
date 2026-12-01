import React, { useContext } from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/authContext';
import { Activity, User, LogOut, Home } from 'lucide-react';

const Navbar = () => {
  const { user, logout } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navLinkStyle = ({ isActive }) => ({
    color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
    fontWeight: isActive ? 600 : 400,
    textDecoration: 'none',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    borderBottom: isActive ? '2px solid var(--accent-secondary)' : '2px solid transparent',
    paddingBottom: '4px',
  });

  return (
    <nav className="glass-card navbar-bar">
      <Link to="/" style={{ textDecoration: 'none', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Activity color="var(--accent-primary)" size={28} />
        <h2 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 700 }}>AI Fitness</h2>
      </Link>

      <div className="navbar-links">
        <NavLink to="/" end style={navLinkStyle}>
          <Home size={18} /> Dashboard
        </NavLink>
        <NavLink to="/workout" style={navLinkStyle}>
          <Activity size={18} /> Workouts
        </NavLink>
        <NavLink to="/profile" style={navLinkStyle}>
          <User size={18} /> Profile
        </NavLink>
        {user?.name && (
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {user.name}
          </span>
        )}
        <button onClick={handleLogout} className="btn-secondary" style={{ padding: '8px 16px', display: 'flex', gap: '8px', alignItems: 'center' }}>
          <LogOut size={16} /> Logout
        </button>
      </div>
    </nav>
  );
};

export default Navbar;
