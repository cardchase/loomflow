import { memo, useState } from 'react'
import { Handle, NodeResizer, Position, useStore as useFlow } from '@xyflow/react'
import { AlertTriangle, Check, ChevronDown, ChevronRight, Clock, DatabaseZap, Loader2, Power, SkipForward, Ungroup, X } from 'lucide-react'
import { cx } from '../lib/cx'
import { inputsOf, labelOf, outputsOf } from '../lib/graph'
import { BOX_COLORS, iconFor, NOTE_COLORS } from '../lib/icons'
import { noteFor, number } from '../lib/summary'
import { useStore, useTab } from '../store'
import { IconButton } from './ui'

const spread = (i, count) => `${((i + 1) / (count + 1)) * 100}%`

function Ports({ list, type, connected, node }) {
  const vertical = useStore((s) => s.settings.direction === 'vertical')
  const side = type === 'target' ? (vertical ? Position.Top : Position.Left) : vertical ? Position.Bottom : Position.Right
  return list.map((p, i) => (
    <Handle
      key={p.id} id={p.id} type={type} position={side} style={vertical ? { left: spread(i, list.length) } : { top: spread(i, list.length) }}
      className={cx('port', p.short && 'lettered', connected.has(p.id) && 'connected', p.optional && 'optional')} data-port={p.id}
      title={`${p.label}${p.optional ? ' (optional)' : ''}. ${type === 'source' ? 'Drag to another tool to connect it. Click to see its rows.' : 'Click to see the rows coming in.'}`}
      onClick={(e) => { e.stopPropagation(); useStore.getState().selectNodes([node]); useStore.getState().setPort(node, `${type === 'target' ? 'in' : 'out'}:${p.id}`) }}
    >{p.short}</Handle>
  ))
}

const STATUS = {
  running: [Loader2, 'Running'], waiting: [Clock, 'Waiting to run'], success: [Check, 'Finished'], error: [AlertTriangle, 'Failed'], skipped: [SkipForward, 'Skipped'],
}

export const ToolNode = memo(function ToolNode({ id, type, data, selected }) {
  const tool = useStore((s) => s.tools[type])
  const result = useTab((t) => t.results[id])
  const stale = useTab((t) => t.stale[id])
  const wires = useTab((t) => t.edges.filter((e) => e.source === id || e.target === id).map((e) => (e.source === id ? `o${e.sourceHandle}` : `i${e.targetHandle}`)).join('|'))
  const far = useFlow((s) => s.transform[2] < 0.55)
  const Icon = iconFor(tool)
  const p = data.parameters
  const status = result?.status
  const [StatusIcon, words] = STATUS[status] ?? []
  const used = (kind) => new Set(wires.split('|').filter((w) => w[0] === kind).map((w) => w.slice(1)))
  const note = p.note || noteFor(type, p)
  const outputs = outputsOf(tool)
  const counts = ['success', 'skipped'].includes(status) && !far && (result.ports
    ? outputs.filter((o) => result.ports[o.id]).map((o) => `${o.short ?? o.label}: ${number(result.ports[o.id].row_count)}`).join('  ')
    : result.schema?.length && !result.schema.some((c) => c.name.startsWith('__loomflow')) ? `${number(result.row_count)} ${result.row_count === 1 ? 'row' : 'rows'}` : '')
  return (
    <div className={cx('tool-node', selected && 'selected', status, stale && 'stale', p.isCached && 'cached')} data-cat={tool?.category ?? 'other'} data-tool={type}>
      <Ports list={inputsOf(tool)} type="target" connected={used('i')} node={id} />
      <div className="tool-face" title={result?.error ? `${labelOf({ type, data })}: ${result.error}` : `${labelOf({ type, data })}: ${tool?.description ?? 'This tool is not part of this version of Loomflow.'}`}>
        <Icon size={22} aria-hidden />
      </div>
      {StatusIcon && (
        <span className={cx('status', status, stale && 'stale')} title={stale && status !== 'running' && status !== 'waiting' ? 'Changed since the last run' : words}><StatusIcon size={11} className={status === 'running' ? 'spin' : undefined} aria-label={words} /></span>
      )}
      {p.isCached && <span className="cache-mark" title="Its last result is reused until something before it changes"><DatabaseZap size={11} /></span>}
      {status === 'running' && <button type="button" className="node-stop nodrag" title="Stop this tool" aria-label="Stop this tool" onClick={() => useStore.getState().stopNode(id)}><X size={11} /></button>}
      <Ports list={outputs} type="source" connected={used('o')} node={id} />
      <div className="tool-text">
        <b>{labelOf({ type, data })}</b>
        {note && !far && <span className="note">{note}</span>}
        {counts && <span className="count">{counts}</span>}
      </div>
    </div>
  )
})

export const ContainerNode = memo(function ContainerNode({ id, data, selected }) {
  const { setData, unwrap } = useStore.getState()
  const inside = useTab((t) => t.nodes.filter((n) => n.parentId === id).length)
  const failed = useTab((t) => t.nodes.some((n) => n.parentId === id && t.results[n.id]?.status === 'error'))
  const vertical = useStore((s) => s.settings.direction === 'vertical')
  const { enabled = true, minimized = false } = data
  return (
    <div className={cx('container-node', selected && 'selected', !enabled && 'off', minimized && 'minimized')} style={{ '--box': data.color ?? BOX_COLORS[0] }}>
      <NodeResizer isVisible={selected && !minimized} minWidth={180} minHeight={110} onResizeStart={() => useStore.getState().remember()} />
      <header>
        <IconButton icon={minimized ? ChevronRight : ChevronDown} size={15} className="nodrag" title={minimized ? 'Unfold' : 'Fold'} onClick={() => setData(id, { minimized: !minimized })} />
        <b title={labelOf({ type: 'container', data })}>{labelOf({ type: 'container', data })}</b>
        {failed && <AlertTriangle size={14} className="danger-text" aria-label="A tool in here failed" />}
        <small>{enabled ? `${inside} tool${inside === 1 ? '' : 's'}` : 'Off'}</small>
        <IconButton icon={Power} size={14} className="nodrag" active={enabled} title={enabled ? 'Switch off: skip the tools inside' : 'Switch on'} onClick={() => setData(id, { enabled: !enabled })} />
        {!minimized && <IconButton icon={Ungroup} size={14} className="nodrag" title="Remove the container and keep its tools" onClick={() => unwrap(id)} />}
      </header>
      {minimized && (
        <>
          <Handle id="input" type="target" position={vertical ? Position.Top : Position.Left} className="port quiet" isConnectable={false} />
          <Handle id="output" type="source" position={vertical ? Position.Bottom : Position.Right} className="port quiet" isConnectable={false} />
        </>
      )}
      {!inside && !minimized && <p className="muted">Drag tools in here</p>}
    </div>
  )
})

export const CommentNode = memo(function CommentNode({ id, data, selected }) {
  const [editing, setEditing] = useState(false)
  const p = data.parameters
  const style = { background: data.color ?? p.bgColor ?? NOTE_COLORS[0], color: p.textColor ?? '#1f2937', fontWeight: p.isBold ? 700 : 400, fontStyle: p.isItalic ? 'italic' : 'normal', fontSize: Number(p.fontSize) || 14 }
  return (
    <div className={cx('comment-node', selected && 'selected')} style={style} title="Double-click to edit" onDoubleClick={() => setEditing(true)}>
      <NodeResizer isVisible={selected} minWidth={110} minHeight={40} onResizeStart={() => useStore.getState().remember()} />
      {editing ? (
        <textarea
          className="nodrag nowheel" autoFocus defaultValue={p.text} aria-label="Comment"
          onBlur={(e) => { if (e.target.value !== p.text) useStore.getState().setParams(id, { text: e.target.value }); setEditing(false) }}
          onKeyDown={(e) => { e.stopPropagation(); if (e.key === 'Escape') e.target.blur() }}
        />
      ) : <div>{p.text || <span className="faded">Double-click to write a note</span>}</div>}
    </div>
  )
})
