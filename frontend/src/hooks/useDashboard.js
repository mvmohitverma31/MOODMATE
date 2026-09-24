import { useState, useEffect, useRef } from 'react';

export function createInitialDashboard() {
  return {
    current_emotions: {},
    smoothed_emotions: {},
    display_emotions: {},
    top_emotions: [],
    trend: {
      dominant_emotion: "none",
      direction: "steady",
      delta: 0,
      insight: "Your live emotional progression will update as the conversation develops.",
      changes: [],
    },
    monthly_summary: {
      dominant_emotion: "none",
      average_intensity: 0,
      message_count: 0,
      summary: "Begin chatting to map your ongoing emotional patterns.",
    },
    emotion_colors: {},
    chart_segments: [],
    top_chart_segments: [],
  };
}

export function cloneDashboard(dashboard) {
  return JSON.parse(JSON.stringify(dashboard || createInitialDashboard()));
}

function mapByName(items) {
  return Object.fromEntries((items || []).map((item) => [item.name, item]));
}

function interpolateNumber(start, end, progress) {
  return start + (end - start) * progress;
}

export function interpolateEmotionMap(fromMap = {}, toMap = {}) {
  const keys = Array.from(new Set([...Object.keys(fromMap || {}), ...Object.keys(toMap || {})]));
  return (progress) =>
    Object.fromEntries(
      keys.map((key) => [
        key,
        interpolateNumber(Number(fromMap[key] || 0), Number(toMap[key] || 0), progress),
      ])
    );
}

export function interpolateSegments(fromSegments = [], toSegments = []) {
  const fromMap = mapByName(fromSegments);
  const toMap = mapByName(toSegments);
  const names = Array.from(new Set([...Object.keys(fromMap), ...Object.keys(toMap)]));

  return (progress) =>
    names
      .map((name) => {
        const fromItem = fromMap[name] || {};
        const toItem = toMap[name] || {};
        return {
          name,
          color: toItem.color || fromItem.color || "#94a3b8",
          value: interpolateNumber(
            Number(fromItem.value || 0),
            Number(toItem.value || 0),
            progress
          ),
          percent: interpolateNumber(
            Number(fromItem.percent || 0),
            Number(toItem.percent || 0),
            progress
          ),
        };
      })
      .sort((a, b) => b.percent - a.percent);
}

export function buildTopEmotionsFromMap(emotionMap = {}, colorMap = {}, limit = 3) {
  return Object.entries(emotionMap || {})
    .map(([name, value]) => ({
      name,
      value: Number(value) || 0,
      color: colorMap[name] || "#94a3b8",
    }))
    .sort((a, b) => b.value - a.value)
    .slice(0, limit);
}

export function createAnimatedDashboard(fromDashboard, toDashboard, progress) {
  const interpolateDisplay = interpolateEmotionMap(
    fromDashboard.display_emotions,
    toDashboard.display_emotions
  );
  const interpolateCurrent = interpolateEmotionMap(
    fromDashboard.current_emotions,
    toDashboard.current_emotions
  );
  const interpolateSmoothed = interpolateEmotionMap(
    fromDashboard.smoothed_emotions,
    toDashboard.smoothed_emotions
  );
  const interpolateAllSegments = interpolateSegments(
    fromDashboard.chart_segments,
    toDashboard.chart_segments
  );
  const interpolateTopSegments = interpolateSegments(
    fromDashboard.top_chart_segments,
    toDashboard.top_chart_segments
  );

  const displayEmotions = interpolateDisplay(progress);
  return {
    ...toDashboard,
    current_emotions: interpolateCurrent(progress),
    smoothed_emotions: interpolateSmoothed(progress),
    display_emotions: displayEmotions,
    chart_segments: interpolateAllSegments(progress),
    top_chart_segments: interpolateTopSegments(progress),
    top_emotions: buildTopEmotionsFromMap(displayEmotions, toDashboard.emotion_colors, 3),
  };
}

export function useDashboard(initialData = null) {
  const [targetDashboard, setTargetDashboard] = useState(() => {
    if (initialData) return initialData;
    const saved = localStorage.getItem('moodmate_dashboard');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch {
        return createInitialDashboard();
      }
    }
    return createInitialDashboard();
  });

  const [animatedDashboard, setAnimatedDashboard] = useState(() => cloneDashboard(targetDashboard));
  const animationFrameRef = useRef(null);
  const previousDashboardRef = useRef(cloneDashboard(targetDashboard));

  useEffect(() => {
    const fromDashboard = cloneDashboard(previousDashboardRef.current);
    const toDashboard = cloneDashboard(targetDashboard);
    const duration = 550;
    const start = performance.now();

    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    const step = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      // Cubic ease-out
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
  }, [targetDashboard]);

  const updateDashboard = (newDashboard) => {
    if (!newDashboard) return;
    setTargetDashboard(newDashboard);
    try {
      localStorage.setItem('moodmate_dashboard', JSON.stringify(newDashboard));
    } catch (err) {
      console.error("Failed to cache dashboard state:", err);
    }
  };

  return {
    dashboard: animatedDashboard,
    rawDashboard: targetDashboard,
    updateDashboard,
  };
}
