import { useEffect, useState } from 'react'
import { flushSync } from 'react-dom'
import { WifiOff } from 'lucide-react'
import { Appearance } from './components/Appearance'
import { Assistant } from './components/Assistant'
import { Canvas } from './components/Canvas'
import { GoogleAccount } from './components/GoogleAccount'
import { Inspector } from './components/Inspector'
import { OpenDialog } from './components/OpenDialog'
import { Palette } from './components/Palette'
import { Results } from './components/Results'
import { Schedules } from './components/Schedules'
import { TopBar } from './components/TopBar'
import { Question, Splitter, Toasts } from './components/ui'
import { api } from './lib/api'
import { cx } from './lib/cx'
import { openFiles, saveToLoomflow } from './lib/files'
import { useStore } from './store'

const PANELS = { open: OpenDialog, schedules: Schedules, google: GoogleAccount, settings: Appearance }

function usePanelSize(key, start) {
  const [size, setSize] = useState(() => Number(localStorage.getItem(`loomflow_${key}`)) || start)
  return [size, (v) => { setSize(v); try { localStorage.setItem(`loomflow_${key}`, v) } catch { /* Only the size is lost. */ } }]
}

/** Loads the tools, and keeps trying while the engine starts up or restarts. */
function useEngine() {
  const engine = useStore((s) => s.engine)
  useEffect(() => {
    const { connect, setEngine } = useStore.getState()
    let live = true
    let timer
    const check = async () => {
      try {
        if (useStore.getState().engine === 'ready') await api.get('/health')
        else await connect()
      } catch (error) {
        if (live && !error.status) setEngine('down')
      }
      if (live) timer = setTimeout(check, useStore.getState().engine === 'ready' ? 8000 : 2000)
    }
    check()
    return () => { live = false; clearTimeout(timer) }
  }, [])
  return engine
}

function useShortcuts() {
  useEffect(() => {
    const onKey = (e) => {
      const s = useStore.getState()
      const mod = e.ctrlKey || e.metaKey
      const key = e.key.toLowerCase()
      if (mod && key === 's') { e.preventDefault(); if (!s.dialog) saveToLoomflow(); return }
      if (mod && key === 'o') { e.preventDefault(); s.setPanel('open'); return }
      if (s.dialog || PANELS[s.panel]) return
      if (mod && key === 'enter') { e.preventDefault(); s.run(); return }
      // In a text box or a table, the usual keys keep their usual meaning.
      if (e.target.closest?.('input, textarea, select, [contenteditable="true"], .cm-editor, .results, .assistant')) return
      if (key === '/' && !mod) {
        e.preventDefault()
        // The search can only take the focus once the panel is on the page again.
        if (!s.settings.showTools) flushSync(s.toggleTools)
        document.getElementById('tool-search')?.focus()
        return
      }
      if (!mod) return
      const selection = String(window.getSelection())
      const actions = { a: s.selectAll, b: s.toggleTools, v: s.paste, g: s.wrap, y: s.redo, z: e.shiftKey ? s.redo : s.undo, ...(selection ? {} : { c: () => s.copy(), x: () => s.copy(true) }) }
      if (actions[key]) { e.preventDefault(); actions[key]() }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
}

function useTheme() {
  const s = useStore((x) => x.settings)
  useEffect(() => {
    const root = document.documentElement
    const font = (name) => `'${name} Variable', '${name}', system-ui, sans-serif`
    root.dataset.theme = s.theme
    root.style.setProperty('--font-heading', font(s.primaryFont))
    root.style.setProperty('--font-text', font(s.secondaryFont))
    root.style.setProperty('--font-data', font(s.dataPreviewFont))
    root.style.setProperty('--size-data', `${s.dataPreviewFontSize}px`)
    for (const [key, on] of [['bold', s.fontStyleBold], ['italic', s.fontStyleItalic], ['underline', s.fontStyleUnderline]]) root.classList.toggle(`all-${key}`, Boolean(on))
  }, [s])
}

export default function App() {
  const engine = useEngine()
  useShortcuts()
  useTheme()
  const panel = useStore((s) => s.panel)
  const showTools = useStore((s) => s.settings.showTools)
  const { setPanel } = useStore.getState()
  const [left, setLeft] = usePanelSize('left', 236)
  const [right, setRight] = usePanelSize('right', 340)
  const [bottom, setBottom] = usePanelSize('bottom', 310)
  const [open, setOpen] = useState(true)
  const Panel = PANELS[panel]
  const onDrop = (e) => {
    if (!e.dataTransfer.files.length) return
    e.preventDefault()
    openFiles([...e.dataTransfer.files])
  }
  return (
    <div className="app" style={{ '--left': `${left}px`, '--right': `${right}px`, '--bottom': open ? `${bottom}px` : '37px' }} onDragOver={(e) => e.dataTransfer.types.includes('Files') && e.preventDefault()} onDrop={onDrop}>
      <TopBar />
      {engine === 'down' && <div className="offline" role="alert"><WifiOff size={16} aria-hidden /> The engine is not answering, so nothing can run. Your work is kept in this browser. Trying again…</div>}
      <main className={cx(!showTools && 'no-tools')}>
        <Palette />
        {showTools && <Splitter axis="x" label="Width of the tool panel" value={left} set={setLeft} min={170} max={() => 420} />}
        <div className="middle">
          <Canvas />
          {open && <Splitter axis="y" label="Height of the results" value={bottom} set={setBottom} min={110} max={() => window.innerHeight * 0.7} reverse />}
          <Results open={open} setOpen={setOpen} />
        </div>
        <Splitter axis="x" label="Width of the settings" value={right} set={setRight} min={260} max={() => window.innerWidth * 0.5} reverse />
        <Inspector />
        {panel === 'assistant' && <Assistant onClose={() => setPanel(null)} />}
      </main>
      {Panel && <Panel onClose={() => setPanel(null)} />}
      <Question />
      <Toasts />
    </div>
  )
}
