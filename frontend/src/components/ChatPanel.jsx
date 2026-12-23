import React, { useState, useRef, useEffect } from 'react';
import { Send, Mic, Brain, Sparkles } from 'lucide-react';
import MessageBubble from './MessageBubble';
import './ChatPanel.css';

const PROMPT_STARTERS = [
  "I've been feeling a bit overwhelmed with responsibilities lately.",
  "Need to process an awkward conversation that's been on my mind.",
  "Feeling restless and struggling to focus today.",
  "Things went surprisingly well today and I want to reflect on it.",
];

const ChatPanel = ({
  messages,
  isSending,
  onSendMessage,
  userName,
  showMascot,
  showMoodRead,
  onToggleMoodRead,
}) => {
  const [inputText, setInputText] = useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isSending]);

  const handleInput = (e) => {
    setInputText(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 130)}px`;
    }
  };

  const handleSend = () => {
    const trimmed = inputText.trim();
    if (trimmed && !isSending) {
      onSendMessage(trimmed);
      setInputText('');
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSelectStarter = (starterText) => {
    if (!isSending) {
      onSendMessage(starterText);
    }
  };

  return (
    <main className="chat-panel">
      <header className="chat-panel-header">
        <div className="header-meta">
          <div className="companion-badge" aria-hidden="true">
            <Brain size={18} strokeWidth={1.5} />
          </div>
          <div className="header-text">
            <h1 className="header-title">MoodMate</h1>
            <span className="header-subtext">
              16-dimension ML emotion analysis &amp; conversational reflection
            </span>
          </div>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`mood-read-toggle ${showMoodRead ? 'active' : ''}`}
            onClick={onToggleMoodRead}
            aria-pressed={showMoodRead}
          >
            <Sparkles size={15} />
            {showMoodRead ? 'Hide mood read' : 'Mood read'}
          </button>
          <div className="status-indicator-pill" aria-live="polite">
          <span
            className="status-indicator-dot"
            style={{ backgroundColor: isSending ? 'var(--emotion-anxiety)' : 'var(--color-accent)' }}
          ></span>
          <span>{isSending ? 'Reflecting...' : 'Listening'}</span>
          </div>
        </div>
      </header>

      <div className="chat-panel-messages" role="log" aria-label="Conversation messages">
        {showMascot && (
          <div className="mascot-intro animate-entry">
            <div className="sun-mascot" aria-hidden="true">
              <span className="sun-face-eye left"></span>
              <span className="sun-face-eye right"></span>
              <span className="sun-face-smile"></span>
            </div>
            <div>
              <span className="mascot-kicker">A little room to breathe</span>
              <h2>{userName ? `How are you feeling, ${userName}?` : 'How are you really feeling today?'}</h2>
              <p>The sun is just here to welcome you. Once the conversation starts, it gets out of the way.</p>
            </div>
          </div>
        )}
        {messages.length === 0 ? (
          <div className="chat-empty-container animate-entry">
            <div className="empty-logo-mark">
              <Brain size={24} strokeWidth={1.5} />
            </div>
            <h2 className="empty-headline">
              {userName ? `Welcome back, ${userName}.` : "Welcome to MoodMate."}
            </h2>
            <p className="empty-description">
              A private space to talk through your thoughts. As you chat, the ML engine continuously maps your emotional landscape in real time.
            </p>
            <div className="starters-grid">
              {PROMPT_STARTERS.map((starter, idx) => (
                <button
                  key={idx}
                  className="starter-btn"
                  onClick={() => handleSelectStarter(starter)}
                >
                  {starter}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, index) => (
            <MessageBubble key={index} message={msg} />
          ))
        )}

        {isSending && (
          <div className="message-wrapper ai animate-entry">
            <div className="message-bubble typing-indicator" aria-label="MoodMate is thinking">
              <span className="typing-orb" style={{ animationDelay: '0s' }}></span>
              <span className="typing-orb" style={{ animationDelay: '0.2s' }}></span>
              <span className="typing-orb" style={{ animationDelay: '0.4s' }}></span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-panel-input-container">
        <div className="input-box-wrapper">
          <textarea
            ref={textareaRef}
            className="chat-panel-textarea"
            placeholder="Share what's on your mind... (Enter to send, Shift+Enter for new line)"
            value={inputText}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            rows={1}
            disabled={isSending}
            aria-label="Message input"
          />
          <div className="input-btn-group">
            {!inputText.trim() ? (
              <button
                type="button"
                className="action-icon-btn"
                title="Voice input (coming soon)"
                aria-label="Voice input (coming soon)"
                tabIndex={-1}
                disabled
              >
                <Mic size={18} />
              </button>
            ) : (
              <button
                type="button"
                className="action-icon-btn send-active"
                onClick={handleSend}
                disabled={isSending}
                title="Send message"
                aria-label="Send message"
              >
                <Send size={18} />
              </button>
            )}
          </div>
        </div>

        <div className="disclaimer-banner">
          MoodMate provides reflective emotional support and is not a clinical mental health provider. If in crisis, call or text <strong>988</strong>.
        </div>
      </div>
    </main>
  );
};

export default ChatPanel;
