import React from 'react';
import './EmotionCard.css';

const EmotionCard = ({ name, value, percent, color }) => {
  const displayPercent = percent !== undefined ? percent : Math.min(Math.round(value * 100), 100);
  const cardColor = color || 'var(--color-accent)';

  return (
    <div className="emotion-card">
      <div className="emotion-card-header">
        <div className="emotion-name-wrap">
          <span className="emotion-card-dot" style={{ backgroundColor: cardColor }}></span>
          <span className="emotion-card-name">{name}</span>
        </div>
        <span className="emotion-card-val mono-data">{displayPercent.toFixed(0)}%</span>
      </div>
      <div className="emotion-bar-track">
        <div
          className="emotion-bar-fill"
          style={{
            width: `${Math.max(displayPercent, 2)}%`,
            backgroundColor: cardColor,
          }}
        />
      </div>
    </div>
  );
};

export default EmotionCard;
