import React from 'react'
import { DashboardData } from '../types/domain'
import { NutritionBar } from '../components/NutritionBar'
import { LoadingState } from '../components/LoadingState'
import { ErrorState } from '../components/ErrorState'

interface HomeProps {
  dashboard: DashboardData | null
  loading: boolean
  error: string | null
  onRefresh: () => void
}

export const Home: React.FC<HomeProps> = ({
  dashboard,
  loading,
  error,
  onRefresh,
}) => {
  if (loading) {
    return <LoadingState message="Loading dashboard..." />
  }

  if (error) {
    return <ErrorState message={error} onRetry={onRefresh} />
  }

  if (!dashboard) {
    return <ErrorState message="No dashboard data available" onRetry={onRefresh} />
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>📊 Dashboard</h1>
        <div style={styles.date}>
          {new Date(dashboard.date).toLocaleDateString('en-US', {
            weekday: 'long',
            month: 'short',
            day: 'numeric',
          })}
        </div>
      </div>

      <NutritionBar data={dashboard} />

      {dashboard.weight_kg && (
        <div style={styles.card}>
          <div style={styles.cardContent}>
            <span style={styles.label}>Weight</span>
            <span style={styles.weight}>{dashboard.weight_kg} kg</span>
          </div>
          <div style={styles.emoji}>⚖️</div>
        </div>
      )}

      <div style={styles.card}>
        <div style={styles.cardContent}>
          <span style={styles.label}>Water</span>
          <span style={styles.value}>{dashboard.water_ml} ml</span>
        </div>
        <div style={styles.emoji}>💧</div>
      </div>

      {dashboard.ai_insight && (
        <div style={styles.insightCard}>
          <div style={styles.insightHeader}>
            <span>💡 AI Insight</span>
            <span style={styles.confidence}>
              {Math.round(dashboard.ai_insight.confidence * 100)}%
            </span>
          </div>
          <p style={styles.insightText}>{dashboard.ai_insight.text}</p>
        </div>
      )}

      <button style={styles.refreshButton} onClick={onRefresh}>
        🔄 Refresh
      </button>
    </div>
  )
}

const styles = {
  container: {
    padding: '16px',
  },
  header: {
    marginBottom: '24px',
  },
  title: {
    margin: '0 0 8px 0',
    fontSize: '24px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  date: {
    color: '#999',
    fontSize: '14px',
  },
  card: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: '8px',
    padding: '16px',
    marginBottom: '12px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  cardContent: {
    display: 'flex',
    flexDirection: 'column' as const,
  },
  label: {
    fontSize: '12px',
    color: '#999',
    marginBottom: '4px',
  },
  value: {
    fontSize: '18px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  weight: {
    fontSize: '24px',
    fontWeight: 'bold' as const,
    color: '#3498db',
  },
  emoji: {
    fontSize: '32px',
  },
  insightCard: {
    backgroundColor: '#f0f8ff',
    borderRadius: '8px',
    padding: '12px',
    marginBottom: '16px',
    borderLeft: '4px solid #3498db',
  },
  insightHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    marginBottom: '8px',
    fontSize: '14px',
    fontWeight: 'bold' as const,
  },
  confidence: {
    color: '#3498db',
  },
  insightText: {
    margin: 0,
    fontSize: '13px',
    lineHeight: '1.5',
    color: '#333',
  },
  refreshButton: {
    width: '100%',
    padding: '12px',
    backgroundColor: '#3498db',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    fontSize: '16px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
    marginTop: '16px',
  },
}
