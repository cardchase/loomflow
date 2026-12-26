import { useCallback, useEffect, useRef, useState } from 'react'
import { FolderOpen, Trash2 } from 'lucide-react'
import { api } from '../lib/api'
import { openFiles } from '../lib/files'
import { useStore } from '../store'
import { IconButton, Modal } from './ui'

export function OpenDialog({ onClose }) {
  const [saved, setSaved] = useState(null)
  const examples = useStore((s) => s.examples)
  const { ask, toast, openWorkflow, openExample, tabs, selectTab } = useStore.getState()
  const picker = useRef(null)
  const load = useCallback(() => api.get('/workflows').then((d) => setSaved(d.workflows)).catch((e) => { toast(e.message, 'error'); setSaved([]) }), [toast])
  useEffect(() => { load() }, [load])
  const open = async (w) => {
    const already = tabs.find((t) => t.savedAs === w.id)
    if (already) selectTab(already.id)
    else {
      try {
        openWorkflow(await api.get(`/workflows/${w.id}`), w.name, w.id)
      } catch (error) {
        return toast(error.message, 'error')
      }
    }
    onClose()
  }
  const remove = async (w) => {
    if (!(await ask({ title: `Delete “${w.name}”?`, text: 'It is removed from this Loomflow for everyone, and its schedules stop working.', choices: [{ label: 'Delete', value: true, kind: 'danger' }] }))) return
    await api.delete(`/workflows/${w.id}`).catch((e) => toast(e.message, 'error'))
    load()
  }
  return (
    <Modal title="Open a workflow" onClose={onClose} footer={(
      <>
        <button type="button" className="button" onClick={() => picker.current.click()}><FolderOpen size={15} /> From a file on this computer…</button>
        <input ref={picker} type="file" accept=".json,application/json" multiple hidden onChange={async (e) => { await openFiles([...e.target.files]); onClose() }} />
      </>
    )}>
      <h3>Saved in Loomflow</h3>
      {!saved && <p className="muted">Loading…</p>}
      {saved?.length === 0 && <p className="muted">Nothing saved yet. Press Ctrl+S in a workflow to save it here.</p>}
      <ul className="file-list">
        {saved?.map((w) => (
          <li key={w.id}>
            <button type="button" title={`Open ${w.name}`} onClick={() => open(w)}><b>{w.name}</b><small>{w.tools} tools, changed {new Date(w.modified).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}</small></button>
            <IconButton icon={Trash2} size={15} title={`Delete ${w.name}`} onClick={() => remove(w)} />
          </li>
        ))}
      </ul>
      {examples.length > 0 && <h3>Examples</h3>}
      <ul className="file-list">
        {examples.map((e) => <li key={e.id}><button type="button" title={`Open ${e.name}`} onClick={() => { openExample(e.id); onClose() }}><b>{e.name}</b><small>{e.description}</small></button></li>)}
      </ul>
    </Modal>
  )
}
