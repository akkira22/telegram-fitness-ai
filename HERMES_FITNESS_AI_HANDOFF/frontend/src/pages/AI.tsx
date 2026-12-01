import React, { useState } from 'react'
import { LoadingState } from '../components/LoadingState'

interface AIProps {
  loading: boolean
  onSendMessage: (message: string) => void
}

interface Message {
  id: string
  type: 'user' | 'ai'
  text: string
  timestamp: Date
}

export const AI: React.FC<AIProps> = ({ loading, onSendMessage }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'ai',
      text: "👋 Hi! I'm your AI nutrition coach. Tell me about your nutrition goals or ask for advice!",
      timestamp: new Date(),
    },
  ])
  const [input, setInput] = useState('')

  const handleSend = () => {
    if (input.trim()) {
      const userMsg: Message = {
        id: Date.now().toString(),
        type: 'user',
        text: input,
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, userMsg])
      onSendMessage(input)
      setInput('')

      // Simulate AI response
      setTimeout(() => {
        const aiMsg: Message = {
          id: (Date.now() + 1).toString(),
          type: 'ai',
          text: `I see you said: "${input}". This is a demo response. In production, this will be your personalized AI coach!`,
          timestamp: new Date(),
        }
        setMessages((prev) => [...prev, aiMsg])
      }, 500)
    }
  }

  if (loading) {
    return <LoadingState message="Loading AI coach..." />
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>🤖 AI Coach</h1>
      </div>

      <div style={styles.chat}>
        {messages.map((msg) => (
          <div
            key={msg.id}
            style={{
              ...styles.messageWrapper,
              justifyContent: msg.type === 'user' ? 'flex-end' : 'flex-start',
            }}
          >
            <div
              style={{
                ...styles.message,
                ...(msg.type === 'user'
                  ? styles.userMessage
                  : styles.aiMessage),
              }}
            >
              <p style={styles.messageText}>{msg.text}</p>
              <span style={styles.timestamp}>
                {msg.timestamp.toLocaleTimeString('en-US', {
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            </div>
          </div>
        ))}
      </div>

      <div style={styles.inputArea}>
        <input
          type="text"
          placeholder="Ask me anything..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => {
            if (e.key === 'Enter') {
              handleSend()
            }
          }}
          style={styles.input}
        />
        <button style={styles.sendButton} onClick={handleSend}>
          ➤
        </button>
      </div>
    </div>
  )
}

const styles = {
  container: {
    padding: '16px',
    display: 'flex',
    flexDirection: 'column' as const,
    height: 'calc(100vh - 100px)',
  },
  header: {
    marginBottom: '16px',
  },
  title: {
    margin: 0,
    fontSize: '24px',
    fontWeight: 'bold' as const,
    color: '#333',
  },
  chat: {
    flex: 1,
    overflowY: 'auto' as const,
    marginBottom: '16px',
    paddingRight: '8px',
  },
  messageWrapper: {
    display: 'flex',
    marginBottom: '12px',
  },
  message: {
    maxWidth: '80%',
    padding: '12px',
    borderRadius: '8px',
    wordWrap: 'break-word' as const,
  },
  userMessage: {
    backgroundColor: '#3498db',
    color: 'white',
  },
  aiMessage: {
    backgroundColor: '#f0f0f0',
    color: '#333',
  },
  messageText: {
    margin: '0 0 4px 0',
    fontSize: '14px',
    lineHeight: '1.4',
  },
  timestamp: {
    fontSize: '11px',
    opacity: 0.7,
  },
  inputArea: {
    display: 'flex',
    gap: '8px',
  },
  input: {
    flex: 1,
    padding: '10px',
    border: '1px solid #ddd',
    borderRadius: '8px',
    fontSize: '14px',
  },
  sendButton: {
    padding: '10px 16px',
    backgroundColor: '#27ae60',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    fontWeight: 'bold' as const,
    cursor: 'pointer',
  },
}
