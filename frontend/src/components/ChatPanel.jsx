import React, { useState, useRef, useEffect } from 'react';
import { Send, Mic, Sparkles } from 'lucide-react';
import MessageBubble from './MessageBubble';
import './ChatPanel.css';

const PROMPT_STARTERS = [
  "I've been feeling a bit overwhelmed with responsibilities lately.",
  "Need to process an awkward conversation that's been on my mind.",
  "Feeling restless and struggling to focus today.",
  "Things went surprisingly well today and I want to reflect on it.",
];

const ChatPanel = ({ messages, isSending, onSendMessage, userName }) => {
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
          <div className="companion-badge">
            <Sparkles size={20} />
          </div>
          <div className="header-text">
            <h1 className="header-title">MoodMate</h1>
            <span className="header-subtext">
              16-dimension ML emotion analysis & conversational reflection
            </span>
          </div>
        </div>
        <div className="status-indicator-pill">
          <span className="status-indicator-dot"></span>
          <span>{isSending ? 'Reflecting...' : 'Listening'}</span>
        </div>
      </header>

      <div className="chat-panel-messages">
        {messages.length === 0 ? (
          <div className="chat-empty-container animate-entry">
            <div className="empty-logo-mark">
              <Sparkles size={28} />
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
                  "{starter}"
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
            <div className="message-bubble typing-indicator">
              <span className="typing-orb animate-pulse-slow" style={{ animationDelay: '0s' }}></span>
              <span className="typing-orb animate-pulse-slow" style={{ animationDelay: '0.2s' }}></span>
              <span className="typing-orb animate-pulse-slow" style={{ animationDelay: '0.4s' }}></span>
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
            placeholder="Share what's on your mind... (Press Enter to send, Shift+Enter for new line)"
            value={inputText}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            rows={1}
            disabled={isSending}
          />
          <div className="input-btn-group">
            {!inputText.trim() ? (
              <button
                type="button"
                className="action-icon-btn"
                title="Voice input (coming soon)"
                tabIndex={-1}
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
