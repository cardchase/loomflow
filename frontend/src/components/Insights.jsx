import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { familyOf } from '../lib/schema'
import { number } from '../lib/summary'
import { TypeDot } from '../fields/basic'

const short = (v) => (typeof v === 'number' ? v.toLocaleString(undefined, { maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 2 }) : String(v).replace('T00:00:00', '').replace('T', ' ').slice(0, 19))
const share = (part, whole) => (whole ? (part / whole) * 100 : 0)
const percent = (n) => `${n > 0 && n < 0.1 ? '<0.1' : n.toLocaleString(undefined, { maximumFractionDigits: 1 })}%`

/** A card for each column: how full it is, and how its values are spread. */
export function Insights({ session, id, port, table }) {
  const [state, setState] = useState(null)
  useEffect(() => {
    let live = true
    setState(null)
    api.get('/node/profile', { session_id: session, node_id: id, port }).then((d) => live && setState(d)).catch((e) => live && setState({ error: e.message }))
    return () => { live = false }
  }, [session, id, port, table])
  if (!state) return <div className="blank"><p>Reading the columns…</p></div>
  if (state.error) return <div className="blank"><p>{state.error}</p></div>
  const rows = state.row_count
  return (
    <div className="insights">
      {state.columns.map((c) => {
        const missing = c.nulls + c.blanks
        return (
          <article key={c.name}>
            <h3><TypeDot type={c.type} /><span title={c.name}>{c.name}</span></h3>
            <div className="fill" title={`${number(rows - missing)} filled, ${number(missing)} missing`}><i style={{ width: `${100 - share(missing, rows)}%` }} /></div>
            <p className="facts"><span>{missing ? `${percent(share(missing, rows))} missing` : 'Nothing missing'}</span>{c.unique !== null && <span>{number(c.unique)} different</span>}</p>
            {c.bins && <Histogram bins={c.bins} min={c.min} max={c.max} date={familyOf(c.type) === 'date'} />}
            {c.top && (c.unique === rows - c.nulls && rows > 6 ? <p className="muted">Every value is different, such as “{c.top[0].value.slice(0, 40)}”.</p> : (
              <ul className="top">
                {c.top.slice(0, 5).map((t) => <li key={t.value} title={`${t.value}: ${number(t.count)} rows`}><i style={{ width: `${share(t.count, c.top[0].count)}%` }} /><span>{t.value === '' ? '(empty)' : t.value}</span><b>{percent(share(t.count, rows))}</b></li>)}
              </ul>
            ))}
            {c.mean !== undefined && <p className="facts"><span>Average <b>{short(c.mean)}</b></span><span>Median <b>{short(c.median)}</b></span></p>}
          </article>
        )
      })}
      {table.column_count > state.columns.length && <p className="muted">Only the first {state.columns.length} columns are shown.</p>}
    </div>
  )
}

function Histogram({ bins, min, max, date }) {
  const top = Math.max(...bins)
  const edge = (i) => min + ((max - min) * i) / bins.length
  return (
    <div className="histogram">
      <div>{bins.map((b, i) => <i key={i} style={{ height: `${b ? Math.max(4, share(b, top)) : 0}%` }} title={date || bins.length === 1 ? `${number(b)} rows` : `${short(edge(i))} to ${short(edge(i + 1))}: ${number(b)} rows`} />)}</div>
      <p><span>{short(min)}</span><span>{min !== max && short(max)}</span></p>
    </div>
  )
}
