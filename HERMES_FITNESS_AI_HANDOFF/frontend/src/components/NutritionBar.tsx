import React from 'react'
import { DashboardData } from '../types/domain'

interface NutritionBarProps {
  data: DashboardData
}

export const NutritionBar: React.FC<NutritionBarProps> = ({ data }) => {
  const { calories, macros } = data

  const caloriePercentage = Math.min(
    (calories.logged / calories.target) * 100,
    100
  )

  return (
    <div style={styles.container}>
      <h3 style={styles.title}>Today's Nutrition</h3>

      {/* Calories */}
      <div style={styles.metric}>
        <div style={styles.metricHeader}>
          <span style={styles.label}>Calories</span>
          <span style={styles.value}>
            {calories.logged} / {calories.target} kcal
          </span>
        </div>
        <div style={styles.barBackground}>
          <div
            style={{
              ...styles.barFill,
              width: `${caloriePercentage}%`,
            }}
          />
        </div>
      </div>

      {/* Macros */}
      <div style={styles.macros}>
        <MacroItem
          label="Protein"
          logged={macros.protein.logged}
          target={macros.protein.target}
          color="#e74c3c"
        />
        <MacroItem
          label="Fat"
          logged={macros.fat.logged}
          target={macros.fat.target}
          color="#f39c12"
        />
        <MacroItem
          label="Carbs"
          logged={macros.carbs.logged}
          target={macros.carbs.target}
          color="#3498db"
        />
      </div>
    </div>
  )
}

interface MacroItemProps {
  label: string
  logged: number
  target: number
  color: string
}

const MacroItem: React.FC<MacroItemProps> = ({ label, logged, target, color }) => {
  const percentage = Math.min((logged / target) * 100, 100)

  return (
    <div style={styles.macroItem}>
      <div style={styles.macroLabel}>{label}</div>
      <div style={styles.macroValue}>
        {logged}g / {target}g
      </div>
      <div style={styles.barBackground}>
        <div
          style={{
            ...styles.barFill,
            backgroundColor: color,
            width: `${percentage}%`,
          }}
        />
      </div>
    </div>
  )
}

const styles = {
  container: {
    backgroundColor: '#fff',
    borderRadius: '8px',
    padding: '16px',
    marginBottom: '16px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  title: {
    margin: '0 0 16px 0',
    fontSize: '16px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  metric: {
    marginBottom: '16px',
  },
  metricHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    marginBottom: '8px',
    fontSize: '14px',
  },
  label: {
    color: '#666',
  },
  value: {
    fontWeight: 'bold' as const,
    color: '#333',
  },
  barBackground: {
    backgroundColor: '#ecf0f1',
    borderRadius: '4px',
    height: '8px',
    overflow: 'hidden' as const,
  },
  barFill: {
    backgroundColor: '#3498db',
    height: '100%',
    transition: 'width 0.3s ease',
  },
  macros: {
    display: 'grid',
    gridTemplateColumns: 'repeat(3, 1fr)',
    gap: '12px',
    marginTop: '16px',
  },
  macroItem: {
    padding: '12px',
    backgroundColor: '#f8f9fa',
    borderRadius: '6px',
  },
  macroLabel: {
    fontSize: '12px',
    color: '#666',
    marginBottom: '4px',
  },
  macroValue: {
    fontSize: '13px',
    fontWeight: 'bold' as const,
    color: '#333',
    marginBottom: '8px',
  },
}
