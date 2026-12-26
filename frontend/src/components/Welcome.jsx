import { ArrowRight, FolderOpen, Sparkles } from 'lucide-react'
import { iconFor } from '../lib/icons'
import { useStore } from '../store'

const START = [['fileInput', 'Open a file'], ['databaseInput', 'Read a database'], ['textInput', 'Paste a table']]

export function Welcome() {
  const examples = useStore((s) => s.examples)
  const tools = useStore((s) => s.tools)
  const engine = useStore((s) => s.engine)
  const { addNext, openExample, setPanel } = useStore.getState()
  return (
    <div className="welcome">
      <div className="welcome-card">
        <h1>Build a workflow</h1>
        <p>Bring in some data, add tools, and connect them from left to right. Then press <b>Run</b>.</p>
        <div className="starts">
          {START.filter(([id]) => tools[id]).map(([id, label]) => {
            const Icon = iconFor(tools[id])
            return <button type="button" key={id} title={label} data-cat={tools[id].category} onClick={() => addNext(id)}><span className="tool-icon"><Icon size={20} /></span>{label}</button>
          })}
          <button type="button" title="Open a saved workflow" data-cat="layout" disabled={engine !== 'ready'} onClick={() => setPanel('open')}><span className="tool-icon"><FolderOpen size={20} /></span>Open saved work</button>
        </div>
        {examples.length > 0 && (
          <>
            <h2><Sparkles size={15} aria-hidden /> Or start from an example</h2>
            <ul className="examples">
              {examples.map((e) => (
                <li key={e.id}>
                  <button type="button" title={`Open ${e.name}`} onClick={() => openExample(e.id)}>
                    <span><b>{e.name}</b><small>{e.description}</small></span><ArrowRight size={16} aria-hidden />
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  )
}
