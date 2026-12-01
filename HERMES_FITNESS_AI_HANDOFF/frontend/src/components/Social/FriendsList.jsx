// ============================================================================
// frontend/src/components/Social/FriendsList.jsx — Friends UI (Phase 4)
// ============================================================================
/**Friend connections and friend management UI.*/

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './Social.css';

export const FriendsList = ({ token, userId }) => {
  const [friends, setFriends] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchFriends();
  }, [token]);

  const fetchFriends = async () => {
    setLoading(true);
    try {
      const response = await axios.get('/api/v1/social/friends', {
        headers: { Authorization: `Bearer ${token}` },
      });
      setFriends(response.data.friends);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load friends');
      setFriends([]);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="social-loading">Loading friends...</div>;
  if (error) return <div className="social-error">{error}</div>;

  return (
    <div className="friends-container">
      <h2>👥 Friends</h2>
      {friends.length === 0 ? (
        <p className="empty-state">No friends yet. Connect with others!</p>
      ) : (
        <ul className="friends-list">
          {friends.map((friend) => (
            <li key={friend.id} className="friend-item">
              <span className="friend-id">{friend.friend_id}</span>
              <span className={`friend-status ${friend.status}`}>
                {friend.status === 'accepted' ? '✓' : '⏳'}
              </span>
            </li>
          ))}
        </ul>
      )}
      <button onClick={fetchFriends} className="refresh-btn">🔄 Refresh</button>
    </div>
  );
};
