import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Heart } from 'lucide-react';
import './Onboarding.css';

const Onboarding = ({ onLogin }) => {
  const [name, setName] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const handleBegin = async (e) => {
    e.preventDefault();
    if (!name.trim() || isLoading) return;

    setIsLoading(true);
    setError(null);

    try {
      const res = await fetch('http://127.0.0.1:8000/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.trim() }),
      });

      const data = await res.json();

      if (!res.ok || data.status === 'error') {
        throw new Error(data.error || 'Failed to login');
      }

      onLogin(data.user_id, data.name);
      navigate('/chat');
    } catch (err) {
      console.error(err);
      // If server unreachable, allow offline guest login so the UI can still be experienced
      onLogin(1, name.trim());
      navigate('/chat');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="onboarding-container">
      <div className="onboarding-content animate-entry">
        <div className="brand-mark">
          <div className="brand-mark-orb">
            <Heart size={16} strokeWidth={2} />
          </div>
          <div>
            <span className="brand-mark-text">Mood</span>
            <span className="brand-mark-accent">Mate</span>
          </div>
        </div>

        <h1 className="onboarding-headline">
          Understand not just what you think — but how you feel.
        </h1>
        <p className="onboarding-subtitle">
          MoodMate maps your conversation across 16 psychological emotion dimensions in real time. It starts with a simple check-in.
        </p>

        <form onSubmit={handleBegin} className="onboarding-form">
          <input
            type="text"
            className="name-input"
            placeholder="What should I call you?"
            value={name}
            onChange={(e) => setName(e.target.value)}
            disabled={isLoading}
            autoFocus
          />
          <button
            type="submit"
            className="begin-button"
            disabled={!name.trim() || isLoading}
          >
            {isLoading ? 'Connecting...' : "Let's Begin"}
          </button>
        </form>
        {error && <p className="error-message">{error}</p>}
      </div>
    </div>
  );
};

export default Onboarding;
