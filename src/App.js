import React, { useEffect, useRef, useState } from "react";
import "./App.css";

const FALLBACK_BOT_MESSAGE = "I'm having trouble reaching the AI service right now, but I'm still here with you. Please try again in a moment.";

function createInitialDashboard() {
  return {
    current_emotions: {},
    smoothed_emotions: {},
    display_emotions: {},
    top_emotions: [],
    trend: {
      dominant_emotion: "none",
      direction: "steady",
      delta: 0,
      insight: "Your live emotion dashboard will update as the conversation grows.",
      changes: []
    },
    monthly_summary: {
      dominant_emotion: "none",
      average_intensity: 0,
      message_count: 0,
      summary: "Start chatting to build your monthly emotional pattern."
    },
    emotion_colors: {},
    chart_segments: [],
    top_chart_segments: []
  };
}

function cloneDashboard(dashboard) {
  return JSON.parse(JSON.stringify(dashboard));
}

function mapByName(items) {
  return Object.fromEntries((items || []).map((item) => [item.name, item]));
}

function interpolateNumber(start, end, progress) {
  return start + (end - start) * progress;
}

function interpolateEmotionMap(fromMap = {}, toMap = {}) {
  const keys = Array.from(new Set([...Object.keys(fromMap), ...Object.keys(toMap)]));
  return (progress) => Object.fromEntries(
    keys.map((key) => [
      key,
      interpolateNumber(Number(fromMap[key] || 0), Number(toMap[key] || 0), progress)
    ])
  );
}

function interpolateSegments(fromSegments = [], toSegments = []) {
  const fromMap = mapByName(fromSegments);
  const toMap = mapByName(toSegments);
  const names = Array.from(new Set([...Object.keys(fromMap), ...Object.keys(toMap)]));

  return (progress) => names
    .map((name) => {
      const fromItem = fromMap[name] || {};
      const toItem = toMap[name] || {};
      return {
        name,
        color: toItem.color || fromItem.color || "#94a3b8",
        value: interpolateNumber(Number(fromItem.value || 0), Number(toItem.value || 0), progress),
        percent: interpolateNumber(Number(fromItem.percent || 0), Number(toItem.percent || 0), progress)
      };
    })
    .sort((a, b) => b.percent - a.percent);
}

function buildTopEmotionsFromMap(emotionMap = {}, colorMap = {}, limit = 3) {
  return Object.entries(emotionMap)
    .map(([name, value]) => ({
      name,
      value,
      color: colorMap[name] || "#94a3b8"
    }))
    .sort((a, b) => b.value - a.value)
    .slice(0, limit);
}

function createAnimatedDashboard(fromDashboard, toDashboard, progress) {
  const interpolateDisplay = interpolateEmotionMap(fromDashboard.display_emotions, toDashboard.display_emotions);
  const interpolateCurrent = interpolateEmotionMap(fromDashboard.current_emotions, toDashboard.current_emotions);
  const interpolateSmoothed = interpolateEmotionMap(fromDashboard.smoothed_emotions, toDashboard.smoothed_emotions);
  const interpolateAllSegments = interpolateSegments(fromDashboard.chart_segments, toDashboard.chart_segments);
  const interpolateTopSegments = interpolateSegments(fromDashboard.top_chart_segments, toDashboard.top_chart_segments);

  const display_emotions = interpolateDisplay(progress);
  return {
    ...toDashboard,
    current_emotions: interpolateCurrent(progress),
    smoothed_emotions: interpolateSmoothed(progress),
    display_emotions,
    chart_segments: interpolateAllSegments(progress),
    top_chart_segments: interpolateTopSegments(progress),
    top_emotions: buildTopEmotionsFromMap(display_emotions, toDashboard.emotion_colors, 3),
  };
}

function parsePotentialJsonString(value) {
  if (typeof value !== "string") return value;
  const trimmed = value.trim();
  if (!trimmed.startsWith("{")) return value;

  try {
    const parsed = JSON.parse(trimmed);
    if (parsed && typeof parsed.reply === "string") {
      return parsed.reply;
    }
  } catch {
    return value;
  }

  return value;
}

function extractBotText(data) {
  const payload = data?.reply ?? data;

  if (typeof payload === "string") {
    return parsePotentialJsonString(payload);
  }

  if (payload && typeof payload.reply === "string" && payload.reply.trim()) {
    return parsePotentialJsonString(payload.reply);
  }

  if (typeof data?.message === "string" && data.message.trim()) {
    return parsePotentialJsonString(data.message);
  }

  return FALLBACK_BOT_MESSAGE;
}

function buildHistory(messages) {
  return messages.map((msg) => ({
    role: msg.sender === "bot" ? "model" : "user",
    text: msg.text
  }));
}

function percent(value) {
  return `${Math.round((value || 0) * 100)}%`;
}

function buildDonutBackground(segments) {
  if (!segments?.length) {
    return "conic-gradient(#334155 0% 100%)";
  }

  let start = 0;
  const stops = segments.map((segment) => {
    const end = start + segment.percent;
    const stop = `${segment.color} ${start}% ${end}%`;
    start = end;
    return stop;
  });

  if (start < 100) {
    stops.push(`#334155 ${start}% 100%`);
  }

  return `conic-gradient(${stops.join(", ")})`;
}

function trendArrow(direction) {
  if (direction === "up") return "^";
  if (direction === "down") return "v";
  return "-";
}

function App() {
  const [messages, setMessages] = useState([
    { sender: "bot", text: "Hey wassup!!! what's on your mind today?" }
  ]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [dashboard, setDashboard] = useState(createInitialDashboard());
  const [animatedDashboard, setAnimatedDashboard] = useState(createInitialDashboard());
  const [showAllEmotions, setShowAllEmotions] = useState(false);
  const chatBoxRef = useRef(null);
  const animationFrameRef = useRef(null);
  const previousDashboardRef = useRef(createInitialDashboard());

  useEffect(() => {
    if (chatBoxRef.current) {
      chatBoxRef.current.scrollTo({
        top: chatBoxRef.current.scrollHeight,
        behavior: "smooth"
      });
    }
  }, [messages]);

  useEffect(() => {
    const fromDashboard = cloneDashboard(previousDashboardRef.current);
    const toDashboard = cloneDashboard(dashboard);
    const duration = 650;
    const start = performance.now();

    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    const step = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const nextDashboard = createAnimatedDashboard(fromDashboard, toDashboard, eased);
      setAnimatedDashboard(nextDashboard);

      if (progress < 1) {
        animationFrameRef.current = requestAnimationFrame(step);
      } else {
        previousDashboardRef.current = cloneDashboard(toDashboard);
      }
    };

    animationFrameRef.current = requestAnimationFrame(step);

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [dashboard]);

  const sendMessage = async () => {
    if (!input.trim() || isSending) return;

    const userMessage = input.trim();
    const history = buildHistory(messages);

    setMessages((prev) => [
      ...prev,
      { sender: "user", text: userMessage }
    ]);

    setInput("");
    setIsSending(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          text: userMessage,
          user_id: 1,
          history
        })
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        throw new Error(data?.message || `Request failed with status ${res.status}`);
      }

      const botText = extractBotText(data);

      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: botText }
      ]);

      if (data?.dashboard) {
        setDashboard(data.dashboard);
      }
    } catch (err) {
      console.error("Chat request failed:", err);
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: FALLBACK_BOT_MESSAGE }
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const topEmotions = animatedDashboard.top_emotions || [];
  const chartSegments = animatedDashboard.chart_segments || [];
  const topFiveSegments = animatedDashboard.top_chart_segments || [];
  const trendChanges = dashboard.trend?.changes || [];
  const allEmotionRows = chartSegments;
  const dashboardReady = chartSegments.length > 0;
  const topFiveRows = topFiveSegments.map((segment) => {
    const change = trendChanges.find((item) => item.emotion === segment.name);
    return {
      ...segment,
      trendDirection: change?.direction || "steady",
      trendDelta: change?.delta || 0
    };
  });

  return (
    <div className="main">
      <aside className={`left panel side-panel ${dashboardReady ? "dashboard-ready" : ""}`}>
        <div className="panel-header">
          <h3>Top 3 Emotions</h3>
          <p>Only the strongest live emotions are shown here to keep the view focused.</p>
        </div>

        <div className="emotion-list compact">
          {topEmotions.length ? topEmotions.map((emotion) => (
            <div key={emotion.name} className="emotion-card">
              <div className="emotion-row">
                <span>{emotion.name}</span>
                <strong>{percent(emotion.value)}</strong>
              </div>
              <div className="bar emotion-bar-shell">
                <div
                  className="emotion-bar-fill"
                  style={{ width: percent(emotion.value), background: emotion.color }}
                ></div>
              </div>
            </div>
          )) : (
            <div className="empty-state">Start chatting to populate the live emotional profile.</div>
          )}
        </div>

        <div className="mini-insight trend-highlight">
              <span className="mini-label">Current dominant emotion</span>
          <strong>{dashboard.trend?.dominant_emotion || "none"}</strong>
          <p>{dashboard.trend?.insight}</p>
        </div>

        <div className="trend-stack">
          {trendChanges.slice(0, 3).map((change) => (
            <div key={change.emotion} className="trend-chip">
              <span>{change.emotion}</span>
              <strong className={`trend-${change.direction}`}>
                {trendArrow(change.direction)} {change.direction}
              </strong>
            </div>
          ))}
        </div>
      </aside>

      <main className="chat panel">
        <div className="chat-header">
          <div>
            <h2>MoodMate</h2>
            <p>A calm space to talk things through, with live emotional tracking.</p>
          </div>
        </div>

        <div ref={chatBoxRef} className="chat-box">
          {messages.map((msg, i) => (
            <div key={i} className={`message-row ${msg.sender}`}>
              <div className="message-label">{msg.sender === "bot" ? "MoodMate" : "You"}</div>
              <div className="message-bubble">{msg.text}</div>
            </div>
          ))}
          {isSending ? (
            <div className="message-row bot typing-row">
              <div className="message-label">MoodMate</div>
              <div className="message-bubble typing-bubble" aria-label="MoodMate is typing">
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
                <span className="typing-dot"></span>
              </div>
            </div>
          ) : null}
        </div>

        <div className="input-box fixed-input">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your thoughts..."
            disabled={isSending}
            rows={2}
          />
          <button onClick={sendMessage} disabled={isSending}>
            {isSending ? "Sending..." : "Send"}
          </button>
        </div>
      </main>

      <aside className={`right panel side-panel ${dashboardReady ? "dashboard-ready" : ""}`}>
        <div className="panel-header">
          <h3>Emotion Dashboard</h3>
          <p>A clear view of your strongest emotions, with the rest tucked neatly below.</p>
        </div>

        <div className="hero-donut-card">
          <span className="mini-label">Overall Distribution</span>
          <div className="hero-donut-chart" style={{ background: buildDonutBackground(chartSegments) }}>
            <div className="hero-donut-hole">
              <span>Dominant</span>
              <strong>{dashboard.trend?.dominant_emotion || "none"}</strong>
            </div>
          </div>
        </div>

        <div className="top-five-card">
          <div className="section-title">Top Emotions</div>
          <div className="top-five-list">
            {topFiveRows.map((segment, index) => (
              <div key={segment.name} className="top-five-row">
                <div className="top-five-rank">{index + 1}.</div>
                <div className="top-five-name">{segment.name}</div>
                <div className="top-five-value">{segment.percent}%</div>
                <div className={`top-five-trend trend-${segment.trendDirection}`}>
                  {trendArrow(segment.trendDirection)} {segment.trendDelta > 0 ? "+" : ""}
                  {(segment.trendDelta * 100).toFixed(1)}%
                </div>
                <div className="top-five-bar-shell">
                  <div
                    className="top-five-bar-fill"
                    style={{ width: `${segment.percent}%`, background: segment.color }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="all-emotions-card">
          <button
            type="button"
            className="toggle-all-button"
            onClick={() => setShowAllEmotions((prev) => !prev)}
          >
            {showAllEmotions ? "Show All ▲" : "Show All ▼"}
          </button>

          {showAllEmotions ? (
            <div className="emotion-tag-list">
              {allEmotionRows.map((segment) => (
                <div key={segment.name} className="emotion-tag" style={{ borderColor: segment.color }}>
                  <span className="emotion-tag-dot" style={{ background: segment.color }}></span>
                  <span>{segment.name}</span>
                  <strong>{segment.percent}%</strong>
                </div>
              ))}
            </div>
          ) : null}
        </div>

        <div className="report-box compact-report">
          <div className="summary-block">
            <span className="mini-label">Live trend</span>
            <p>{dashboard.trend?.insight}</p>
          </div>
          <div className="summary-block">
            <span className="mini-label">Monthly pattern</span>
            <p>{dashboard.monthly_summary?.summary}</p>
          </div>
        </div>
      </aside>
    </div>
  );
}

export default App;
