import { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { addUserMessage, sendMessage } from '../store/chatSlice'

const HINT =
  'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, sending } = useSelector((s) => s.chat)
  const [text, setText] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const submit = (e) => {
    e.preventDefault()
    const trimmed = text.trim()
    if (!trimmed || sending) return
    dispatch(addUserMessage(trimmed))
    dispatch(sendMessage(trimmed))
    setText('')
  }

  return (
    <section className="card chat-card">
      <div className="chat-header">
        <span className="chat-avatar">🤖</span>
        <div>
          <h2>AI Assistant</h2>
          <p>Log interaction via chat</p>
        </div>
      </div>

      <div className="chat-messages">
        <div className="chat-hint">{HINT}</div>

        {messages.map((m, i) => (
          <div key={i} className={`bubble-row ${m.role}`}>
            <div className={`bubble ${m.role} ${m.isError ? 'error' : ''}`}>
              <p>{m.text}</p>
              {m.tools && m.tools.length > 0 && (
                <div className="tool-badges">
                  {[...new Set(m.tools)].map((t) => (
                    <span key={t} className="tool-badge">
                      🔧 {t}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {sending && (
          <div className="bubble-row assistant">
            <div className="bubble assistant typing">Thinking…</div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form className="chat-input" onSubmit={submit}>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Describe interaction…"
          disabled={sending}
        />
        <button type="submit" disabled={sending || !text.trim()}>
          Log
        </button>
      </form>
    </section>
  )
}
