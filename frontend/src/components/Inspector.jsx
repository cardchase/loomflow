import { useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, ChevronRight, CircleHelp, DatabaseZap, MousePointerClick, Trash2 } from 'lucide-react'
import {
  Chart, ColumnMulti, ColumnSelect, Field, FileInput, LoadedList, NumberInput, Password, SaveFile, Select, Text, Toggle,
} from '../fields/basic'
import { cx } from '../lib/cx'
import { Code, Expression, FilterSettings, Formulas, JoinKeys, OutputColumns, Rules, SelectColumns, SortSettings, Summarize, TypeOverrides } from '../fields/lists'
import { api } from '../lib/api'
import { optionOf } from '../lib/options'
import { inputsOf, isTool, runOrder } from '../lib/graph'
import { BOX_COLORS, iconFor, NOTE_COLORS } from '../lib/icons'
import { inputColumns } from '../lib/schema'
import { useStore, useTab } from '../store'
import { IconButton } from './ui'

export function Inspector() {
  const chosen = useTab((t) => t.nodes.filter((n) => n.selected).map((n) => n.id).join('|'))
  const ids = chosen ? chosen.split('|') : []
  const node = useTab((t) => (ids.length === 1 ? t.nodes.find((n) => n.id === ids[0]) : null))
  return (
    <aside className="inspector" aria-label="Settings">
      {!node && (
        <div className="blank">
          <MousePointerClick size={26} aria-hidden />
          <p>{ids.length ? `${ids.length} items selected` : 'Select a tool to change its settings.'}</p>
        </div>
      )}
      {node && isTool(node) && <ToolSettings key={node.id} node={node} />}
      {node?.type === 'container' && <ContainerSettings key={node.id} node={node} />}
      {node?.type === 'comment' && <CommentSettings key={node.id} node={node} />}
    </aside>
  )
}

function Head({ node, icon: Icon, category, subtitle, children }) {
  const { setParams, removeNodes } = useStore.getState()
  const tool = useStore((s) => s.tools[node.type])
  return (
    <header className="inspector-head" data-cat={category}>
      <span className="tool-icon">{Icon && <Icon size={20} aria-hidden />}</span>
      <div>
        <input className="title-input" aria-label="Name on the canvas" title="Rename" value={node.data.parameters.label ?? (node.data.label === tool?.name ? '' : node.data.label) ?? ''} placeholder={tool?.name ?? node.data.label} onChange={(e) => setParams(node.id, { label: e.target.value })} />
        <small>{subtitle}</small>
      </div>
      {children}
      <IconButton icon={Trash2} size={15} title="Delete" onClick={() => removeNodes([node.id])} />
    </header>
  )
}

const visible = (field, params, format) => Object.entries(field.show_if ?? {}).every(([key, values]) => values.some((v) => String(v) === String(key === '@format' ? format : params[key] ?? '')))
const EXTENSIONS = { csv: /\.(csv|tsv|tab)$/i, excel: /\.(xlsx?|xlsm|xlsb|ods)$/i, pdf: /\.pdf$/i, text: /\.(txt|log|md)$/i }

function ToolSettings({ node }) {
  const { id, type } = node
  const params = node.data.parameters
  const tool = useStore((s) => s.tools[type])
  const tools = useStore((s) => s.tools)
  const nodes = useTab((t) => t.nodes)
  const edges = useTab((t) => t.edges)
  const results = useTab((t) => t.results)
  const stale = useTab((t) => t.stale)
  const scans = useTab((t) => t.scans)
  const error = useTab((t) => (t.results[id]?.status === 'error' ? t.results[id].error : null))
  const order = useMemo(() => runOrder(nodes, edges), [nodes, edges])
  const [help, setHelp] = useState(false)
  const [advanced, setAdvanced] = useState(false)
  const { setParams } = useStore.getState()

  const columns = useMemo(() => {
    const tab = { nodes, edges, results, stale, scans }
    return Object.fromEntries(inputsOf(tool).map((i) => [i.id, inputColumns(id, i.id, tab, tools)]))
  }, [nodes, edges, results, stale, scans, tool, tools, id])

  const scan = useFileScan(id, type, params)
  const detected = params.fileType && params.fileType !== 'auto' ? params.fileType : scan?.detected_type ?? Object.keys(EXTENSIONS).find((k) => EXTENSIONS[k].test(params.filePath ?? ''))
  const set = (values, key) => setParams(id, values, key)
  const main = inputsOf(tool)[0]?.id
  const context = { node, params, set, columns, main, scan, tool }

  if (!tool) {
    return <><Head node={node} subtitle={type} /><p className="notice error">This version of Loomflow does not have the tool “{type}”. Delete it, or put another in its place.</p></>
  }
  const shown = (tool.ui_schema ?? []).filter((f) => visible(f, params, detected))
  const basic = shown.filter((f) => !f.advanced)
  const extra = shown.filter((f) => f.advanced)
  const loose = inputsOf(tool).filter((i) => !i.optional && !edges.some((e) => e.target === id && e.targetHandle === i.id))
  return (
    <>
      <Head node={node} icon={iconFor(tool)} category={tool.category} subtitle={`${tool.name}${order[id] ? `, step ${order[id]}` : ''}`}>
        <IconButton icon={DatabaseZap} size={15} active={Boolean(params.isCached)} title={params.isCached ? 'Cached: click to run it every time' : "Cache: reuse this tool's result until something before it changes"} onClick={() => set({ isCached: !params.isCached })} />
        <IconButton icon={CircleHelp} size={15} active={help} title="About this tool" onClick={() => setHelp(!help)} />
      </Head>
      <div className="inspector-body">
        <p className="description">{tool.description}</p>
        {help && <pre className="doc">{tool.extended_description || 'This tool has no further help yet.'}</pre>}
        {error && <p className="notice error" role="alert"><AlertTriangle size={15} aria-hidden /><span>{error}</span></p>}
        {!error && loose.length > 0 && <p className="notice">{loose.length > 1 ? `Connect data to its ${loose.map((l) => l.label.toLowerCase()).join(' and ')} inputs.` : `Connect data to its ${loose[0].id === 'input' ? '' : `${loose[0].label.toLowerCase()} `}input on the left.`}</p>}
        {type === 'filter' && <FilterSettings params={params} set={set} columns={columns.input} />}
        {type === 'sort' && <SortSettings params={params} set={set} columns={columns.input} />}
        {type === 'join' && <JoinKeys params={params} set={set} left={columns.left} right={columns.right} />}
        {basic.map((f) => <SchemaField key={f.field} field={f} {...context} />)}
        {type === 'fileInput' && scan && <ScanNote scan={scan} />}
        {extra.length > 0 && (
          <div className="advanced">
            <button type="button" className="link" title="Settings most people can leave as they are" aria-expanded={advanced} onClick={() => setAdvanced(!advanced)}><ChevronRight size={14} className={cx('chevron', advanced && 'open')} />More settings</button>
            {advanced && extra.map((f) => <SchemaField key={f.field} field={f} {...context} />)}
          </div>
        )}
        <details className="note-field">
          <summary>Note on the canvas</summary>
          <Text value={params.note} set={(v) => set({ note: v })} placeholder="Shown under the tool" label="Note on the canvas" />
        </details>
      </div>
    </>
  )
}

function SchemaField({ field, node, params, set, columns, main, scan }) {
  const { field: name, type, label, placeholder, help, required } = field
  const value = params[name] ?? field.default
  const put = (v) => set({ [name]: v })
  const source = columns[field.source ?? main]
  const common = { value, set: put, label, placeholder }
  const wrap = (child, group = false) => <Field label={label} help={help} required={required} group={group}>{child}</Field>
  switch (type) {
    case 'boolean': return <Toggle value={value} set={put} label={label} help={help} />
    case 'select':
    case 'enum': return wrap(<Select {...common} options={(field.options ?? []).map(optionOf)} />)
    case 'number': return wrap(<NumberInput {...common} min={field.min} max={field.max} />)
    case 'password': return wrap(<Password {...common} />)
    case 'textarea': return wrap(<textarea aria-label={label} className={field.monospace ? 'mono' : undefined} rows={name === 'textContent' ? 10 : 4} value={typeof value === 'object' && value ? JSON.stringify(value, null, 2) : value ?? ''} placeholder={placeholder} spellCheck={false} onChange={(e) => put(e.target.value)} />)
    case 'code': return wrap(<Code language={field.language} value={value} onChange={put} columns={source ?? []} placeholder={placeholder} label={label} />, true)
    case 'expression': return wrap(<Expression {...common} columns={source} />, true)
    case 'column_select': return wrap(<ColumnSelect {...common} columns={source} required={required} placeholder={placeholder ?? 'Choose a column'} />, true)
    case 'column_multi_select': return wrap(<ColumnMulti {...common} columns={source} />, true)
    case 'chart_type': return wrap(<Chart {...common} options={field.options} />, true)
    case 'file': return wrap(<FileInput {...common} />, true)
    case 'save_file': return wrap(<SaveFile {...common} append={params.writeMode === 'append'} />, true)
    case 'excel_sheet': return wrap(<LoadedList {...common} every options={scan?.excel_sheets?.length ? scan.excel_sheets : null} placeholder={placeholder ?? 'First sheet'} title="List the sheets again" load={async () => (await api.get('/excel/sheets', { filePath: params.filePath ?? '' })).sheets} />, true)
    case 'google_worksheet': return wrap(<LoadedList {...common} title="List the tabs of this sheet" load={async () => (await api.get('/google/sheets/worksheets', { url: params.spreadsheet_id_or_url ?? '' })).worksheets} />, true)
    case 'schema_overrides': return wrap(<TypeOverrides {...common} columns={scan?.schema} />, true)
    case 'formula_array': return wrap(<Formulas {...common} columns={source} />, true)
    case 'select_rename_table': return wrap(<SelectColumns {...common} columns={source} />, true)
    case 'summarize_actions': return wrap(<Summarize {...common} columns={source} />, true)
    case 'dynamic_output_columns': return wrap(<OutputColumns {...common} />, true)
    case 'rule_list': return wrap(<Rules {...common} columns={source} field={field} />, true)
    case 'display_only': return <p className="muted">{label}</p>
    case 'help_text': return <p className="notice">{field.content}</p>
    case 'trigger': return <button type="button" className="button" title={label} onClick={() => useStore.getState().run()}>{label}</button>
    default: return wrap(<Text {...common} monospace={field.monospace} type={field.sensitive ? 'text' : undefined} key={node.id} />)
  }
}

/** Reads the columns of a chosen file a moment after its settings change. */
function useFileScan(id, type, params) {
  const [scan, setScan] = useState(null)
  const latest = useRef(0)
  const { filePath, fileType, excelSheet, csvDelimiter, csvEncoding, csvHeader, csvSkipRows, pdfExtractionMode, includeSourceFile, schemaOverrides, process_local: local } = params
  const key = JSON.stringify({ filePath, fileType, excelSheet, csvDelimiter, csvEncoding, csvHeader, csvSkipRows, pdfExtractionMode, includeSourceFile, schemaOverrides, process_local: local })
  useEffect(() => {
    if (type !== 'fileInput') return
    const turn = ++latest.current
    const { filePath: path, ...options } = JSON.parse(key)
    if (!path?.trim()) {
      setScan(null)
      return
    }
    const timer = setTimeout(async () => {
      let reply
      try {
        reply = await api.post('/tools/file-scan', { file_path: path, options })
      } catch (error) {
        reply = { error: error.message }
      }
      if (turn !== latest.current) return
      setScan((old) => ({ ...reply, excel_sheets: reply.excel_sheets ?? old?.excel_sheets }))
      useStore.getState().setScan(id, reply.schema ?? null)
    }, 350)
    return () => clearTimeout(timer)
  }, [key, id, type])
  return scan
}

function ScanNote({ scan }) {
  if (scan.error) return <p className="notice error" role="alert"><AlertTriangle size={15} aria-hidden /><span>{scan.error}</span></p>
  return (
    <div className="scan">
      <p><b>{scan.row_count.toLocaleString()}</b> rows, <b>{scan.column_count}</b> columns <span className="badge">{scan.detected_type}</span></p>
      {scan.notes?.map((n) => <p key={n} className="warn-text">{n}</p>)}
      <div className="mini-table">
        <table>
          <thead><tr>{scan.schema.slice(0, 12).map((c) => <th key={c.name}>{c.name}</th>)}</tr></thead>
          <tbody>{scan.preview.slice(0, 5).map((row, i) => <tr key={i}>{scan.schema.slice(0, 12).map((c) => <td key={c.name}>{row[c.name] === null || row[c.name] === undefined ? <i>empty</i> : String(typeof row[c.name] === 'object' ? JSON.stringify(row[c.name]) : row[c.name]).slice(0, 60)}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </div>
  )
}

function Swatches({ colors, value, set, label }) {
  return (
    <Field label={label} group>
      <div className="swatches">{colors.map((c) => <button type="button" key={c} style={{ background: c }} className={cx(value === c && 'active')} title={`Use this colour (${c})`} aria-label={`Colour ${c}`} aria-pressed={value === c} onClick={() => set(c)} />)}
        <input type="color" value={/^#[0-9a-f]{6}$/i.test(value) ? value : colors[0]} title="Any colour" aria-label="Any colour" onChange={(e) => set(e.target.value)} />
      </div>
    </Field>
  )
}

function ContainerSettings({ node }) {
  const { setData, unwrap } = useStore.getState()
  const { enabled = true, minimized = false, color = BOX_COLORS[0] } = node.data
  return (
    <>
      <Head node={node} subtitle="Container" />
      <div className="inspector-body">
        <Toggle value={enabled} set={(v) => setData(node.id, { enabled: v })} label="Run the tools inside" help="Off: they are skipped, and nothing after them gets their data." />
        <Toggle value={minimized} set={(v) => setData(node.id, { minimized: v })} label="Fold" />
        <Swatches label="Colour" colors={BOX_COLORS} value={color} set={(c) => setData(node.id, { color: c })} />
        <button type="button" className="button" title="Remove the container and keep its tools" onClick={() => unwrap(node.id)}>Remove the container, keep its tools</button>
      </div>
    </>
  )
}

function CommentSettings({ node }) {
  const { setParams, setData } = useStore.getState()
  const p = node.data.parameters
  const set = (values) => setParams(node.id, values)
  return (
    <>
      <Head node={node} subtitle="Comment" />
      <div className="inspector-body">
        <Field label="Text"><textarea rows={6} value={p.text ?? ''} onChange={(e) => set({ text: e.target.value })} /></Field>
        <Swatches label="Colour" colors={NOTE_COLORS} value={node.data.color ?? p.bgColor ?? NOTE_COLORS[0]} set={(c) => setData(node.id, { color: c })} />
        <Field label="Text size"><NumberInput value={p.fontSize ?? 14} set={(v) => set({ fontSize: v || 14 })} min={8} max={72} /></Field>
        <Toggle value={p.isBold} set={(v) => set({ isBold: v })} label="Bold" />
        <Toggle value={p.isItalic} set={(v) => set({ isItalic: v })} label="Italic" />
      </div>
    </>
  )
}
