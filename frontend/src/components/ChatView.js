import React, { useEffect, useState } from 'react';
import Sidebar from './Sidebar';
import ChatPanel from './ChatPanel';
import DashboardPanel from './DashboardPanel';
import { useDashboard } from '../hooks/useDashboard';

const FALLBACK_BOT_MESSAGE =
  "I'm having trouble reaching the AI service right now, but I'm still listening. Please take a breath and try sending that again in a moment.";

function parsePotentialJsonString(value) {
  if (typeof value !== 'string') return value;
  const trimmed = value.trim();
  if (!trimmed.startsWith('{')) return value;

  try {
    const parsed = JSON.parse(trimmed);
    if (parsed && typeof parsed.reply === 'string') {
      return parsed.reply;
    }
  } catch {
    return value;
  }

  return value;
}

function extractBotText(data) {
  const payload = data?.reply ?? data;

  if (typeof payload === 'string') {
    return parsePotentialJsonString(payload);
  }

  if (payload && typeof payload.reply === 'string' && payload.reply.trim()) {
    return parsePotentialJsonString(payload.reply);
  }

  if (typeof data?.message === 'string' && data.message.trim()) {
    return parsePotentialJsonString(data.message);
  }

  return FALLBACK_BOT_MESSAGE;
}

function buildHistory(messages) {
  return messages.map((msg) => ({
    role: msg.sender === 'bot' ? 'model' : 'user',
    text: msg.text,
  }));
}

const ChatView = ({ userId, userName }) => {
  const initialGreeting = userName
    ? `Hi ${userName}. I'm MoodMate. Tell me what's on your mind today, and we can unpack it together.`
    : "Hi there. I'm MoodMate. Tell me what's on your mind today, and we can unpack it together.";

  const messageStorageKey = `moodmate_messages_${userId || 1}`;
  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem(messageStorageKey);
      const parsed = saved ? JSON.parse(saved) : null;
      if (Array.isArray(parsed) && parsed.length) return parsed;
    } catch (err) {
      console.error('Failed to restore chat history:', err);
    }

    return [{ sender: 'bot', text: initialGreeting }];
  });
  const [isSending, setIsSending] = useState(false);
  const [showMoodRead, setShowMoodRead] = useState(false);
  const { dashboard, updateDashboard } = useDashboard();

  useEffect(() => {
    let active = true;

    fetch(`http://127.0.0.1:8000/chat/${userId || 1}?limit=50`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!active || !Array.isArray(data?.messages) || !data.messages.length) return;
        setMessages(data.messages);
      })
      .catch((err) => console.warn('Chat history restore skipped:', err));

    return () => {
      active = false;
    };
  }, [userId]);

  useEffect(() => {
    try {
      localStorage.setItem(messageStorageKey, JSON.stringify(messages));
    } catch (err) {
      console.error('Failed to persist chat history:', err);
    }
  }, [messageStorageKey, messages]);

  const sendMessage = async (userMessage) => {
    if (!userMessage || !userMessage.trim() || isSending) return;

    const history = buildHistory(messages);

    setMessages((prev) => [...prev, { sender: 'user', text: userMessage.trim() }]);
    setShowMoodRead(false);
    setIsSending(true);

    try {
      const res = await fetch('http://127.0.0.1:8000/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text: userMessage.trim(),
          user_id: userId || 1,
          history,
        }),
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        throw new Error(data?.message || `Request failed with status ${res.status}`);
      }

      const botText = extractBotText(data);
      const topEmotion = data?.dashboard?.trend?.dominant_emotion || 'none';
      const intensity = data?.dashboard?.smoothed_emotions?.[topEmotion] || 0;

      setMessages((prev) => [
        ...prev,
        {
          sender: 'bot',
          text: botText,
          emotion: topEmotion !== 'none' ? topEmotion : null,
          intensity: intensity,
        },
      ]);

      if (data?.dashboard) {
        updateDashboard(data.dashboard);
      }
    } catch (err) {
      console.error('Chat request failed:', err);
      setMessages((prev) => [...prev, { sender: 'bot', text: FALLBACK_BOT_MESSAGE }]);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="app-container animate-entry">
      <Sidebar />
      <ChatPanel
        messages={messages}
        isSending={isSending}
        onSendMessage={sendMessage}
        userName={userName}
        showMascot={messages.length === 1}
        showMoodRead={showMoodRead}
        onToggleMoodRead={() => setShowMoodRead((visible) => !visible)}
      />
      {showMoodRead ? <DashboardPanel dashboard={dashboard} /> : null}
    </div>
  );
};

export default ChatView;
