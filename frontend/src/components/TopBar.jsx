import { useRef, useState } from 'react'
import {
  Bot, CalendarClock, Cloud, Download, FileCode2, FilePlus2, FolderOpen, Loader2, Menu as MenuIcon, Moon, PanelLeft, Play, Plus, Save, Settings, Square, Sun, X, Zap,
} from 'lucide-react'
import { cx } from '../lib/cx'
import { exportYaml, openFiles, saveToFile, saveToLoomflow } from '../lib/files'
import { useStore, useTab } from '../store'
import { IconButton, Menu } from './ui'

export function TopBar() {
  const picker = useRef(null)
  const { openTab, run, stop, setAutoRun, setPanel, setSettings, toggleTools } = useStore.getState()
  const autoRun = useStore((s) => s.autoRun)
  const theme = useStore((s) => s.settings.theme)
  const showTools = useStore((s) => s.settings.showTools)
  const sandbox = useStore((s) => s.sandbox)
  const panel = useStore((s) => s.panel)
  const running = useTab((t) => t.running)
  const stopping = useTab((t) => t.stopping)
  return (
    <header className="topbar">
      <div className="brand" title="Loomflow">
        <img src="/assets/loomflow_icon.svg" alt="" width="28" height="28" />
        <strong>Loomflow</strong>
        {sandbox && <span className="badge">Sandbox</span>}
      </div>
      <IconButton id="tools-toggle" icon={PanelLeft} title={`${showTools ? 'Hide' : 'Show'} the tool panel (Ctrl+B)`} active={showTools} onClick={toggleTools} />
      <Menu icon={MenuIcon} label="File" title="Open, save and export" items={[
        { label: 'New workflow', icon: FilePlus2, run: () => openTab() },
        { label: 'Open…', icon: FolderOpen, hint: 'Ctrl O', run: () => setPanel('open') },
        { label: 'Open from a file…', icon: FolderOpen, run: () => picker.current.click() },
        null,
        { label: 'Save to Loomflow', icon: Save, hint: 'Ctrl S', run: saveToLoomflow },
        { label: 'Save to a file', icon: Download, run: saveToFile },
        { label: 'Export as YAML', icon: FileCode2, run: exportYaml },
      ]} />
      <input ref={picker} type="file" accept=".json,application/json" multiple hidden onChange={(e) => { openFiles([...e.target.files]); e.target.value = '' }} />
      <Tabs />
      <div className="actions">
        <IconButton icon={Save} title="Save to Loomflow (Ctrl+S)" onClick={saveToLoomflow} />
        <IconButton icon={Zap} title="Auto-run: run again after every change" active={autoRun} onClick={() => setAutoRun(!autoRun)} />
        {running
          ? <button type="button" className="run stop" title="Stop the run" disabled={stopping} onClick={stop}>{stopping ? <Loader2 size={16} className="spin" /> : <Square size={14} fill="currentColor" />}{stopping ? 'Stopping' : 'Stop'}</button>
          : <button type="button" className="run" title="Run the workflow (Ctrl+Enter)" onClick={() => run()}><Play size={15} fill="currentColor" />Run</button>}
        <span className="divider" />
        <IconButton icon={CalendarClock} title="Schedules" active={panel === 'schedules'} onClick={() => setPanel('schedules')} />
        <IconButton icon={Bot} title="AI assistant" active={panel === 'assistant'} onClick={() => setPanel('assistant')} />
        <IconButton icon={Cloud} title="Google account for Sheets" active={panel === 'google'} onClick={() => setPanel('google')} />
        <IconButton icon={theme === 'dark' ? Sun : Moon} title={theme === 'dark' ? 'Light theme' : 'Dark theme'} onClick={() => setSettings({ theme: theme === 'dark' ? 'light' : 'dark' })} />
        <IconButton icon={Settings} title="Appearance" active={panel === 'settings'} onClick={() => setPanel('settings')} />
      </div>
    </header>
  )
}

function Tabs() {
  const tabs = useStore((s) => s.tabs)
  const activeId = useStore((s) => s.activeId)
  const { selectTab, closeTab, renameTab, openTab } = useStore.getState()
  const [editing, setEditing] = useState(null)
  return (
    <nav className="tabs" aria-label="Open workflows">
      {tabs.map((t) => (
        <div key={t.id} className={cx('tab', t.id === activeId && 'active')} onAuxClick={(e) => e.button === 1 && closeTab(t.id)}>
          {editing === t.id ? (
            <input
              autoFocus defaultValue={t.name} aria-label="Workflow name" onFocus={(e) => e.target.select()}
              onBlur={(e) => { renameTab(t.id, e.target.value); setEditing(null) }}
              onKeyDown={(e) => { if (e.key === 'Enter') e.target.blur(); if (e.key === 'Escape') { e.target.value = t.name; setEditing(null) } }}
            />
          ) : (
            <button type="button" className="tab-name" aria-current={t.id === activeId} title={`${t.name}${t.dirty ? ' (not saved)' : ''}. Double-click to rename.`} onClick={() => selectTab(t.id)} onDoubleClick={() => setEditing(t.id)}>
              {t.running && <Loader2 size={13} className="spin" />}
              <span>{t.name}</span>
              {t.dirty && t.nodes.length > 0 && <i className="unsaved" />}
            </button>
          )}
          <IconButton icon={X} size={13} title={`Close ${t.name}`} onClick={() => closeTab(t.id)} />
        </div>
      ))}
      <IconButton icon={Plus} title="New tab" onClick={() => openTab()} />
    </nav>
  )
}
