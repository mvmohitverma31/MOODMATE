import React from 'react';
import { NavLink } from 'react-router-dom';
import { MessageSquare, Activity, Calendar, Heart } from 'lucide-react';
import './Sidebar.css';

const Sidebar = () => {
  return (
    <nav className="sidebar" aria-label="Main Navigation">
      <NavLink to="/chat" className="sidebar-brand-icon" title="MoodMate Home">
        <Heart size={20} strokeWidth={2} />
      </NavLink>

      <div className="sidebar-icons">
        <NavLink
          to="/chat"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Conversation"
          aria-label="Conversation"
        >
          <MessageSquare size={20} />
        </NavLink>
        <NavLink
          to="/insights"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Emotional Patterns & Insights"
          aria-label="Emotional Patterns and Insights"
        >
          <Activity size={20} />
        </NavLink>
        <NavLink
          to="/journey"
          className={({ isActive }) => `icon-wrapper ${isActive ? 'active' : ''}`}
          title="Daily Emotion Calendar"
          aria-label="Daily Emotion Calendar"
        >
          <Calendar size={20} />
        </NavLink>
      </div>

      <div className="sidebar-bottom">
        {/* Placeholder for future user profile */}
      </div>
    </nav>
  );
};

export default Sidebar;
