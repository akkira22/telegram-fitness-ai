<!-- ============================================================================
  frontend/src/components/RecoveryDashboard.tsx — Recovery Metrics UI
  ============================================================================ -->

import React, { useState, useEffect } from 'react';

interface RecoveryMetrics {
  score: number;
  sleep_hours?: number;
  sleep_quality?: number;
  stress_level?: number;
  mood?: string;
  hydration_ml?: number;
  soreness_level?: number;
}

interface RecoveryLog {
  id: string;
  logged_at: string;
  sleep_hours?: number;
  sleep_quality?: number;
  stress_level?: number;
  mood?: string;
  hydration_ml?: number;
  soreness_level?: number;
}

export function RecoveryDashboard() {
  const [metrics, setMetrics] = useState<RecoveryMetrics>({ score: 0 });
  const [logs, setLogs] = useState<RecoveryLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    sleep_hours: '',
    sleep_quality: 5,
    stress_level: 5,
    mood: 'good',
    hydration_ml: 2000,
    soreness_level: 3,
  });

  useEffect(() => {
    fetchRecoveryData();
  }, []);

  const fetchRecoveryData = async () => {
    try {
      const response = await fetch('/api/v1/training/recovery/score', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
      });
      if (response.ok) {
        const data = await response.json();
        setMetrics({ score: data.score });
      }

      const logsResponse = await fetch('/api/v1/training/recovery', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
      });
      if (logsResponse.ok) {
        const data = await logsResponse.json();
        setLogs(data.logs);
      }
    } catch (error) {
      console.error('Failed to fetch recovery data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogRecovery = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await fetch('/api/v1/training/recovery', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          logged_at: new Date().toISOString(),
          ...form
        })
      });

      if (response.ok) {
        await fetchRecoveryData();
        alert('Recovery logged successfully!');
      }
    } catch (error) {
      console.error('Failed to log recovery:', error);
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 70) return '#4CAF50'; // Green
    if (score >= 50) return '#FFC107'; // Yellow
    return '#F44336'; // Red
  };

  if (loading) return <div>Loading...</div>;

  return (
    <div className="card">
      <h2>😴 Recovery Dashboard</h2>

      {/* Recovery Score */}
      <div className="recovery-score" style={{ borderColor: getScoreColor(metrics.score) }}>
        <div className="score-value">{Math.round(metrics.score)}/100</div>
        <div className="score-label">Recovery Score</div>
        <div className="score-status">
          {metrics.score >= 70 ? '✅ Excellent' : metrics.score >= 50 ? '⚠️ Moderate' : '🔴 Low'}
        </div>
      </div>

      {/* Recovery Form */}
      <form onSubmit={handleLogRecovery} className="recovery-form">
        <h3>Log Today's Metrics</h3>

        <div className="form-row">
          <div className="form-group">
            <label>Sleep (hours)</label>
            <input
              type="number"
              step="0.5"
              min="0"
              max="12"
              value={form.sleep_hours}
              onChange={(e) => setForm({ ...form, sleep_hours: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label>Sleep Quality (1-10)</label>
            <input
              type="range"
              min="1"
              max="10"
              value={form.sleep_quality}
              onChange={(e) => setForm({ ...form, sleep_quality: parseInt(e.target.value) })}
            />
            <span>{form.sleep_quality}/10</span>
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Stress Level (1-10)</label>
            <input
              type="range"
              min="1"
              max="10"
              value={form.stress_level}
              onChange={(e) => setForm({ ...form, stress_level: parseInt(e.target.value) })}
            />
            <span>{form.stress_level}/10</span>
          </div>

          <div className="form-group">
            <label>Mood</label>
            <select value={form.mood} onChange={(e) => setForm({ ...form, mood: e.target.value })}>
              <option value="excellent">Excellent 😄</option>
              <option value="good">Good 😊</option>
              <option value="neutral">Neutral 😐</option>
              <option value="poor">Poor 😞</option>
            </select>
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Hydration (ml)</label>
            <input
              type="number"
              min="0"
              step="100"
              value={form.hydration_ml}
              onChange={(e) => setForm({ ...form, hydration_ml: parseInt(e.target.value) })}
            />
          </div>

          <div className="form-group">
            <label>Soreness (1-10)</label>
            <input
              type="range"
              min="1"
              max="10"
              value={form.soreness_level}
              onChange={(e) => setForm({ ...form, soreness_level: parseInt(e.target.value) })}
            />
            <span>{form.soreness_level}/10</span>
          </div>
        </div>

        <button type="submit" className="btn-primary">Log Recovery</button>
      </form>

      {/* Recent Logs */}
      <div className="logs-section">
        <h3>Recent Logs</h3>
        {logs.slice(0, 5).map(log => (
          <div key={log.id} className="log-entry">
            <div className="log-date">{new Date(log.logged_at).toLocaleDateString()}</div>
            <div className="log-metrics">
              {log.sleep_hours && <span>😴 {log.sleep_hours}h</span>}
              {log.mood && <span>😊 {log.mood}</span>}
              {log.stress_level && <span>😰 Stress: {log.stress_level}/10</span>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
