import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, ChevronRight, CircleSlash, Loader2, Play, Trash2 } from 'lucide-react'
import { cx } from '../lib/cx'
import { Field, Select, Text, Toggle } from '../fields/basic'
import { api } from '../lib/api'
import { DAYS, inWords, toCron } from '../lib/cron'
import { saveToLoomflow } from '../lib/files'
import { activeTab, useStore, useTab } from '../store'
import { IconButton, Modal } from './ui'

const ZONE = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
const when = (value) => (value ? new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : null)

export function Schedules({ onClose }) {
  const name = useTab((t) => t.name)
  const [saved, setSaved] = useState([])
  const [schedules, setSchedules] = useState(null)
  const [runs, setRuns] = useState([])
  const [open, setOpen] = useState(null)
  const [busy, setBusy] = useState(false)
  const [which, setWhich] = useState('')
  const [form, setForm] = useState({ every: 'day', time: '09:00', minute: '0', days: ['1', '2', '3', '4', '5'], monthDay: '1', custom: '*/15 * * * *' })
  const { toast, ask } = useStore.getState()
  const change = (values) => setForm({ ...form, ...values })

  const load = useCallback(async () => {
    try {
      const [a, b, c] = await Promise.all([api.get('/controller/schedules'), api.get('/controller/queue', { limit: 30 }), api.get('/workflows')])
      setSchedules(a)
      setRuns(b)
      setSaved(c.workflows)
    } catch (error) {
      setSchedules((old) => old ?? [])
      toast(error.message, 'error')
    }
  }, [toast])
  useEffect(() => {
    load()
    const timer = setInterval(load, 4000)
    return () => clearInterval(timer)
  }, [load])

  /** The saved workflow to use. The open one is saved first, so a schedule runs what is on screen. */
  const target = async () => {
    if (which) return { id: which, name: saved.find((w) => w.id === which)?.name ?? which }
    const id = await saveToLoomflow()
    return id && { id, name: activeTab().name }
  }
  const act = async (work, done) => {
    setBusy(true)
    try {
      if ((await work()) !== false && done) toast(done, 'success')
    } catch (error) {
      toast(error.message, 'error')
    }
    setBusy(false)
    load()
  }
  const create = () => act(async () => {
    const flow = await target()
    if (!flow) return false
    await api.post('/controller/schedules', { workflow_id: flow.id, workflow_name: flow.name, cron_expr: toCron(form), timezone: ZONE })
  }, 'Added the schedule.')
  const runNow = () => act(async () => {
    const flow = await target()
    if (!flow) return false
    await api.post(`/controller/jobs/trigger/${encodeURIComponent(flow.id)}`)
  }, 'Started. Its result appears under Recent runs.')
  const remove = async (s) => {
    if (await ask({ title: 'Delete this schedule?', text: `${s.workflow_name}: ${inWords(s.cron_expr)}`, choices: [{ label: 'Delete', value: true, kind: 'danger' }] })) act(() => api.delete(`/controller/schedules/${s.id}`))
  }
  const nameOf = (id) => saved.find((w) => w.id === id)?.name ?? schedules?.find((s) => s.workflow_id === id)?.workflow_name ?? id

  return (
    <Modal title="Schedules" wide onClose={onClose}>
      <div className="schedule-form">
        <Field label="Workflow"><Select value={which} set={setWhich} placeholder={`${name} (this one)`} options={saved.map((w) => ({ value: w.id, label: w.name }))} /></Field>
        <Field label="Run it every"><Select value={form.every} set={(every) => change({ every })} options={[{ value: 'hour', label: 'Hour' }, { value: 'day', label: 'Day' }, { value: 'week', label: 'Week' }, { value: 'month', label: 'Month' }, { value: 'custom', label: 'Custom (cron)' }]} /></Field>
        {form.every === 'hour' && <Field label="Minutes past"><input type="number" min="0" max="59" value={form.minute} onChange={(e) => change({ minute: e.target.value })} /></Field>}
        {form.every === 'month' && <Field label="On day"><input type="number" min="1" max="31" value={form.monthDay} onChange={(e) => change({ monthDay: e.target.value })} /></Field>}
        {['day', 'week', 'month'].includes(form.every) && <Field label="At"><input type="time" value={form.time} onChange={(e) => change({ time: e.target.value })} /></Field>}
        {form.every === 'custom' && <Field label="Minute, hour, day, month, weekday"><Text value={form.custom} set={(custom) => change({ custom })} monospace /></Field>}
        {form.every === 'week' && (
          <Field label="On" group>
            <div className="segments small">{DAYS.map(([id, label]) => <button type="button" key={id} className={cx(form.days.includes(id) && 'active')} title={label} aria-pressed={form.days.includes(id)} onClick={() => change({ days: form.days.includes(id) ? form.days.filter((d) => d !== id) : [...form.days, id] })}>{label}</button>)}</div>
          </Field>
        )}
        <div className="schedule-actions">
          <button type="button" className="button" disabled={busy} title="Run it once now, in the background" onClick={runNow}><Play size={14} /> Run now</button>
          <button type="button" className="button primary" disabled={busy || (form.every === 'week' && !form.days.length)} title="Save this schedule" onClick={create}>Add schedule</button>
        </div>
      </div>
      <p className="muted">Times are in your time zone, {ZONE.replaceAll('_', ' ')}. Schedules run while Loomflow is running, using the workflow as it was last saved.{Number(form.monthDay) > 28 && form.every === 'month' ? ' Months without this day are skipped.' : ''}</p>

      <h3>Schedules</h3>
      {schedules?.length === 0 && <p className="muted">No schedules yet.</p>}
      <ul className="file-list">
        {schedules?.map((s) => (
          <li key={s.id} className={cx(!s.enabled && 'off')}>
            <Toggle value={s.enabled} set={(enabled) => act(() => api.patch(`/controller/schedules/${s.id}`, { enabled }))} label="" />
            <span className="grow"><b>{s.workflow_name}</b><small>{inWords(s.cron_expr)}{s.timezone !== ZONE && ` (${s.timezone})`}{s.enabled && s.next_run_at && `. Next: ${when(s.next_run_at)}`}</small></span>
            <IconButton icon={Trash2} size={15} title="Delete the schedule" onClick={() => remove(s)} />
          </li>
        ))}
      </ul>

      <h3>Recent runs</h3>
      {runs.length === 0 && <p className="muted">Runs started here or by a schedule show up in this list.</p>}
      <ul className="file-list">
        {runs.map((r) => {
          const Icon = { Success: CheckCircle2, Failed: AlertTriangle, Cancelled: CircleSlash }[r.status] ?? Loader2
          return (
            <li key={r.id} className="run-row">
              <Icon size={16} className={cx(r.status.toLowerCase(), Icon === Loader2 && 'spin')} aria-label={r.status} />
              <button type="button" className="grow" title="Show the log" aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? null : r.id)}>
                <b>{nameOf(r.workflow_id)}</b><small>{r.status}{r.started_at && `, ${when(r.started_at)}`}{r.duration_ms !== null && `, ${(r.duration_ms / 1000).toFixed(1)} s`}</small>
              </button>
              <ChevronRight size={14} className={cx('chevron', open === r.id && 'open')} aria-hidden />
              <IconButton icon={Trash2} size={15} title="Remove from the list" onClick={() => act(() => api.delete(`/controller/jobs/${r.id}`))} />
              {open === r.id && <pre>{r.log_output || 'No log.'}</pre>}
            </li>
          )
        })}
      </ul>
    </Modal>
  )
}
