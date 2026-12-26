import { useCallback, useEffect, useRef, useState } from 'react'
import { CheckCircle2, KeyRound, Upload } from 'lucide-react'
import { api } from '../lib/api'
import { useStore } from '../store'
import { Modal } from './ui'

export function GoogleAccount({ onClose }) {
  const [status, setStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const picker = useRef(null)
  const { toast } = useStore.getState()
  const load = useCallback(() => api.get('/google/auth/status').then(setStatus).catch((e) => toast(e.message, 'error')), [toast])
  useEffect(() => { load() }, [load])
  const act = async (work, done) => {
    setBusy(true)
    try {
      await work()
      toast(done, 'success')
    } catch (error) {
      toast(error.message, 'error')
    }
    setBusy(false)
    load()
  }
  const kind = status?.status
  return (
    <Modal title="Google account" onClose={onClose}>
      <p>The Google Sheets tools use this account. Sheets that anyone with the link can view can be read without it.</p>
      {kind === 'missing_dependencies' && <p className="notice error">The Google packages are not installed. Run <code>pip install -r requirements.txt</code> and start Loomflow again.</p>}
      {kind === 'authenticated' && (
        <>
          <p className="notice good"><CheckCircle2 size={16} aria-hidden /><span>Connected with {status.method === 'oauth' ? 'your Google account' : 'a service account'}.</span></p>
          {status.email && <p>Share each sheet with <code>{status.email}</code>, as an editor if Loomflow should write to it.</p>}
          <button type="button" className="button" disabled={busy} onClick={() => act(() => api.post('/google/auth/logout'), 'Disconnected.')}>Disconnect</button>
        </>
      )}
      {kind === 'needs_login' && <button type="button" className="button primary" disabled={busy} title="A Google page opens on the computer that runs Loomflow" onClick={() => act(() => api.post('/google/auth/login'), 'Connected to Google.')}><KeyRound size={15} /> {busy ? 'Waiting for Google…' : 'Sign in with Google'}</button>}
      {['needs_setup', 'needs_login'].includes(kind) && (
        <>
          <h3>{kind === 'needs_setup' ? 'Connect with a key file' : 'Or use another key file'}</h3>
          <ol className="steps">
            <li>In the <a href="https://console.cloud.google.com/iam-admin/serviceaccounts" target="_blank" rel="noreferrer">Google Cloud console</a>, create a service account and download a JSON key. An OAuth client of type “Desktop app” works too.</li>
            <li>Turn on the Google Sheets API and the Google Drive API for the same project.</li>
            <li>Upload the file here. It stays on the computer that runs Loomflow.</li>
          </ol>
          <button type="button" className="button" disabled={busy} title="Choose the JSON key file" onClick={() => picker.current.click()}><Upload size={15} /> Upload the key file</button>
          <input ref={picker} type="file" accept=".json,application/json" hidden onChange={(e) => { const file = e.target.files[0]; e.target.value = ''; if (file) act(() => api.upload('/google/auth/setup', file), 'Saved the key file.') }} />
        </>
      )}
    </Modal>
  )
}
