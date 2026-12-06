import React, { useState } from 'react'
import { intelligenceApi } from '../api/services.js'

function renderInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={idx}
          style={{ background: '#f5efff', padding: '1px 5px', borderRadius: 4, fontSize: '0.92em' }}
        >
          {part.slice(1, -1)}
        </code>
      )
    }
    return part
  })
}

function renderMarkdown(text) {
  if (!text) return null
  const blocks = text.split(/(```[\s\S]*?```)/g)
  return blocks.map((block, bIdx) => {
    if (block.startsWith('```') && block.endsWith('```')) {
      const code = block.replace(/^```[^\n]*\n?/, '').replace(/```$/, '')
      return (
        <pre
          key={bIdx}
          style={{
            background: '#f5efff',
            padding: '8px 10px',
            borderRadius: 8,
            overflowX: 'auto',
            fontSize: 12,
            margin: '6px 0',
          }}
        >
          <code>{code}</code>
        </pre>
      )
    }
    return block.split('\n').map((line, lIdx) => {
      const trimmed = line.trim()
      if (!trimmed) return <div key={`${bIdx}-${lIdx}`} style={{ height: 6 }} />
      if (trimmed.startsWith('### ')) {
        return <h4 key={`${bIdx}-${lIdx}`} style={{ margin: '8px 0 4px', fontSize: 13 }}>{renderInline(trimmed.slice(4))}</h4>
      }
      if (trimmed.startsWith('## ')) {
        return <h3 key={`${bIdx}-${lIdx}`} style={{ margin: '8px 0 4px', fontSize: 14 }}>{renderInline(trimmed.slice(3))}</h3>
      }
      if (trimmed.startsWith('# ')) {
        return <h3 key={`${bIdx}-${lIdx}`} style={{ margin: '8px 0 4px', fontSize: 15 }}>{renderInline(trimmed.slice(2))}</h3>
      }
      if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
        return (
          <div key={`${bIdx}-${lIdx}`} style={{ paddingLeft: 12 }}>
            • {renderInline(trimmed.slice(2))}
          </div>
        )
      }
      return <div key={`${bIdx}-${lIdx}`}>{renderInline(trimmed)}</div>
    })
  })
}

export default function ChatWithEcho() {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [messages, setMessages] = useState([
    {
      role: 'bot',
      text: "Hello! I'm ECHO. Ask a question to search your organization's indexed engineering documents.",
      sources: [],
    },
  ])

  const handleSend = async (e) => {
    e.preventDefault()
    const trimmed = input.trim()
    if (!trimmed || loading) return

    setError('')
    setMessages((prev) => [...prev, { role: 'user', text: trimmed, sources: [] }])
    setInput('')
    setLoading(true)

    try {
      const res = await intelligenceApi.qa(trimmed)
      setMessages((prev) => [
        ...prev,
        {
          role: 'bot',
          text: res.answer,
          sources: res.sources || [],
          hasEvidence: res.has_sufficient_evidence,
        },
      ])
    } catch (err) {
      setError(err.message || 'Failed to get answer from backend.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div
        className="page-header"
        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}
      >
        <div>
          <h1>Chat with ECHO</h1>
          <p>🤖 Evidence-based RAG Q&amp;A</p>
        </div>
        <button
          className="btn-primary"
          onClick={() =>
            setMessages([
              {
                role: 'bot',
                text: 'Conversation cleared. Ask a new engineering question.',
                sources: [],
              },
            ])
          }
        >
          Clear Conversation
        </button>
      </div>

      {error && (
        <div className="list-item" style={{ marginBottom: 12, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {error}
        </div>
      )}

      <div className="chat-box">
        {messages.map((m, idx) => (
          <div key={idx} className={`msg ${m.role}`}>
            <div>{m.role === 'bot' ? renderMarkdown(m.text) : m.text}</div>
            {m.sources && m.sources.length > 0 && (
              <div style={{ marginTop: 8, fontSize: 11, opacity: 0.85 }}>
                <strong>Sources:</strong>
                {m.sources.map((s, sIdx) => (
                  <div key={sIdx}>
                    • {s.document_name} (score: {Number(s.relevance_score || 0).toFixed(2)})
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && <div className="msg bot">⏳ Searching engineering memory...</div>}
      </div>

      <form onSubmit={handleSend} style={{ display: 'flex', gap: 10 }}>
        <input
          className="input-field"
          placeholder="Ask ECHO about decisions, policies, bugs, or compatibility..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={loading}
        />
        <button type="submit" className="btn-primary" disabled={loading}>
          {loading ? 'Thinking...' : 'Send'}
        </button>
      </form>
    </div>
  )
}
