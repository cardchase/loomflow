import { useEffect, useRef, useState } from 'react'
import { Bot, Loader2, Send, Trash2, X } from 'lucide-react'
import { cx } from '../lib/cx'
import { api } from '../lib/api'
import { activeTab } from '../store'
import { IconButton } from './ui'

const IDEAS = ['Explain this workflow', 'Why did my last run fail?', 'How do I find duplicate customers?']
let kept = []

/** Bold, code and lists: the parts of Markdown the assistant uses. */
function Rich({ text }) {
  const inline = (line) => line.split(/(\*\*[^*]+\*\*|`[^`]+`)/).map((part, i) => (part.startsWith('**') && part.length > 4 ? <b key={i}>{part.slice(2, -2)}</b> : part.startsWith('`') && part.length > 2 ? <code key={i}>{part.slice(1, -1)}</code> : part))
  return text.split(/```\w*\n?/).map((block, i) => (i % 2 ? <pre key={i}>{block.trimEnd()}</pre> : block.split('\n').filter((l) => l.trim()).map((line, at) => <p key={`${i}-${at}`} className={/^\s*([-*]|\d+\.)\s/.test(line) ? 'item' : undefined}>{inline(line.replace(/^#+\s*/, '').replace(/^\s*[-*]\s/, '• '))}</p>)))
}

export function Assistant({ onClose }) {
  const [messages, setMessages] = useState(kept)
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const end = useRef(null)
  useEffect(() => {
    kept = messages
    end.current?.scrollIntoView({ block: 'nearest' })
  }, [messages, busy])
  const send = async (question) => {
    if (!question.trim() || busy) return
    const history = messages.filter((m) => !m.error).slice(-10).map(({ role, text: t }) => ({ role, text: t }))
    setMessages((m) => [...m, { role: 'user', text: question.trim() }])
    setText('')
    setBusy(true)
    const { nodes, edges, results } = activeTab()
    try {
      const reply = await api.post('/chat', {
        message: question.trim(), history, edges: edges.map(({ source, sourceHandle, target, targetHandle }) => ({ source, sourceHandle, target, targetHandle })),
        nodes: nodes.map((n) => ({ id: n.id, type: n.type, data: { ...n.data, error: results[n.id]?.error ?? undefined } })),
      })
      setMessages((m) => [...m, { role: 'assistant', text: reply.response, error: reply.error }])
    } catch (error) {
      setMessages((m) => [...m, { role: 'assistant', text: error.message, error: true }])
    }
    setBusy(false)
  }
  return (
    <aside className="assistant" aria-label="AI assistant">
      <header><Bot size={18} aria-hidden /><h2>Assistant</h2><IconButton icon={Trash2} size={15} title="Clear the conversation" disabled={!messages.length} onClick={() => setMessages([])} /><IconButton icon={X} title="Close" onClick={onClose} /></header>
      <div className="messages" aria-live="polite">
        {!messages.length && <><p className="muted">Ask about this workflow or how to do something. Your question, the tools on the canvas and their settings go to Google Gemini. Passwords, keys and your data stay here.</p>{IDEAS.map((i) => <button type="button" key={i} className="idea" title={i} onClick={() => send(i)}>{i}</button>)}</>}
        {messages.map((m, i) => <div key={i} className={cx('message', m.role, m.error && 'error')}><Rich text={m.text} /></div>)}
        {busy && <div className="message assistant"><Loader2 size={15} className="spin" aria-label="Thinking" /></div>}
        <span ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text) }}>
        <textarea rows={2} autoFocus placeholder="Ask a question" aria-label="Ask a question" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(text) } }} />
        <IconButton icon={Send} type="submit" title="Send" disabled={busy || !text.trim()} />
      </form>
    </aside>
  )
}
