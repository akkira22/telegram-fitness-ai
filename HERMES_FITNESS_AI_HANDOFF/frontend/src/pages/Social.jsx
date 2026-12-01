// ============================================================================
// frontend/src/pages/Social.jsx — Social Dashboard Page (Phase 4)
// ============================================================================
/**Main social features page with tabs for all social components.*/

import React, { useState } from 'react';
import { Leaderboard } from '../components/Social/Leaderboard';
import { FriendsList } from '../components/Social/FriendsList';
import { GroupsView } from '../components/Social/GroupsView';
import { Achievements } from '../components/Social/Achievements';
import './Social.css';

export const SocialPage = ({ token, userId }) => {
  const [activeTab, setActiveTab] = useState('dashboard');

  const tabs = [
    { id: 'dashboard', label: '📱 Dashboard', icon: '📱' },
    { id: 'friends', label: '👥 Friends', icon: '👥' },
    { id: 'groups', label: '🏆 Groups', icon: '🏆' },
    { id: 'leaderboard', label: '🏅 Leaderboard', icon: '🏅' },
    { id: 'achievements', label: '🌟 Achievements', icon: '🌟' },
  ];

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard':
        return (
          <div className="dashboard-overview">
            <h2>📱 Social Dashboard</h2>
            <div className="stats-grid">
              <div className="stat-card">
                <h3>👥 Friends</h3>
                <p className="stat-value">0</p>
              </div>
              <div className="stat-card">
                <h3>🏆 Groups</h3>
                <p className="stat-value">0</p>
              </div>
              <div className="stat-card">
                <h3>🌟 Achievements</h3>
                <p className="stat-value">0</p>
              </div>
              <div className="stat-card">
                <h3>🏅 Top Rank</h3>
                <p className="stat-value">—</p>
              </div>
            </div>
          </div>
        );

      case 'friends':
        return <FriendsList token={token} userId={userId} />;

      case 'groups':
        return <GroupsView token={token} userId={userId} />;

      case 'leaderboard':
        return <Leaderboard token={token} groupId={null} userId={userId} />;

      case 'achievements':
        return <Achievements token={token} userId={userId} />;

      default:
        return null;
    }
  };

  return (
    <div className="social-page">
      <div className="tab-navigation">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`tab-button ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
            title={tab.label}
          >
            <span className="tab-icon">{tab.icon}</span>
            <span className="tab-label">{tab.label}</span>
          </button>
        ))}
      </div>

      <div className="tab-content">{renderContent()}</div>
    </div>
  );
};

export default SocialPage;
