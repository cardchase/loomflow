import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { BarChart3, ChevronDown, ChevronUp, ClipboardCopy, ClipboardList, Download, ExternalLink, Rows3, ScrollText, Table2, WrapText } from 'lucide-react'
import { cx } from '../lib/cx'
import { api, API_BASE, saveFile, url } from '../lib/api'
import { inputsOf, isTool, labelOf, outputsOf } from '../lib/graph'
import { number } from '../lib/summary'
import { useStore, useTab } from '../store'
import { Insights } from './Insights'
import { IconButton } from './ui'

const Grid = lazy(() => import('./Grid'))
const HTML = '__loomflow_html_payload__'
const FIRST = 1000
const MOST = 100_000

export function Results({ open, setOpen }) {
  const node = useTab((t) => {
    const chosen = t.nodes.filter((n) => n.selected)
    return chosen.length === 1 && isTool(chosen[0]) ? chosen[0] : null
  })
  const failures = useTab((t) => Object.values(t.results).filter((r) => r.status === 'error').length)
  const [view, setView] = useState('data')
  const views = [['data', 'Data', Table2], ['insights', 'Insights', BarChart3], ['log', 'Log', ScrollText]]
  const show = (id) => {
    setView(id)
    setOpen(true)
  }
  return (
    <section className={cx('results', !open && 'closed')} aria-label="Results">
      <div className="results-head">
        <div className="results-tabs" role="tablist">
          {views.map(([id, label, Icon]) => (
            <button type="button" role="tab" key={id} aria-selected={view === id && open} className={cx(view === id && open && 'active')} title={{ data: 'The rows coming out of the selected tool', insights: 'How the values of each column are spread', log: 'What happened during the run' }[id]} onClick={() => show(id)}>
              <Icon size={14} aria-hidden />{label}{id === 'log' && failures > 0 && <span className="count-badge">{failures}</span>}
            </button>
          ))}
        </div>
        <div className="results-tools" id="results-tools" />
        <IconButton icon={open ? ChevronDown : ChevronUp} title={open ? 'Hide the results' : 'Show the results'} onClick={() => setOpen(!open)} />
      </div>
      {open && (view === 'log' ? <Log node={node} /> : <Data node={node} insights={view === 'insights'} />)}
    </section>
  )
}

/** Which table to look at: one of the selected tool's outputs, or what comes into it. */
function usePorts(node) {
  const tools = useStore((s) => s.tools)
  const edges = useTab((t) => t.edges)
  const results = useTab((t) => t.results)
  const chosen = useTab((t) => t.port[node?.id])
  return useMemo(() => {
    if (!node) return {}
    const tool = tools[node.type]
    const outputs = outputsOf(tool).map((o) => ({ key: `out:${o.id}`, label: o.label, id: node.id, port: o.id }))
    const inputs = inputsOf(tool).flatMap((i) => {
      const wires = edges.filter((e) => e.target === node.id && e.targetHandle === i.id)
      return wires.map((w, at) => ({ key: `in:${i.id}${at ? `:${at}` : ''}`, label: `${i.label === 'Input' ? 'Incoming' : `${i.label} in`}${wires.length > 1 ? ` ${at + 1}` : ''}`, id: w.source, port: w.sourceHandle, input: true }))
    })
    const all = [...outputs, ...inputs].map((p) => {
      const result = results[p.id]
      const table = result?.ports ? result.ports[p.port] : result
      return { ...p, result, table: table?.schema?.length ? table : null }
    })
    // The main output of a join is J, not the unmatched rows that come first.
    const best = all.find((p) => p.key === 'out:J' && p.table) ?? all.find((p) => p.table) ?? all[0]
    return { ports: all, current: all.find((p) => p.key === chosen) ?? best }
  }, [node, tools, edges, results, chosen])
}

function Empty({ title, children }) {
  return <div className="blank"><p><b>{title}</b></p>{children && <p>{children}</p>}</div>
}

function Data({ node, insights }) {
  const { ports, current } = usePorts(node)
  const running = useTab((t) => t.running)
  const stale = useTab((t) => t.stale[current?.id])
  const session = useStore((s) => s.activeId)
  const { setPort, run } = useStore.getState()
  const [limit, setLimit] = useState(FIRST)
  const [loaded, setLoaded] = useState(null)
  const { wrapText, compactGrid } = useStore((s) => s.settings)
  const { setSettings, toast } = useStore.getState()
  const { table, result } = current ?? {}
  const html = table?.schema.some((c) => c.name === HTML)
  const key = `${session}|${current?.id}|${current?.port}`

  useEffect(() => setLimit(FIRST), [key])
  useEffect(() => {
    setLoaded(null)
    if (!table || html || insights || table.row_count <= table.preview.length) return
    let live = true
    const [sessionId, id, port] = key.split('|')
    api.get('/node/data', { session_id: sessionId, node_id: id, port, limit }).then((d) => live && setLoaded(d.rows.length ? d.rows : null)).catch((e) => live && toast(e.message, 'error'))
    return () => { live = false }
  }, [key, table, limit, html, insights, toast])

  if (!node) return <Empty title="No tool selected">Select a tool to see its rows here.</Empty>
  const rows = loaded ?? table?.preview ?? []
  const copy = async (heads) => {
    const cell = (v) => { const text = v === null || v === undefined ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v); return /[\t\n"]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text }
    const names = table.schema.map((c) => c.name)
    const text = [...(heads ? [names.map(cell).join('\t')] : []), ...rows.map((r) => names.map((n) => cell(r[n])).join('\t'))].join('\n')
    try {
      await navigator.clipboard.writeText(text)
      toast(`Copied ${number(rows.length)} rows.`, 'success')
    } catch {
      toast('The browser did not allow copying. Download the CSV instead.', 'error')
    }
  }
  return (
    <div className="data">
      <div className="data-bar">
        <b>{labelOf(node)}</b>
        {ports.length > 1 && (
          <div className="segments small" role="group" aria-label="Table to show">
            {ports.map((p) => <button type="button" key={p.key} className={cx(p.key === current.key && 'active', p.input && 'input')} title={`${p.input ? 'Rows coming in' : 'Rows going out'}: ${p.label}`} onClick={() => setPort(node.id, p.key)}>{p.label}{p.table && <small>{number(p.table.row_count)}</small>}</button>)}
          </div>
        )}
        {stale && !running && <button type="button" className="link stale-note" title="Run again" onClick={() => run()}>Changed since the last run. Run again</button>}
        {table && !html && (
          <span className="right">
            <IconButton icon={ClipboardCopy} size={14} title="Copy the rows shown, with column names" onClick={() => copy(true)} />
            <IconButton icon={ClipboardList} size={14} title="Copy the rows shown, without column names" onClick={() => copy(false)} />
            <IconButton icon={WrapText} size={14} title="Wrap long text" active={wrapText} onClick={() => setSettings({ wrapText: !wrapText })} />
            <IconButton icon={Rows3} size={14} title="Narrow columns" active={compactGrid} onClick={() => setSettings({ compactGrid: !compactGrid })} />
            <a className="icon-button with-label" href={url('/download/csv', { nodeId: current.id, portId: current.port, session_id: session })} title="Download every row as CSV"><Download size={14} aria-hidden /><span>CSV</span></a>
          </span>
        )}
      </div>
      {result?.status === 'error' && !current.input ? <div className="failure" role="alert"><b>This tool failed</b><p>{result.error}</p></div>
        : !table ? (running ? <Empty title="Running…" /> : result?.status === 'skipped' ? <Empty title="Skipped">{result.logs?.at(-1)}</Empty>
          : result?.status === 'success' ? <Empty title="No rows here">{outputsOf(useStore.getState().tools[node.type]).length ? 'This output is empty.' : 'This tool finished. It has no output of its own.'}</Empty> : <Empty title="Nothing to show yet">Press Run to see the data.</Empty>)
          : html ? <Report rows={table.preview} name={labelOf(node)} count={table.row_count} />
            : insights ? <Insights session={session} id={current.id} port={current.port} table={table} />
              : (
                <>
                  <Suspense fallback={<Empty title="Loading…" />}><Grid key={key} schema={table.schema} rows={rows} wrap={wrapText} narrow={compactGrid} /></Suspense>
                  <footer>
                    <span>{number(table.row_count)} {table.row_count === 1 ? 'row' : 'rows'}, {table.column_count} {table.column_count === 1 ? 'column' : 'columns'}</span>
                    {result.duration_ms > 0 && <span>{result.duration_ms < 1000 ? `${Math.round(result.duration_ms)} ms` : `${(result.duration_ms / 1000).toFixed(1)} s`}</span>}
                    {rows.length < table.row_count && <span className="muted" title="Sorting and filtering here only covers the rows that are loaded">Showing the first {number(rows.length)}</span>}
                    {rows.length < table.row_count && limit === FIRST && <button type="button" className="link" title="Load more rows" onClick={() => setLimit(MOST)}>Load {table.row_count > MOST ? `${number(MOST)} rows` : 'all rows'}</button>}
                  </footer>
                </>
              )}
    </div>
  )
}

const LOCAL_PLOTLY = `${API_BASE || window.location.origin}/api/assets/plotly.min.js`
// Integrity and origin checks belong to the original address, so the whole tag is replaced.
const withLocalPlotly = (html) => html.replace(/<script[^>]+src="https:\/\/cdn\.plot\.ly\/plotly[^"]*"[^>]*><\/script>/g, `<script src="${LOCAL_PLOTLY}"></script>`)

function Report({ rows, name, count }) {
  const [at, setAt] = useState(0)
  const html = rows[Math.min(at, rows.length - 1)]?.[HTML] ?? ''
  const page = useMemo(() => withLocalPlotly(html), [html])
  const open = () => {
    const link = URL.createObjectURL(new Blob([page], { type: 'text/html' }))
    window.open(link, '_blank', 'noopener')
    setTimeout(() => URL.revokeObjectURL(link), 60_000)
  }
  return (
    <div className="report">
      <div className="report-bar">
        {count > 1 && <label>Page <select value={at} aria-label="Page" onChange={(e) => setAt(Number(e.target.value))}>{rows.map((_, i) => <option key={i} value={i}>{i + 1}</option>)}</select></label>}
        <IconButton icon={ExternalLink} size={14} label="Open" title="Open in a new tab" onClick={open} />
        <IconButton icon={Download} size={14} label="HTML" title="Save as a web page" onClick={() => saveFile(`${name}.html`, html, 'text/html')} />
      </div>
      {/* Scripts in a report run on their own, without access to Loomflow. */}
      <iframe title={`${name} report`} srcDoc={page} sandbox="allow-scripts allow-popups allow-downloads" />
    </div>
  )
}

function Log({ node }) {
  const logs = useTab((t) => t.logs)
  const results = useTab((t) => t.results)
  const nodes = useTab((t) => t.nodes)
  const { selectNodes, reveal } = useStore.getState()
  const own = node && results[node.id]
  const failed = nodes.filter((n) => results[n.id]?.status === 'error')
  if (!logs.length && !own?.logs?.length) return <Empty title="The log is empty">Run the workflow to see what each step did.</Empty>
  return (
    <div className="log">
      {failed.map((n) => <button type="button" key={n.id} className="failure" title={`Go to ${labelOf(n)}`} onClick={() => { selectNodes([n.id]); reveal(n.id, true) }}><b>{labelOf(n)}</b><span>{results[n.id].error}</span></button>)}
      {own?.logs?.length > 0 && <><h3>{labelOf(node)}</h3><pre>{own.logs.join('\n')}</pre></>}
      <h3>Whole run</h3>
      <pre>{logs.join('\n')}</pre>
    </div>
  )
}
