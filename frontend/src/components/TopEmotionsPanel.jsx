import React from 'react';
import EmotionCard from './EmotionCard';
import './TopEmotionsPanel.css';

const TopEmotionsPanel = ({ emotions = [] }) => {
  return (
    <div className="top-emotions-panel animate-entry">
      <div className="panel-title-wrap">
        <h4 className="panel-title">Active Drivers</h4>
      </div>

      {emotions.length === 0 ? (
        <p className="empty-panel-text">
          Emotional drivers will populate once you begin your check-in.
        </p>
      ) : (
        <div className="emotions-stack">
          {emotions.map((emo) => (
            <EmotionCard
              key={emo.name}
              name={emo.name}
              value={emo.value}
              percent={emo.percent}
              color={emo.color}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export default TopEmotionsPanel;
