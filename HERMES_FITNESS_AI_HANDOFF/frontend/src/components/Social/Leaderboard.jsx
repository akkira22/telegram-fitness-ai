// ============================================================================
// frontend/src/components/Social/Leaderboard.jsx — Leaderboard UI (Phase 4)
// ============================================================================
/**Real-time leaderboard display with rankings.*/

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './Social.css';

export const Leaderboard = ({ token, groupId, userId }) => {
  const [leaderboard, setLeaderboard] = useState([]);
  const [period, setPeriod] = useState('daily');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (groupId) {
      fetchLeaderboard();
    }
  }, [groupId, period, token]);

  const fetchLeaderboard = async () => {
    setLoading(true);
    try {
      const response = await axios.get(
        `/api/v1/social/groups/${groupId}/leaderboard`,
        {
          params: { period },
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      setLeaderboard(response.data.entries);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load leaderboard');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="social-loading">Loading leaderboard...</div>;

  return (
    <div className="leaderboard-container">
      <h2>🏅 Leaderboard</h2>

      {error && <div className="social-error">{error}</div>}

      <div className="period-selector">
        {['daily', 'weekly', 'monthly', 'all_time'].map((p) => (
          <button
            key={p}
            onClick={() => setPeriod(p)}
            className={`period-btn ${period === p ? 'active' : ''}`}
          >
            {p.charAt(0).toUpperCase() + p.slice(1)}
          </button>
        ))}
      </div>

      {leaderboard.length === 0 ? (
        <p className="empty-state">No leaderboard data yet.</p>
      ) : (
        <table className="leaderboard-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>User</th>
              <th>Score</th>
              <th>Progress</th>
            </tr>
          </thead>
          <tbody>
            {leaderboard.map((entry, idx) => (
              <tr
                key={entry.id}
                className={entry.user_id === userId ? 'current-user' : ''}
              >
                <td className="rank">
                  {entry.rank === 1 && '🥇'}
                  {entry.rank === 2 && '🥈'}
                  {entry.rank === 3 && '🥉'}
                  {entry.rank > 3 && `#${entry.rank}`}
                </td>
                <td>{entry.user_id}</td>
                <td className="score">{entry.score}</td>
                <td className="progress">
                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{ width: `${entry.progress_pct}%` }}
                    />
                  </div>
                  {entry.progress_pct}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <button onClick={fetchLeaderboard} className="refresh-btn">
        🔄 Refresh
      </button>
    </div>
  );
};
