import React, { useState } from 'react'
import { FoodEntry } from '../components/FoodEntry'
import { LoadingState } from '../components/LoadingState'
import { FoodEntry as FoodEntryType } from '../types/domain'

interface NutritionProps {
  entries: FoodEntryType[]
  loading: boolean
  onAddFood: () => void
  onAnalyzeImage: () => void
}

export const Nutrition: React.FC<NutritionProps> = ({
  entries,
  loading,
  onAddFood,
  onAnalyzeImage,
}) => {
  const [selectedMeal, setSelectedMeal] = useState<string | null>(null)

  if (loading) {
    return <LoadingState message="Loading food diary..." />
  }

  const mealTypes = ['breakfast', 'lunch', 'dinner', 'snack']
  const entriesByMeal = mealTypes.map((meal) => ({
    type: meal,
    entries: entries.filter((e) => e.meal_type === meal),
  }))

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>🍽️ Food Diary</h1>
        <div style={styles.buttons}>
          <button style={styles.buttonPrimary} onClick={onAnalyzeImage}>
            📷 Scan
          </button>
          <button style={styles.buttonSecondary} onClick={onAddFood}>
            ➕ Add
          </button>
        </div>
      </div>

      {entries.length === 0 ? (
        <div style={styles.empty}>
          <div style={styles.emptyEmoji}>🥗</div>
          <p style={styles.emptyText}>No food logged yet</p>
          <p style={styles.emptySubtext}>Add your first meal to get started!</p>
        </div>
      ) : (
        <div>
          {entriesByMeal.map(({ type, entries: mealEntries }) => (
            <div key={type}>
              {mealEntries.length > 0 && (
                <>
                  <h3
                    style={styles.mealHeader}
                    onClick={() =>
                      setSelectedMeal(selectedMeal === type ? null : type)
                    }
                  >
                    <span>
                      {type.charAt(0).toUpperCase() + type.slice(1)} (
                      {mealEntries.length})
                    </span>
                    <span>{selectedMeal === type ? '▼' : '▶'}</span>
                  </h3>
                  {selectedMeal === type && (
                    <div>
                      {mealEntries.map((entry) => (
                        <FoodEntry key={entry.id} entry={entry} />
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          ))}
        </div>
      )}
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
    margin: '0 0 16px 0',
    fontSize: '24px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  buttons: {
    display: 'grid',
    gridTemplateColumns: 'repeat(2, 1fr)',
    gap: '8px',
  },
  buttonPrimary: {
    padding: '12px',
    backgroundColor: '#3498db',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
  },
  buttonSecondary: {
    padding: '12px',
    backgroundColor: '#27ae60',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
  },
  mealHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '12px 16px',
    backgroundColor: '#f8f9fa',
    borderRadius: '8px',
    marginBottom: '12px',
    marginTop: '16px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
    color: '#333',
    fontSize: '14px',
  },
  empty: {
    textAlign: 'center' as const,
    padding: '40px 20px',
  },
  emptyEmoji: {
    fontSize: '64px',
    marginBottom: '16px',
  },
  emptyText: {
    fontSize: '16px',
    fontWeight: 'bold' as const,
    color: '#333',
    margin: '0 0 8px 0',
  },
  emptySubtext: {
    fontSize: '14px',
    color: '#999',
    margin: 0,
  },
}
