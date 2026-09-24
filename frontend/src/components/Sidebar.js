import React from 'react';
import { NavLink } from 'react-router-dom';
import { MessageSquare, Activity, Calendar, Sparkles } from 'lucide-react';
import './Sidebar.css';

const Sidebar = () => {
  return (
    <nav className="sidebar" aria-label="Main Navigation">
      <NavLink to="/chat" className="sidebar-brand-icon" title="MoodMate Home">
        <Sparkles size={22} />
      </NavLink>

      <div className="sidebar-icons">
        <NavLink
          to="/chat"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Conversation"
        >
          <MessageSquare size={22} />
        </NavLink>
        <NavLink
          to="/insights"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Emotional Patterns & Insights"
        >
          <Activity size={22} />
        </NavLink>
        <NavLink
          to="/journey"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Daily Emotion Calendar"
        >
          <Calendar size={22} />
        </NavLink>
      </div>

      <div className="sidebar-bottom">
        {/* Placeholder for future user profile */}
      </div>
    </nav>
  );
};

export default Sidebar;
