import React, { useState } from 'react'
import { User, Profile as ProfileType } from '../types/domain'
import { LoadingState } from '../components/LoadingState'

interface ProfileProps {
  user: User | null
  profile: ProfileType | null
  loading: boolean
  onUpdateProfile: (data: Partial<ProfileType>) => void
  onLogout: () => void
}

export const Profile: React.FC<ProfileProps> = ({
  user,
  profile,
  loading,
  onUpdateProfile,
  onLogout,
}) => {
  const [height, setHeight] = useState(profile?.height_cm.toString() || '')
  const [editing, setEditing] = useState(false)

  const handleSaveProfile = () => {
    if (height) {
      onUpdateProfile({
        height_cm: parseFloat(height),
      } as Partial<ProfileType>)
      setEditing(false)
    }
  }

  if (loading) {
    return <LoadingState message="Loading profile..." />
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>👤 Profile</h1>
      </div>

      {/* User Info */}
      <div style={styles.card}>
        <h3 style={styles.cardTitle}>User Information</h3>
        <div style={styles.infoRow}>
          <span style={styles.label}>ID</span>
          <span style={styles.value}>{user?.id.slice(0, 8)}...</span>
        </div>
        <div style={styles.infoRow}>
          <span style={styles.label}>Telegram ID</span>
          <span style={styles.value}>{user?.telegram_id}</span>
        </div>
        {user?.username && (
          <div style={styles.infoRow}>
            <span style={styles.label}>Username</span>
            <span style={styles.value}>@{user.username}</span>
          </div>
        )}
        <div style={styles.infoRow}>
          <span style={styles.label}>Status</span>
          <span style={{ ...styles.value, color: '#27ae60' }}>
            {user?.status}
          </span>
        </div>
      </div>

      {/* Profile Settings */}
      <div style={styles.card}>
        <div style={styles.cardHeader}>
          <h3 style={styles.cardTitle}>Profile Settings</h3>
          <button
            style={styles.editButton}
            onClick={() => setEditing(!editing)}
          >
            {editing ? 'Cancel' : '✏️'}
          </button>
        </div>

        {editing ? (
          <div>
            <div style={styles.formGroup}>
              <label style={styles.label}>Height (cm)</label>
              <input
                type="number"
                value={height}
                onChange={(e) => setHeight(e.target.value)}
                style={styles.input}
              />
            </div>
            <button
              style={styles.saveButton}
              onClick={handleSaveProfile}
            >
              Save Changes
            </button>
          </div>
        ) : (
          <div style={styles.infoRow}>
            <span style={styles.label}>Height</span>
            <span style={styles.value}>
              {profile?.height_cm ? `${profile.height_cm} cm` : 'Not set'}
            </span>
          </div>
        )}

        <div style={styles.infoRow}>
          <span style={styles.label}>Activity Level</span>
          <span style={styles.value}>
            {profile?.activity_level || 'Not set'}
          </span>
        </div>
        <div style={styles.infoRow}>
          <span style={styles.label}>Weight Unit</span>
          <span style={styles.value}>{profile?.weight_unit || 'kg'}</span>
        </div>
      </div>

      {/* Quick Actions */}
      <div style={styles.card}>
        <h3 style={styles.cardTitle}>Quick Actions</h3>
        <button style={styles.actionButton} onClick={() => alert('Settings coming soon')}>
          ⚙️ Settings
        </button>
        <button style={styles.actionButton} onClick={() => alert('Help coming soon')}>
          ❓ Help & Support
        </button>
        <button style={styles.actionButton} onClick={() => alert('Privacy policy coming soon')}>
          🔒 Privacy & Terms
        </button>
      </div>

      {/* Danger Zone */}
      <div style={styles.card}>
        <h3 style={styles.cardTitle}>Danger Zone</h3>
        <button
          style={styles.dangerButton}
          onClick={() => {
            if (confirm('Are you sure you want to logout?')) {
              onLogout()
            }
          }}
        >
          🚪 Logout
        </button>
        <button
          style={styles.dangerButton}
          onClick={() => alert('Account deletion coming soon')}
        >
          🗑️ Delete Account
        </button>
      </div>

      <div style={styles.footer}>
        <p style={styles.versionText}>v1.0.0 • Built with ❤️</p>
      </div>
    </div>
  )
}

const styles = {
  container: {
    padding: '16px',
    paddingBottom: '32px',
  },
  header: {
    marginBottom: '24px',
  },
  title: {
    margin: 0,
    fontSize: '24px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: '8px',
    padding: '16px',
    marginBottom: '16px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  cardTitle: {
    margin: '0 0 12px 0',
    fontSize: '14px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  editButton: {
    backgroundColor: 'transparent',
    border: 'none',
    cursor: 'pointer',
    fontSize: '16px',
  },
  infoRow: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '10px 0',
    borderBottom: '1px solid #ecf0f1',
  },
  label: {
    color: '#999',
    fontSize: '14px',
  },
  value: {
    fontWeight: 'bold' as const,
    color: '#333',
    fontSize: '14px',
  },
  formGroup: {
    marginBottom: '12px',
  },
  input: {
    width: '100%',
    padding: '10px',
    border: '1px solid #ddd',
    borderRadius: '4px',
    fontSize: '14px',
    marginTop: '4px',
    boxSizing: 'border-box' as const,
  },
  saveButton: {
    width: '100%',
    padding: '10px',
    backgroundColor: '#27ae60',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
    marginTop: '8px',
  },
  actionButton: {
    width: '100%',
    padding: '12px',
    backgroundColor: '#3498db',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
    marginBottom: '8px',
    fontSize: '14px',
  },
  dangerButton: {
    width: '100%',
    padding: '12px',
    backgroundColor: '#e74c3c',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
    marginBottom: '8px',
    fontSize: '14px',
  },
  footer: {
    textAlign: 'center' as const,
    marginTop: '32px',
  },
  versionText: {
    color: '#999',
    fontSize: '12px',
    margin: 0,
  },
}
