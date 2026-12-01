import React, { useState } from 'react'
import { Stats } from '../types/domain'
import { LoadingState } from '../components/LoadingState'

interface ProgressProps {
  stats: Stats | null
  loading: boolean
  onLogWeight: (weight: number) => void
  onRefresh: () => void
}

export const Progress: React.FC<ProgressProps> = ({
  stats,
  loading,
  onLogWeight,
  onRefresh,
}) => {
  const [weight, setWeight] = useState('')
  const [period, setPeriod] = useState<'week' | 'month' | 'all'>('week')

  const handleSubmit = () => {
    if (weight) {
      onLogWeight(parseFloat(weight))
      setWeight('')
    }
  }

  if (loading) {
    return <LoadingState message="Loading progress..." />
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>📈 Progress</h1>
      </div>

      {/* Log Weight Section */}
      <div style={styles.card}>
        <h3 style={styles.cardTitle}>⚖️ Log Weight</h3>
        <div style={styles.inputGroup}>
          <input
            type="number"
            placeholder="Weight (kg)"
            value={weight}
            onChange={(e) => setWeight(e.target.value)}
            style={styles.input}
            step="0.1"
          />
          <button style={styles.addButton} onClick={handleSubmit}>
            Log
          </button>
        </div>
      </div>

      {/* Period Selector */}
      <div style={styles.periodSelector}>
        {(['week', 'month', 'all'] as const).map((p) => (
          <button
            key={p}
            style={{
              ...styles.periodButton,
              ...(period === p ? styles.periodButtonActive : {}),
            }}
            onClick={() => setPeriod(p)}
          >
            {p.charAt(0).toUpperCase() + p.slice(1)}
          </button>
        ))}
      </div>

      {stats && (
        <div>
          {/* Weight Trend */}
          {stats.weight_trend && (
            <div style={styles.card}>
              <h3 style={styles.cardTitle}>Weight Trend</h3>
              <div style={styles.trendRow}>
                <div style={styles.trendItem}>
                  <span style={styles.trendLabel}>Start</span>
                  <span style={styles.trendValue}>
                    {stats.weight_trend.start} kg
                  </span>
                </div>
                <div style={styles.trendArrow}>→</div>
                <div style={styles.trendItem}>
                  <span style={styles.trendLabel}>End</span>
                  <span style={styles.trendValue}>{stats.weight_trend.end} kg</span>
                </div>
              </div>
              <div
                style={{
                  ...styles.trendChange,
                  color:
                    stats.weight_trend.change_kg < 0 ? '#27ae60' : '#e74c3c',
                }}
              >
                {stats.weight_trend.change_kg > 0 ? '+' : ''}
                {stats.weight_trend.change_kg.toFixed(1)} kg
              </div>
            </div>
          )}

          {/* Stats Summary */}
          <div style={styles.statsGrid}>
            <div style={styles.statCard}>
              <div style={styles.statLabel}>Avg Calories</div>
              <div style={styles.statValue}>
                {Math.round(stats.avg_calories)}
              </div>
            </div>
            <div style={styles.statCard}>
              <div style={styles.statLabel}>Adherence</div>
              <div style={styles.statValue}>{stats.adherence_pct}%</div>
            </div>
          </div>

          {/* Macros */}
          <div style={styles.card}>
            <h3 style={styles.cardTitle}>Avg Macros</h3>
            <div style={styles.macroList}>
              <div style={styles.macroRow}>
                <span style={styles.macroLabel}>Protein</span>
                <span style={styles.macroValue}>
                  {stats.avg_macros.protein_g.toFixed(1)}g
                </span>
              </div>
              <div style={styles.macroRow}>
                <span style={styles.macroLabel}>Fat</span>
                <span style={styles.macroValue}>
                  {stats.avg_macros.fat_g.toFixed(1)}g
                </span>
              </div>
              <div style={styles.macroRow}>
                <span style={styles.macroLabel}>Carbs</span>
                <span style={styles.macroValue}>
                  {stats.avg_macros.carbs_g.toFixed(1)}g
                </span>
              </div>
            </div>
          </div>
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
  cardTitle: {
    margin: '0 0 12px 0',
    fontSize: '14px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  inputGroup: {
    display: 'flex',
    gap: '8px',
  },
  input: {
    flex: 1,
    padding: '10px',
    border: '1px solid #ddd',
    borderRadius: '4px',
    fontSize: '14px',
  },
  addButton: {
    padding: '10px 16px',
    backgroundColor: '#27ae60',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
  },
  periodSelector: {
    display: 'flex',
    gap: '8px',
    marginBottom: '16px',
  },
  periodButton: {
    flex: 1,
    padding: '10px',
    backgroundColor: '#f0f0f0',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    fontSize: '12px',
    fontWeight: 'bold' as const,
  },
  periodButtonActive: {
    backgroundColor: '#3498db',
    color: 'white',
  },
  trendRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '12px',
  },
  trendItem: {
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
  },
  trendLabel: {
    fontSize: '12px',
    color: '#999',
    marginBottom: '4px',
  },
  trendValue: {
    fontSize: '16px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  trendArrow: {
    fontSize: '20px',
    color: '#ccc',
  },
  trendChange: {
    fontSize: '16px',
    fontWeight: 'bold' as const,
    textAlign: 'center' as const,
  },
  statsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(2, 1fr)',
    gap: '12px',
    marginBottom: '16px',
  },
  statCard: {
    backgroundColor: '#f8f9fa',
    borderRadius: '8px',
    padding: '12px',
    textAlign: 'center' as const,
  },
  statLabel: {
    fontSize: '12px',
    color: '#999',
    marginBottom: '4px',
  },
  statValue: {
    fontSize: '18px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  macroList: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '8px',
  },
  macroRow: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '8px 0',
    borderBottom: '1px solid #ecf0f1',
  },
  macroLabel: {
    color: '#666',
    fontSize: '14px',
  },
  macroValue: {
    fontWeight: 'bold' as const,
    color: '#333',
    fontSize: '14px',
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
