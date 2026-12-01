import React from 'react'
import { FoodEntry as FoodEntryType } from '../types/domain'

interface FoodEntryProps {
  entry: FoodEntryType
  onDelete?: (id: string) => void
}

export const FoodEntry: React.FC<FoodEntryProps> = ({ entry, onDelete }) => {
  const sourceEmoji = {
    manual: '✋',
    ai_vision: '📷',
    ai_text: '📝',
  }[entry.source_type] || '📋'

  const mealEmoji = {
    breakfast: '🌅',
    lunch: '☀️',
    dinner: '🌙',
    snack: '🍿',
  }[entry.meal_type] || '🍽️'

  const totalNutrients = entry.items.reduce(
    (acc, item) => {
      if (item.nutrients) {
        return {
          calories: acc.calories + item.nutrients.calories,
          protein_g: acc.protein_g + item.nutrients.protein_g,
          fat_g: acc.fat_g + item.nutrients.fat_g,
          carbs_g: acc.carbs_g + item.nutrients.carbs_g,
        }
      }
      return acc
    },
    { calories: 0, protein_g: 0, fat_g: 0, carbs_g: 0 }
  )

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.headerLeft}>
          <span style={styles.emoji}>{mealEmoji}</span>
          <div>
            <div style={styles.mealType}>
              {entry.meal_type.charAt(0).toUpperCase() + entry.meal_type.slice(1)}
            </div>
            <div style={styles.time}>
              {new Date(entry.eaten_at).toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
              })}
            </div>
          </div>
        </div>
        <div style={styles.source}>{sourceEmoji}</div>
      </div>

      <div style={styles.items}>
        {entry.items.map((item, idx) => (
          <div key={idx} style={styles.item}>
            <div style={styles.itemName}>{item.food_name}</div>
            <div style={styles.itemPortion}>
              {item.portion_value} {item.portion_unit}
            </div>
          </div>
        ))}
      </div>

      <div style={styles.nutrients}>
        <div style={styles.nutrient}>
          <span style={styles.nutrientLabel}>Calories</span>
          <span style={styles.nutrientValue}>{Math.round(totalNutrients.calories)}</span>
        </div>
        <div style={styles.nutrient}>
          <span style={styles.nutrientLabel}>P</span>
          <span style={styles.nutrientValue}>
            {totalNutrients.protein_g.toFixed(1)}g
          </span>
        </div>
        <div style={styles.nutrient}>
          <span style={styles.nutrientLabel}>F</span>
          <span style={styles.nutrientValue}>
            {totalNutrients.fat_g.toFixed(1)}g
          </span>
        </div>
        <div style={styles.nutrient}>
          <span style={styles.nutrientLabel}>C</span>
          <span style={styles.nutrientValue}>
            {totalNutrients.carbs_g.toFixed(1)}g
          </span>
        </div>
      </div>

      {onDelete && (
        <button
          style={styles.deleteButton}
          onClick={() => onDelete(entry.id)}
          title="Delete entry"
        >
          ✕
        </button>
      )}
    </div>
  )
}

const styles = {
  container: {
    backgroundColor: '#fff',
    borderRadius: '8px',
    padding: '12px',
    marginBottom: '12px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
    position: 'relative' as const,
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '12px',
  },
  headerLeft: {
    display: 'flex',
    gap: '12px',
    alignItems: 'center',
  },
  emoji: {
    fontSize: '24px',
  },
  mealType: {
    fontSize: '14px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  time: {
    fontSize: '12px',
    color: '#999',
  },
  source: {
    fontSize: '16px',
    opacity: 0.6,
  },
  items: {
    marginBottom: '12px',
  },
  item: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '13px',
    marginBottom: '6px',
    paddingLeft: '12px',
  },
  itemName: {
    color: '#333',
  },
  itemPortion: {
    color: '#999',
  },
  nutrients: {
    display: 'grid',
    gridTemplateColumns: 'repeat(4, 1fr)',
    gap: '8px',
    paddingTop: '8px',
    borderTop: '1px solid #ecf0f1',
  },
  nutrient: {
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
  },
  nutrientLabel: {
    fontSize: '11px',
    color: '#999',
    marginBottom: '2px',
  },
  nutrientValue: {
    fontSize: '12px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  deleteButton: {
    position: 'absolute' as const,
    top: '8px',
    right: '8px',
    backgroundColor: '#e74c3c',
    color: 'white',
    border: 'none',
    borderRadius: '50%',
    width: '24px',
    height: '24px',
    cursor: 'pointer',
    fontSize: '12px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
}
