import React from 'react'

interface ErrorStateProps {
  message: string
  onRetry?: () => void
}

export const ErrorState: React.FC<ErrorStateProps> = ({ message, onRetry }) => (
  <div style={styles.container}>
    <div style={styles.icon}>⚠️</div>
    <p style={styles.message}>{message}</p>
    {onRetry && (
      <button style={styles.button} onClick={onRetry}>
        Retry
      </button>
    )}
  </div>
)

const styles = {
  container: {
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
    justifyContent: 'center',
    padding: '40px 20px',
    minHeight: '200px',
  },
  icon: {
    fontSize: '48px',
    marginBottom: '16px',
  },
  message: {
    color: '#e74c3c',
    fontSize: '14px',
    textAlign: 'center' as const,
    margin: '0 0 16px 0',
  },
  button: {
    padding: '8px 24px',
    backgroundColor: '#3498db',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: 'bold' as const,
  },
}
