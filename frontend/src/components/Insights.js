import React, { useEffect, useState } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell
} from 'recharts';
import Sidebar from './Sidebar';
import './Insights.css';

const Insights = ({ userId }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchInsights = async () => {
      try {
        const res = await fetch(`http://127.0.0.1:8000/insights/${userId}`);
        const json = await res.json();
        if (json.status === 'success') {
          // Format dates for chart display
          const formattedTrend = json.trend_data.map(item => {
            const date = new Date(item.created_at);
            return {
              ...item,
              displayDate: `${date.getMonth()+1}/${date.getDate()} ${date.getHours()}:${String(date.getMinutes()).padStart(2, '0')}`
            };
          });
          setData({ ...json, trend_data: formattedTrend });
        } else {
          setError(json.error || 'Failed to fetch insights');
        }
      } catch (err) {
        setError('Network error');
      } finally {
        setLoading(false);
      }
    };

    fetchInsights();
  }, [userId]);

  if (loading) {
    return (
      <div className="app-container">
        <Sidebar />
        <div className="insights-view insights-loading animate-pulse-slow">
          <div className="loading-orb"></div>
          <p className="body-lg text-muted-slate">Gathering your emotional patterns...</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="app-container">
        <Sidebar />
        <div className="insights-view insights-error">
          <p className="body-lg text-muted-slate">Could not load insights. Please try again later.</p>
        </div>
      </div>
    );
  }

  const { trend_data, monthly_summary, top_emotions } = data;

  const hasData = trend_data && trend_data.length > 0;

  return (
    <div className="app-container">
      <Sidebar />
      <div className="insights-view animate-entry">
        <header className="insights-header">
          <h1 className="display-xl">Monthly Insights</h1>
          <p className="body-lg insights-summary">
            {monthly_summary?.summary || 'Patterns take time to form. That\'s actually a good thing.'}
          </p>
        </header>

        {hasData ? (
          <div className="insights-dashboard">
            <div className="insights-stats">
              <div className="stat-card">
                <span className="stat-label body-sm text-muted-slate">Dominant Pattern</span>
                <span className="stat-value heading-md">{monthly_summary.dominant_emotion}</span>
              </div>
              <div className="stat-card">
                <span className="stat-label body-sm text-muted-slate">Avg Intensity</span>
                <span className="stat-value heading-md">{Number(monthly_summary.average_intensity || 0).toFixed(2)}</span>
              </div>
              <div className="stat-card">
                <span className="stat-label body-sm text-muted-slate">Messages Analyzed</span>
                <span className="stat-value heading-md">{monthly_summary.message_count}</span>
              </div>
            </div>

            <div className="charts-grid">
              {/* Trend Chart */}
              <div className="chart-card glass-panel trend-card">
                <h3 className="heading-sm chart-title">Emotional Arc (Last 30 Days)</h3>
                <div className="chart-container">
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={trend_data} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                      <XAxis 
                        dataKey="displayDate" 
                        stroke="#64748b" 
                        tick={{ fill: '#64748b', fontSize: 12 }} 
                        tickMargin={10} 
                        axisLine={false} 
                        tickLine={false} 
                      />
                      <YAxis 
                        stroke="#64748b" 
                        tick={{ fill: '#64748b', fontSize: 12 }} 
                        axisLine={false} 
                        tickLine={false} 
                        domain={[0, 1]} 
                        hide 
                      />
                      <Tooltip 
                        contentStyle={{ backgroundColor: 'rgba(18, 20, 28, 0.9)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
                        itemStyle={{ color: '#f8fafc' }}
                        labelStyle={{ color: '#94a3b8', marginBottom: '8px' }}
                      />
                      {top_emotions.map((emotion) => (
                        <Line
                          key={emotion.name}
                          type="monotone"
                          dataKey={emotion.name}
                          stroke={emotion.color}
                          strokeWidth={3}
                          dot={{ r: 0, strokeWidth: 0 }}
                          activeDot={{ r: 6, stroke: '#fff', strokeWidth: 2 }}
                        />
                      ))}
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Top Emotions Bar Chart */}
              <div className="chart-card glass-panel top-emotions-card">
                <h3 className="heading-sm chart-title">Top Emotional States</h3>
                <div className="chart-container">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart
                      data={top_emotions}
                      layout="vertical"
                      margin={{ top: 20, right: 30, left: 30, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={true} vertical={false} />
                      <XAxis type="number" domain={[0, 'dataMax']} hide />
                      <YAxis 
                        dataKey="name" 
                        type="category" 
                        axisLine={false} 
                        tickLine={false} 
                        tick={{ fill: '#f8fafc', fontSize: 14 }} 
                      />
                      <Tooltip 
                        cursor={{ fill: 'rgba(255,255,255,0.02)' }}
                        contentStyle={{ backgroundColor: 'rgba(18, 20, 28, 0.9)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }}
                        itemStyle={{ color: '#f8fafc' }}
                        formatter={(value) => [Number(value).toFixed(3), 'Intensity']}
                      />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={24}>
                        {top_emotions.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="empty-insights-state">
            <div className="empty-meter-orb"></div>
            <p className="body-lg text-muted-slate">Keep chatting — your emotional pattern charts will begin to form soon.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Insights;
