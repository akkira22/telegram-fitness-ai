import React, { useState, useEffect } from 'react'
import { useAuth } from './hooks/useAuth'
import { useDashboard } from './hooks/useDashboard'
import { useFoodAnalysis } from './hooks/useFoodAnalysis'
import { Home } from './pages/Home'
import { Nutrition } from './pages/Nutrition'
import { Progress } from './pages/Progress'
import { AI } from './pages/AI'
import { Profile } from './pages/Profile'
import { LoadingState } from './components/LoadingState'
import { ErrorState } from './components/ErrorState'
import { apiClient } from './api/client'

type Page = 'home' | 'nutrition' | 'progress' | 'ai' | 'profile'

export default function App() {
  const { user, loading: authLoading, error: authError, logout } = useAuth()
  const { dashboard, loading: dashboardLoading, error: dashboardError, refresh: refreshDashboard } = useDashboard()
  const { analyzeImage, parseText, loading: aiLoading } = useFoodAnalysis()
  const [currentPage, setCurrentPage] = useState<Page>('home')
  const [stats, setStats] = useState(null)
  const [foodEntries, setFoodEntries] = useState([])
  const [userProfile, setUserProfile] = useState(null)

  // Fetch user profile
  useEffect(() => {
    if (user) {
      apiClient.getMe()
        .then((res) => setUserProfile(res.data?.profile))
        .catch((err) => console.error('Failed to fetch profile:', err))
    }
  }, [user])

  // Fetch food entries
  useEffect(() => {
    if (user) {
      const today = new Date().toISOString().split('T')[0]
      apiClient.getFoodEntries(today, today)
        .then((res) => setFoodEntries(res.data || []))
        .catch((err) => console.error('Failed to fetch food entries:', err))
    }
  }, [user])

  // Fetch stats
  useEffect(() => {
    if (user) {
      apiClient.getStats('week')
        .then((res) => setStats(res.data))
        .catch((err) => console.error('Failed to fetch stats:', err))
    }
  }, [user])

  const handleLogWeight = (weight: number) => {
    apiClient.logWeight(weight)
      .then(() => {
        refreshDashboard()
        alert('Weight logged successfully!')
      })
      .catch((err) => alert(`Failed to log weight: ${err.message}`))
  }

  const handleAnalyzeImage = () => {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = 'image/*'
    input.onchange = async (e: any) => {
      const file = e.target.files[0]
      if (file) {
        const reader = new FileReader()
        reader.onload = async (event: any) => {
          try {
            const base64 = event.target.result.split(',')[1]
            const jobId = await analyzeImage(base64)
            alert(`Image uploaded! Job ID: ${jobId}`)
          } catch (err: any) {
            alert(`Failed to analyze image: ${err.message}`)
          }
        }
        reader.readAsDataURL(file)
      }
    }
    input.click()
  }

  const handleAddFood = () => {
    const text = prompt('Enter food description (e.g., "oatmeal 70g, milk 200ml"):')
    if (text) {
      parseText(text)
        .then((result) => {
          alert(`Parsed: ${JSON.stringify(result)}`)
          // In production, would add this to food entries
        })
        .catch((err) => alert(`Failed to parse food: ${err.message}`))
    }
  }

  const handleUpdateProfile = (data: any) => {
    apiClient.updateProfile(data)
      .then(() => {
        setUserProfile({ ...userProfile, ...data })
        alert('Profile updated successfully!')
      })
      .catch((err) => alert(`Failed to update profile: ${err.message}`))
  }

  // Loading states
  if (authLoading) {
    return <LoadingState message="Authenticating..." />
  }

  if (authError) {
    return <ErrorState message={authError} onRetry={() => window.location.reload()} />
  }

  if (!user) {
    return <ErrorState message="Not authenticated" onRetry={() => window.location.reload()} />
  }

  return (
    <div style={styles.app}>
      <div style={styles.mainContent}>
        {currentPage === 'home' && (
          <Home
            dashboard={dashboard}
            loading={dashboardLoading}
            error={dashboardError}
            onRefresh={refreshDashboard}
          />
        )}

        {currentPage === 'nutrition' && (
          <Nutrition
            entries={foodEntries}
            loading={aiLoading}
            onAddFood={handleAddFood}
            onAnalyzeImage={handleAnalyzeImage}
          />
        )}

        {currentPage === 'progress' && (
          <Progress
            stats={stats}
            loading={false}
            onLogWeight={handleLogWeight}
            onRefresh={() => {
              refreshDashboard()
              // Refresh stats
              apiClient.getStats('week')
                .then((res) => setStats(res.data))
                .catch(console.error)
            }}
          />
        )}

        {currentPage === 'ai' && (
          <AI
            loading={aiLoading}
            onSendMessage={(msg) => console.log('Message:', msg)}
          />
        )}

        {currentPage === 'profile' && (
          <Profile
            user={user}
            profile={userProfile}
            loading={false}
            onUpdateProfile={handleUpdateProfile}
            onLogout={logout}
          />
        )}
      </div>

      {/* Bottom Navigation */}
      <div style={styles.navigation}>
        <NavButton
          icon="📊"
          label="Home"
          active={currentPage === 'home'}
          onClick={() => setCurrentPage('home')}
        />
        <NavButton
          icon="🍽️"
          label="Food"
          active={currentPage === 'nutrition'}
          onClick={() => setCurrentPage('nutrition')}
        />
        <NavButton
          icon="📈"
          label="Progress"
          active={currentPage === 'progress'}
          onClick={() => setCurrentPage('progress')}
        />
        <NavButton
          icon="🤖"
          label="AI"
          active={currentPage === 'ai'}
          onClick={() => setCurrentPage('ai')}
        />
        <NavButton
          icon="👤"
          label="Profile"
          active={currentPage === 'profile'}
          onClick={() => setCurrentPage('profile')}
        />
      </div>
    </div>
  )
}

interface NavButtonProps {
  icon: string
  label: string
  active: boolean
  onClick: () => void
}

const NavButton: React.FC<NavButtonProps> = ({ icon, label, active, onClick }) => (
  <button
    style={{
      ...styles.navButton,
      ...(active ? styles.navButtonActive : {}),
    }}
    onClick={onClick}
    title={label}
  >
    <div style={styles.navIcon}>{icon}</div>
    <div style={styles.navLabel}>{label}</div>
  </button>
)

const styles = {
  app: {
    display: 'flex',
    flexDirection: 'column' as const,
    height: '100vh',
    backgroundColor: '#f5f5f5',
  },
  mainContent: {
    flex: 1,
    overflowY: 'auto' as const,
    paddingBottom: '80px',
  },
  navigation: {
    display: 'grid',
    gridTemplateColumns: 'repeat(5, 1fr)',
    backgroundColor: '#fff',
    borderTop: '1px solid #eee',
    position: 'fixed' as const,
    bottom: 0,
    left: 0,
    right: 0,
    gap: '0',
    boxShadow: '0 -1px 3px rgba(0,0,0,0.1)',
  },
  navButton: {
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
    justifyContent: 'center',
    padding: '8px 4px',
    backgroundColor: 'transparent',
    border: 'none',
    cursor: 'pointer',
    color: '#999',
    fontSize: '11px',
    minHeight: '64px',
  },
  navButtonActive: {
    color: '#3498db',
    backgroundColor: '#f0f8ff',
  },
  navIcon: {
    fontSize: '24px',
    marginBottom: '4px',
  },
  navLabel: {
    fontSize: '11px',
    fontWeight: 'bold' as const,
  },
}
