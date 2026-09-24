import React from 'react';
import { Activity, ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react';
import EmotionCard from './EmotionCard';
import './DashboardPanel.css';

const EMOTION_COLOR_LOOKUP = {
  Anxiety: 'var(--emotion-anxiety)',
  Sadness: 'var(--emotion-sadness)',
  Anger: 'var(--emotion-anger)',
  Positive: 'var(--emotion-positive)',
  Calm: 'var(--emotion-calm)',
  Disengaged: 'var(--emotion-disengaged)',
};

const DashboardPanel = ({ dashboard }) => {
  const segments = dashboard?.chart_segments || [];
  const topEmotions = dashboard?.top_emotions || [];
  const trend = dashboard?.trend || {
    dominant_emotion: 'none',
    direction: 'steady',
    delta: 0,
    insight: 'Emotional indicators calibrate with conversation.',
  };
  const dominantEmotion = trend.dominant_emotion !== 'none' ? trend.dominant_emotion : null;
  const dominantColor = dominantEmotion
    ? EMOTION_COLOR_LOOKUP[dominantEmotion] || dashboard?.emotion_colors?.[dominantEmotion] || 'var(--color-accent)'
    : 'var(--color-accent)';

  const renderTrendIcon = () => {
    if (trend.direction === 'up') return <ArrowUpRight size={14} />;
    if (trend.direction === 'down') return <ArrowDownRight size={14} />;
    return <Minus size={14} />;
  };

  const hasData = segments.length > 0 && segments.some((s) => s.percent > 0);

  return (
    <aside className="dashboard-panel animate-entry">
      <div className="dashboard-header">
        <div className="dashboard-title-row">
          <h2 className="dashboard-title">Session Telemetry</h2>
          <span className="live-badge">
            <span className="live-pulse"></span>
            Live
          </span>
        </div>
        <p className="dashboard-subtitle">
          Real-time 16-dimension ML inference
        </p>
      </div>

      {hasData ? (
        <>
          {/* Dominant Emotion Highlight Card */}
          <div
            className="dominant-card"
            style={{ '--dominant-accent-color': dominantColor }}
          >
            <span className="dominant-card-label">Dominant Tone</span>
            <div className="dominant-card-main">
              <span className="dominant-emotion-name">
                {dominantEmotion || 'Balancing'}
              </span>
              <span className={`trend-badge ${trend.direction}`}>
                {renderTrendIcon()}
                <span>{trend.direction}</span>
              </span>
            </div>
            <p className="dominant-insight">{trend.insight}</p>
          </div>

          {/* Horizontal Mood Spectrum Bar */}
          <div className="timeline-section">
            <span className="section-label">Emotional Balance</span>
            <div className="timeline-bar-wrap">
              <div className="horizontal-arc-bar">
                {segments.map((seg) => {
                  const width = Math.max(seg.percent, 0);
                  if (width <= 0) return null;
                  return (
                    <div
                      key={seg.name}
                      className="arc-segment"
                      title={`${seg.name}: ${seg.percent.toFixed(1)}%`}
                      style={{
                        width: `${width}%`,
                        backgroundColor: seg.color || EMOTION_COLOR_LOOKUP[seg.name] || '#94a3b8',
                      }}
                    />
                  );
                })}
              </div>
              <div className="arc-legend">
                {segments.slice(0, 4).map((seg) => (
                  <div key={seg.name} className="legend-item">
                    <span
                      className="legend-dot"
                      style={{ backgroundColor: seg.color || EMOTION_COLOR_LOOKUP[seg.name] || '#94a3b8' }}
                    />
                    <span className="mono-data">{seg.name}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Granular Breakdown */}
          <div className="breakdown-section">
            <span className="section-label">Active Indicators</span>
            <div className="drivers-list">
              {topEmotions.map((emo) => (
                <EmotionCard
                  key={emo.name}
                  name={emo.name}
                  value={emo.value}
                  percent={emo.percent}
                  color={emo.color || EMOTION_COLOR_LOOKUP[emo.name]}
                />
              ))}
            </div>
          </div>
        </>
      ) : (
        <div className="dashboard-empty">
          <div className="empty-icon-orb">
            <Activity size={18} />
          </div>
          <span className="empty-title">Awaiting Conversation</span>
          <p className="empty-desc">
            Share what's on your mind. MoodMate will map your emotional trajectory here.
          </p>
        </div>
      )}
    </aside>
  );
};

export default DashboardPanel;
