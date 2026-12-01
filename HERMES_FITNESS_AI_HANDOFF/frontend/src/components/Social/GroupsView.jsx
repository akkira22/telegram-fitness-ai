// ============================================================================
// frontend/src/components/Social/GroupsView.jsx — Groups UI (Phase 4)
// ============================================================================
/**Challenge groups and group management UI.*/

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './Social.css';

export const GroupsView = ({ token, userId }) => {
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    challenge_type: 'steps',
    start_date: '',
    end_date: '',
  });

  useEffect(() => {
    fetchGroups();
  }, [token]);

  const fetchGroups = async () => {
    setLoading(true);
    try {
      const response = await axios.get('/api/v1/social/groups', {
        headers: { Authorization: `Bearer ${token}` },
      });
      setGroups(response.data.groups);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load groups');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateGroup = async () => {
    try {
      const payload = {
        ...formData,
        start_date: new Date(formData.start_date).toISOString(),
        end_date: new Date(formData.end_date).toISOString(),
      };

      await axios.post('/api/v1/social/groups', payload, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setShowCreate(false);
      setFormData({
        name: '',
        description: '',
        challenge_type: 'steps',
        start_date: '',
        end_date: '',
      });
      fetchGroups();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create group');
    }
  };

  const handleJoinGroup = async (groupId) => {
    try {
      await axios.post(`/api/v1/social/groups/${groupId}/join`, {}, {
        headers: { Authorization: `Bearer ${token}` },
      });
      fetchGroups();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to join group');
    }
  };

  if (loading) return <div className="social-loading">Loading groups...</div>;

  return (
    <div className="groups-container">
      <h2>🏆 Challenge Groups</h2>

      {error && <div className="social-error">{error}</div>}

      <button
        onClick={() => setShowCreate(!showCreate)}
        className="create-group-btn"
      >
        🆕 Create Group
      </button>

      {showCreate && (
        <div className="create-group-form">
          <input
            type="text"
            placeholder="Group name"
            value={formData.name}
            onChange={(e) =>
              setFormData({ ...formData, name: e.target.value })
            }
          />
          <textarea
            placeholder="Description"
            value={formData.description}
            onChange={(e) =>
              setFormData({ ...formData, description: e.target.value })
            }
          />
          <select
            value={formData.challenge_type}
            onChange={(e) =>
              setFormData({ ...formData, challenge_type: e.target.value })
            }
          >
            <option value="steps">Steps</option>
            <option value="calories">Calories</option>
            <option value="weight_loss">Weight Loss</option>
            <option value="workout_days">Workout Days</option>
          </select>
          <input
            type="datetime-local"
            value={formData.start_date}
            onChange={(e) =>
              setFormData({ ...formData, start_date: e.target.value })
            }
          />
          <input
            type="datetime-local"
            value={formData.end_date}
            onChange={(e) =>
              setFormData({ ...formData, end_date: e.target.value })
            }
          />
          <button onClick={handleCreateGroup} className="submit-btn">
            ✅ Create
          </button>
        </div>
      )}

      {groups.length === 0 ? (
        <p className="empty-state">No groups available.</p>
      ) : (
        <div className="groups-grid">
          {groups.map((group) => (
            <div key={group.id} className="group-card">
              <h3>{group.name}</h3>
              <p className="group-type">Type: {group.challenge_type}</p>
              <p className="group-description">{group.description}</p>
              <p className="group-members">Members: {group.members?.length || 0}</p>
              <button
                onClick={() => handleJoinGroup(group.id)}
                className="join-btn"
              >
                📌 Join
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
