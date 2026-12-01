// ============================================================================
// frontend/src/components/Social/Achievements.jsx — Achievements UI (Phase 4)
// ============================================================================
/**Achievement badges and progress display.*/

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './Social.css';

export const Achievements = ({ token, userId }) => {
  const [achievements, setAchievements] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchAchievements();
  }, [token]);

  const fetchAchievements = async () => {
    setLoading(true);
    try {
      const response = await axios.get('/api/v1/social/achievements', {
        headers: { Authorization: `Bearer ${token}` },
      });
      setAchievements(response.data.recent_achievements);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load achievements');
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="social-loading">Loading achievements...</div>;

  return (
    <div className="achievements-container">
      <h2>🏆 Achievements</h2>

      {error && <div className="social-error">{error}</div>}

      {achievements.length === 0 ? (
        <p className="empty-state">No achievements earned yet. Start participating!</p>
      ) : (
        <div className="achievements-grid">
          {achievements.map((ach) => (
            <div key={ach.id} className={`achievement-badge ${ach.achievement.rarity}`}>
              <div className="badge-icon">🌟</div>
              <h4>{ach.achievement.name}</h4>
              <p className="badge-description">{ach.achievement.description}</p>
              <p className="earned-date">
                Earned: {new Date(ach.earned_at).toLocaleDateString()}
              </p>
            </div>
          ))}
        </div>
      )}

      <button onClick={fetchAchievements} className="refresh-btn">
        🔄 Refresh
      </button>
    </div>
  );
};
