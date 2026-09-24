import React from 'react';
import './MessageBubble.css';

const EMOTION_COLOR_MAP = {
  calm: 'var(--emotion-calm)',
  positive: 'var(--emotion-positive)',
  joy: 'var(--emotion-positive)',
  anxiety: 'var(--emotion-anxiety)',
  stress: 'var(--emotion-anxiety)',
  sadness: 'var(--emotion-sadness)',
  anger: 'var(--emotion-anger)',
  disengaged: 'var(--emotion-disengaged)',
  boredom: 'var(--emotion-disengaged)',
};

export const EmotionChip = ({ emotion, intensity }) => {
  if (!emotion || emotion === 'none') return null;

  const emoKey = emotion.toLowerCase();
  const color = EMOTION_COLOR_MAP[emoKey] || 'var(--color-accent)';
  const formattedIntensity = Number(intensity) > 0 ? (Number(intensity) * 100).toFixed(0) + '%' : null;

  return (
    <div className="emotion-chip" title={`Detected state: ${emotion} (${formattedIntensity || 'active'})`}>
      <span className="emotion-dot" style={{ backgroundColor: color }}></span>
      <span className="mono-data">
        {emotion} {formattedIntensity && `• ${formattedIntensity}`}
      </span>
    </div>
  );
};

const MessageBubble = ({ message }) => {
  const isUser = message.sender === 'user';

  return (
    <div className={`message-wrapper ${isUser ? 'user' : 'ai'} animate-entry`}>
      <div className="message-bubble">
        {message.text}
      </div>
      {!isUser && message.emotion && (
        <div className="message-meta">
          <EmotionChip emotion={message.emotion} intensity={message.intensity} />
        </div>
      )}
    </div>
  );
};

export default MessageBubble;
