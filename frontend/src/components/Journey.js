import React, { useState, useEffect } from 'react';
import Sidebar from './Sidebar';
import './Journey.css';

const Journey = ({ userId }) => {
  const [calendarData, setCalendarData] = useState({});
  const [emotionColors, setEmotionColors] = useState({});
  const [selectedDate, setSelectedDate] = useState(null);
  const [dayDetails, setDayDetails] = useState(null);
  const [loadingCalendar, setLoadingCalendar] = useState(true);
  const [loadingDay, setLoadingDay] = useState(false);

  // Helper to format date as YYYY-MM-DD
  const formatDate = (date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  const todayStr = formatDate(new Date());

  useEffect(() => {
    const fetchCalendar = async () => {
      try {
        const res = await fetch(`http://127.0.0.1:8000/journey/${userId}`);
        const data = await res.json();
        if (data.status === 'success') {
          setCalendarData(data.calendar_data);
          setEmotionColors(data.emotion_colors);
        }
      } catch (err) {
        console.error("Failed to fetch journey calendar", err);
      } finally {
        setLoadingCalendar(false);
      }
    };
    fetchCalendar();
  }, [userId]);

  const fetchDayDetails = async (dateStr) => {
    setLoadingDay(true);
    setDayDetails(null);
    try {
      const res = await fetch(`http://127.0.0.1:8000/journey/${userId}/${dateStr}`);
      const data = await res.json();
      if (data.status === 'success') {
        setDayDetails(data);
      }
    } catch (err) {
      console.error("Failed to fetch day details", err);
    } finally {
      setLoadingDay(false);
    }
  };

  const handleDayClick = (dateStr) => {
    setSelectedDate(dateStr);
    fetchDayDetails(dateStr);
  };

  // Generate calendar days for current month
  const getDaysInMonth = () => {
    const date = new Date();
    const year = date.getFullYear();
    const month = date.getMonth();
    
    // Get first day of month (0 = Sunday, 1 = Monday, etc)
    const firstDay = new Date(year, month, 1).getDay();
    
    // Get number of days in month
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    
    const days = [];
    
    // Add empty slots for days before the 1st
    for (let i = 0; i < firstDay; i++) {
      days.push(null);
    }
    
    // Add actual days
    for (let i = 1; i <= daysInMonth; i++) {
      const d = new Date(year, month, i);
      days.push(formatDate(d));
    }
    
    return days;
  };

  const calendarDays = getDaysInMonth();
  const weekDays = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  return (
    <div className="app-container">
      <Sidebar />
      <div className="journey-view animate-entry">
        
        <div className="journey-calendar-panel glass-panel">
          <header className="journey-header">
            <h1 className="display-xl">Emotional Journey</h1>
            <p className="body-lg text-muted-slate">Reflect on how your feelings have evolved this month.</p>
          </header>

          {loadingCalendar ? (
            <div className="calendar-loading animate-pulse-slow">
              <div className="loading-orb"></div>
            </div>
          ) : (
            <div className="calendar-grid-container">
              <div className="calendar-weekdays">
                {weekDays.map(d => <div key={d} className="weekday-label">{d}</div>)}
              </div>
              <div className="calendar-grid">
                {calendarDays.map((dateStr, index) => {
                  if (!dateStr) return <div key={`empty-${index}`} className="calendar-day empty"></div>;
                  
                  const isToday = dateStr === todayStr;
                  const isSelected = dateStr === selectedDate;
                  const dominantEmotion = calendarData[dateStr];
                  const emotionColor = dominantEmotion ? emotionColors[dominantEmotion] : 'transparent';
                  const dayNum = parseInt(dateStr.split('-')[2], 10);

                  return (
                    <button
                      key={dateStr}
                      className={`calendar-day ${isToday ? 'today' : ''} ${isSelected ? 'selected' : ''}`}
                      onClick={() => handleDayClick(dateStr)}
                      style={{
                        '--emotion-color': emotionColor !== 'transparent' ? emotionColor : 'rgba(255,255,255,0.02)'
                      }}
                    >
                      <span className="day-number">{dayNum}</span>
                      {dominantEmotion && <div className="emotion-dot" style={{ backgroundColor: emotionColor }}></div>}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="journey-details-panel glass-panel">
          {!selectedDate ? (
            <div className="empty-state">
              <div className="empty-icon-ring">
                <div className="empty-icon-dot"></div>
              </div>
              <p className="body-lg text-muted-slate">Select a day on the calendar to view your conversation and emotional patterns.</p>
            </div>
          ) : loadingDay ? (
            <div className="empty-state animate-pulse-slow">
              <div className="loading-orb small"></div>
              <p className="body-lg text-muted-slate">Loading your reflections...</p>
            </div>
          ) : dayDetails && dayDetails.messages && dayDetails.messages.length > 0 ? (
            <div className="daily-log animate-entry">
              <div className="daily-log-header">
                <h2 className="heading-lg">Conversation Log</h2>
                <span className="body-sm text-muted-slate">{new Date(selectedDate + 'T00:00:00').toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' })}</span>
                
                {dayDetails.emotions && dayDetails.emotions.dominant_emotion && (
                  <div className="daily-dominant-emotion" style={{ backgroundColor: `${emotionColors[dayDetails.emotions.dominant_emotion]}33`, borderColor: emotionColors[dayDetails.emotions.dominant_emotion] }}>
                    Dominant: {dayDetails.emotions.dominant_emotion}
                  </div>
                )}
              </div>
              
              <div className="chat-transcript">
                {dayDetails.messages.map((msg, idx) => (
                  <div key={idx} className={`transcript-msg ${msg.sender}`}>
                    <div className="msg-time">{new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
                    <div className="msg-text">{msg.message_text}</div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
             <div className="empty-state">
              <p className="body-lg text-muted-slate">No conversations recorded on {new Date(selectedDate + 'T00:00:00').toLocaleDateString()}.</p>
            </div>
          )}
        </div>

      </div>
    </div>
  );
};

export default Journey;
