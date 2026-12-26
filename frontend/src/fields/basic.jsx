import { useEffect, useId, useRef, useState } from 'react'
import {
  Activity, Boxes, ChartArea, ChartBar, ChartCandlestick, ChartColumn, ChartLine, ChartNoAxesColumn, ChartNoAxesGantt, ChartPie, ChartScatter, ChevronDown, Eye, EyeOff, Filter, FolderOpen, Grid3x3, LayoutDashboard, Plus, RefreshCw,
  Search, Trash2, Upload, Waypoints, X,
} from 'lucide-react'
import { cx } from '../lib/cx'
import { api } from '../lib/api'
import { familyOf, TYPE_WORDS } from '../lib/schema'
import { useStore } from '../store'
import { IconButton } from '../components/ui'

export function Field({ label, help, required, children, group }) {
  const Tag = group ? 'div' : 'label'
  return (
    <Tag className="field" role={group ? 'group' : undefined} aria-label={group ? label : undefined}>
      {label && <span className="field-label">{label}{required && <em title="Needed"> *</em>}</span>}
      {children}
      {help && <small className="help">{help}</small>}
    </Tag>
  )
}

export function Select({ value, set, options, placeholder, label, className }) {
  const list = options.map((o) => (o && typeof o === 'object' ? o : { value: o, label: String(o) }))
  const at = list.findIndex((o) => String(o.value) === String(value ?? ''))
  const extra = at < 0 && value !== undefined && value !== null && value !== ''
  return (
    <span className={cx('select', className)}>
      <select aria-label={label} value={at < 0 ? (extra ? 'extra' : 'none') : at} onChange={(e) => (e.target.value === 'none' ? set('') : e.target.value !== 'extra' && set(list[Number(e.target.value)].value))}>
        {(placeholder !== undefined || (at < 0 && !extra)) && <option value="none">{placeholder ?? 'Choose…'}</option>}
        {extra && <option value="extra">{String(value)}</option>}
        {list.map((o, i) => <option key={String(o.value)} value={i}>{o.label}</option>)}
      </select>
      <ChevronDown size={14} aria-hidden />
    </span>
  )
}

export function TypeDot({ type }) {
  const family = familyOf(type)
  return <i className="type-dot" data-family={family} title={`${TYPE_WORDS[family]}${type && type !== 'Auto' ? ` (${type})` : ''}`}>{{ number: '1', date: 'D', boolean: '✓', nested: '{}', unknown: '?', text: 'A' }[family]}</i>
}

export function Text({ value, set, placeholder, monospace, type = 'text', label, ...rest }) {
  return <input type={type} className={monospace ? 'mono' : undefined} aria-label={label} value={value ?? ''} placeholder={placeholder} spellCheck={false} autoComplete="off" onChange={(e) => set(e.target.value)} {...rest} />
}

export function Password(props) {
  const [show, setShow] = useState(false)
  return (
    <span className="with-button">
      <Text {...props} type={show ? 'text' : 'password'} autoComplete="new-password" />
      <IconButton icon={show ? EyeOff : Eye} size={15} title={show ? 'Hide' : 'Show'} onClick={() => setShow(!show)} />
    </span>
  )
}

/** Keeps what is being typed, so half-written numbers such as "-" or "1." aren't lost. */
export function NumberInput({ value, set, min, max, placeholder, label }) {
  const [draft, setDraft] = useState(null)
  const shown = draft ?? (value ?? '')
  const bad = shown !== '' && (Number.isNaN(Number(shown)) || (min !== undefined && Number(shown) < min) || (max !== undefined && Number(shown) > max))
  return (
    <>
      <input
        type="text" inputMode="decimal" aria-label={label} aria-invalid={bad} value={shown} placeholder={placeholder}
        onChange={(e) => {
          setDraft(e.target.value)
          const text = e.target.value.trim()
          if (text === '') set('')
          else if (!Number.isNaN(Number(text)) && !(min !== undefined && Number(text) < min) && !(max !== undefined && Number(text) > max)) set(Number(text))
        }}
        onBlur={() => setDraft(null)}
      />
      {bad && <small className="danger-text">{Number.isNaN(Number(shown)) ? 'Enter a number.' : min !== undefined && max !== undefined ? `Enter a number from ${min} to ${max}.` : min !== undefined ? `Enter ${min} or more.` : `Enter ${max} or less.`}</small>}
    </>
  )
}

export function Toggle({ value, set, label, help }) {
  return (
    <label className="toggle">
      <input type="checkbox" role="switch" checked={Boolean(value)} onChange={(e) => set(e.target.checked)} />
      <i aria-hidden />
      <span>{label}{help && <small className="help">{help}</small>}</span>
    </label>
  )
}

/** One column. Typing a name still works when the columns aren't known yet. */
export function ColumnSelect({ value, set, columns, placeholder = 'Choose a column', label, required }) {
  const listId = useId()
  if (!columns?.length) {
    return (
      <>
        <Text value={value} set={set} placeholder="Type a column name" label={label} list={listId} />
        <small className="help">Connect data, or run the tools before this one, to choose from a list.</small>
      </>
    )
  }
  const missing = value && !columns.some((c) => c.name === value)
  return (
    <>
      <Select value={value} set={set} label={label} placeholder={required ? placeholder : placeholder === 'Choose a column' ? 'None' : placeholder} options={columns.map((c) => c.name)} className={missing && 'bad'} />
      {missing && <small className="danger-text">“{value}” is not in the incoming data.</small>}
    </>
  )
}

export function ColumnMulti({ value, set, columns, label }) {
  const [find, setFind] = useState('')
  const [typed, setTyped] = useState('')
  const chosen = Array.isArray(value) ? value : value ? [value] : []
  const all = [...(columns ?? []), ...chosen.filter((c) => !columns?.some((x) => x.name === c)).map((name) => ({ name, missing: Boolean(columns?.length) }))]
  const shown = all.filter((c) => c.name.toLowerCase().includes(find.toLowerCase()))
  const flip = (name) => set(chosen.includes(name) ? chosen.filter((c) => c !== name) : [...chosen, name])
  const add = () => { if (typed.trim() && !chosen.includes(typed.trim())) set([...chosen, typed.trim()]); setTyped('') }
  return (
    <div className="multi" role="group" aria-label={label}>
      <div className="multi-head">
        <span>{chosen.length ? `${chosen.length} chosen` : 'None chosen'}</span>
        {columns?.length > 0 && <button type="button" className="link" title="Choose every column shown" onClick={() => set([...new Set([...chosen, ...shown.map((c) => c.name)])])}>All</button>}
        <button type="button" className="link" title="Choose none" disabled={!chosen.length} onClick={() => set([])}>None</button>
      </div>
      {all.length > 8 && <span className="mini-search"><Search size={13} aria-hidden /><input value={find} onChange={(e) => setFind(e.target.value)} placeholder="Find a column" aria-label="Find a column" /></span>}
      {all.length > 0 && (
        <div className="multi-list">
          {shown.map((c) => (
            <label key={c.name} className={c.missing ? 'missing' : undefined} title={c.missing ? 'Not in the incoming data' : c.name}>
              <input type="checkbox" checked={chosen.includes(c.name)} onChange={() => flip(c.name)} />
              <TypeDot type={c.type ?? 'Auto'} /><span>{c.name}</span>
            </label>
          ))}
        </div>
      )}
      {!columns?.length && (
        <form className="with-button" onSubmit={(e) => { e.preventDefault(); add() }}>
          <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Type a column name" aria-label="Column name" />
          <IconButton icon={Plus} type="submit" title="Add" />
        </form>
      )}
    </div>
  )
}

/** Opens the computer's own file window. Only works when Loomflow runs on this computer. */
async function browse(kind, params) {
  try {
    const reply = await api.get(`/pick_${kind}`, params)
    return reply.file_path || null
  } catch (error) {
    useStore.getState().toast(error.status === 501 ? 'This Loomflow has no screen of its own, so type the path instead.' : error.message, error.status === 501 ? 'info' : 'error')
    return null
  }
}

export function FileInput({ value, set, placeholder, label, onUploaded }) {
  const picker = useRef(null)
  const [busy, setBusy] = useState(false)
  const [over, setOver] = useState(false)
  const send = async (file) => {
    if (!file) return
    setBusy(true)
    try {
      const reply = await api.upload('/upload', file)
      set(reply.filePath)
      onUploaded?.(reply)
      if (reply.warning) useStore.getState().toast(reply.warning)
    } catch (error) {
      useStore.getState().toast(error.message, 'error')
    }
    setBusy(false)
  }
  return (
    <>
      <button
        type="button" className={cx('drop-zone', over && 'over')} disabled={busy} title="Choose a file from this computer" onClick={() => picker.current.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); send(e.dataTransfer.files[0]) }}
      >
        {busy ? <RefreshCw size={18} className="spin" /> : <Upload size={18} />}
        <span>{busy ? 'Uploading…' : <><b>Choose a file</b> or drop it here</>}</span>
      </button>
      <input ref={picker} type="file" hidden aria-label="File to upload" onChange={(e) => { send(e.target.files[0]); e.target.value = '' }} />
      <span className="with-button">
        <Text value={value} set={set} placeholder={placeholder} label={label} />
        {value ? <IconButton icon={X} size={15} title="Clear" onClick={() => set('')} /> : <IconButton icon={FolderOpen} size={15} title="Browse the computer Loomflow runs on" onClick={async () => { const path = await browse('open_file'); if (path) set(path) }} />}
      </span>
    </>
  )
}

export function SaveFile({ value, set, placeholder, label, append }) {
  return (
    <span className="with-button">
      <Text value={value} set={set} placeholder={placeholder} label={label} />
      <IconButton icon={FolderOpen} size={15} title="Browse the computer Loomflow runs on" onClick={async () => { const path = await browse('save_file', { mode: append ? 'append' : 'overwrite' }); if (path) set(path) }} />
    </span>
  )
}

/** A list that is loaded on demand, such as the sheets of a workbook. A name can always be typed. */
export function LoadedList({ value, set, load, depends, placeholder, label, options = null, every, title }) {
  const [list, setList] = useState(options ?? [])
  const [busy, setBusy] = useState(false)
  const id = useId()
  const fetchList = async (quiet) => {
    setBusy(true)
    try {
      setList(await load())
    } catch (error) {
      if (!quiet) useStore.getState().toast(error.message, 'error')
    }
    setBusy(false)
  }
  useEffect(() => {
    if (options) setList(options)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify(options), depends])
  return (
    <span className="with-button">
      {list.length ? <Select value={value} set={set} options={every && list.length > 1 ? [...list, { value: '*', label: 'Every sheet' }] : list} placeholder={placeholder} label={label} />
        : <Text value={value} set={set} placeholder={placeholder} label={label} list={id} />}
      <IconButton icon={RefreshCw} size={15} className={busy ? 'spin-icon' : undefined} title={title} onClick={() => fetchList(false)} />
    </span>
  )
}

export const RemoveButton = ({ what, onClick }) => <IconButton icon={Trash2} size={14} className="remove" title={`Remove ${what}`} onClick={onClick} />

const CHART_ICONS = {
  bar: ChartColumn, barh: ChartBar, line: ChartLine, area: ChartArea, scatter: ChartScatter, histogram: ChartNoAxesColumn, box: ChartCandlestick, violin: Activity, pie: ChartPie, heatmap: Grid3x3, treemap: LayoutDashboard, funnel: Filter, waterfall: ChartNoAxesGantt,
  sankey: Waypoints, scatter_3d: Boxes,
}

export function Chart({ value, set, options }) {
  return (
    <div className="chart-types" role="radiogroup">
      {options.map((o) => {
        const Icon = CHART_ICONS[o.value] ?? ChartColumn
        return <button type="button" key={o.value} role="radio" aria-checked={value === o.value} className={cx(value === o.value && 'active')} title={o.label} onClick={() => set(o.value)}><Icon size={18} aria-hidden /><span>{o.label}</span></button>
      })}
    </div>
  )
}
