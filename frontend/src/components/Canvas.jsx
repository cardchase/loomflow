import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Background, BaseEdge, EdgeLabelRenderer, getBezierPath, getSmoothStepPath, getStraightPath, MiniMap, ReactFlow, SelectionMode } from '@xyflow/react'
import {
  Box, BoxSelect, ClipboardPaste, Copy, DatabaseZap, Eraser, Hand, LayoutGrid, Map as MapIcon, Maximize, Minus, Paintbrush, PaintBucket, Plus, Redo2, Scissors, ScanSearch, SquareDashedMousePointer, Trash2, Undo2, X,
} from 'lucide-react'
import { fitOptions, isTool, makesLoop, visibleGraph } from '../lib/graph'
import { useStore, useTab } from '../store'
import { CommentNode, ContainerNode, ToolNode } from './nodes'
import { IconButton } from './ui'
import { Welcome } from './Welcome'

const PATHS = { default: getBezierPath, smoothstep: getSmoothStepPath, step: (p) => getSmoothStepPath({ ...p, borderRadius: 0 }), straight: getStraightPath }

function Wire({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, selected, data, markerEnd, deletable }) {
  const [path, x, y] = PATHS[data?.shape ?? 'default']({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition })
  return (
    <>
      <BaseEdge id={id} path={path} markerEnd={markerEnd} interactionWidth={22} />
      {selected && deletable !== false && (
        <EdgeLabelRenderer>
          <button type="button" className="wire-remove nodrag nopan" style={{ transform: `translate(-50%, -50%) translate(${x}px, ${y}px)` }} title="Remove this wire" aria-label="Remove this wire" onClick={() => useStore.getState().removeEdges([id])}><X size={12} /></button>
        </EdgeLabelRenderer>
      )}
    </>
  )
}

const edgeTypes = { wire: Wire }

export function Canvas() {
  const tabId = useStore((s) => s.activeId)
  const nodes = useTab((t) => t.nodes)
  const edges = useTab((t) => t.edges)
  const viewport = useTab((t) => t.viewport)
  const running = useTab((t) => t.running)
  const tools = useStore((s) => s.tools)
  const settings = useStore((s) => s.settings)
  const mode = useStore((s) => s.canvasMode)
  const [overWire, setOverWire] = useState(null)
  const { changeNodes, changeEdges, addWire, addTool, remember, settle, setFlow, setViewport, removeNodes, removeEdges } = useStore.getState()
  const box = useRef(null)
  const flow = useRef(null)

  const types = useMemo(() => {
    const known = { ...Object.fromEntries(Object.keys(tools).map((id) => [id, ToolNode])), container: ContainerNode, comment: CommentNode }
    // Tools this version doesn't have are still drawn, so nothing disappears from a file.
    return new Proxy(known, { get: (all, id) => all[id] ?? ToolNode })
  }, [tools])
  const shown = useMemo(() => {
    const view = visibleGraph(nodes, edges)
    return {
      nodes: view.nodes.map((n) => (n.type === 'container' ? { ...n, zIndex: -2, dragHandle: undefined } : n.type === 'comment' ? { ...n, zIndex: -1 } : n)),
      edges: view.edges.map((e) => ({ ...e, type: 'wire', animated: settings.animatedWires || running, className: overWire === e.id ? 'drop' : undefined, data: { shape: settings.wireStyle } })),
    }
  }, [nodes, edges, settings.animatedWires, settings.wireStyle, running, overWire])

  useEffect(() => () => setFlow(null), [setFlow])

  const wireAt = (e) => document.elementsFromPoint(e.clientX, e.clientY).find((x) => x.closest?.('.react-flow__edge'))?.closest('.react-flow__edge')?.dataset.id ?? null
  const onDragOver = (e) => {
    if (!e.dataTransfer.types.includes('application/loomflow')) return
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
    const wire = wireAt(e)
    if (wire !== overWire) setOverWire(wire)
  }
  const onDrop = (e) => {
    const type = e.dataTransfer.getData('application/loomflow')
    setOverWire(null)
    if (!type) return
    e.preventDefault()
    const wire = wireAt(e)
    addTool(type, flow.current.screenToFlowPosition({ x: e.clientX, y: e.clientY }), { edgeId: edges.some((x) => x.id === wire) ? wire : null })
    box.current?.focus()
  }
  const valid = useCallback((c) => !makesLoop(c.source, c.target, edges), [edges])
  const onDelete = ({ nodes: goneNodes, edges: goneEdges }) => {
    if (goneNodes.length) removeNodes(goneNodes.map((n) => n.id))
    else if (goneEdges.length) removeEdges(goneEdges.map((e) => e.id))
  }

  return (
    <div className="canvas" ref={box} tabIndex={-1} onDrop={onDrop} onDragOver={onDragOver} onDragLeave={() => setOverWire(null)}>
      <ReactFlow
        key={tabId} nodes={shown.nodes} edges={shown.edges} nodeTypes={types} edgeTypes={edgeTypes} colorMode={settings.theme} onInit={(f) => { flow.current = f; setFlow(f) }}
        onNodesChange={changeNodes} onEdgesChange={changeEdges} onConnect={addWire} isValidConnection={valid} onDelete={onDelete}
        onNodeDragStart={remember} onSelectionDragStart={remember} onNodeDragStop={(_, __, moved) => settle(moved.map((n) => n.id))} onSelectionDragStop={(_, moved) => settle(moved.map((n) => n.id))}
        onMoveEnd={(_, v) => setViewport(tabId, v)} {...(viewport ? { defaultViewport: viewport } : { fitView: true, fitViewOptions: fitOptions(settings.minimap) })}
        panOnDrag={mode === 'pan' ? [0, 1, 2] : [1, 2]} selectionOnDrag={mode === 'select'} selectionMode={SelectionMode.Partial} multiSelectionKeyCode={['Shift', 'Meta', 'Control']}
        deleteKeyCode={['Delete', 'Backspace']} minZoom={0.15} maxZoom={2.5} connectionRadius={34} elevateNodesOnSelect={false} zoomOnDoubleClick={false} nodeDragThreshold={3}
        aria-label="Workflow canvas"
      >
        {settings.canvasBackground !== 'none' && <Background variant={settings.canvasBackground} gap={22} size={settings.canvasBackground === 'dots' ? 1.4 : 1} />}
        {settings.minimap && nodes.length > 0 && <MiniMap pannable zoomable ariaLabel="Map of the workflow" nodeStrokeWidth={0} nodeBorderRadius={12} nodeColor={(n) => (isTool(n) ? `var(--cat-${tools[n.type]?.category ?? 'other'})` : 'var(--line)')} />}
      </ReactFlow>
      {!nodes.length && <Welcome />}
      <CanvasBar />
      <ZoomBar />
    </div>
  )
}

function CanvasBar() {
  const mode = useStore((s) => s.canvasMode)
  const chosen = useTab((t) => t.nodes.filter((n) => n.selected).length + t.edges.filter((e) => e.selected).length)
  const undoable = useTab((t) => t.past.length > 0)
  const redoable = useTab((t) => t.future.length > 0)
  const oneTool = useTab((t) => {
    const all = t.nodes.filter((n) => n.selected)
    return all.length === 1 && isTool(all[0]) ? all[0] : null
  })
  const cached = useTab((t) => t.nodes.some((n) => n.data.parameters?.isCached))
  const s = useStore.getState()
  const cacheAndRun = () => {
    s.setParams(oneTool.id, { isCached: true })
    s.run()
  }
  return (
    <div className="canvas-bar" role="toolbar" aria-label="Edit">
      <IconButton icon={Hand} title="Move the canvas" active={mode === 'pan'} onClick={() => s.setCanvasMode('pan')} />
      <IconButton icon={BoxSelect} title="Select with a box" active={mode === 'select'} onClick={() => s.setCanvasMode('select')} />
      <IconButton icon={SquareDashedMousePointer} title="Select all (Ctrl+A)" onClick={s.selectAll} />
      <span className="divider" />
      <IconButton icon={Undo2} title="Undo (Ctrl+Z)" disabled={!undoable} onClick={s.undo} />
      <IconButton icon={Redo2} title="Redo (Ctrl+Y)" disabled={!redoable} onClick={s.redo} />
      <span className="divider" />
      <IconButton icon={Copy} title="Copy (Ctrl+C)" disabled={!chosen} onClick={() => s.copy()} />
      <IconButton icon={Scissors} title="Cut (Ctrl+X)" disabled={!chosen} onClick={() => s.copy(true)} />
      <IconButton icon={ClipboardPaste} title="Paste (Ctrl+V)" onClick={s.paste} />
      <IconButton icon={Trash2} title="Delete (Del)" disabled={!chosen} onClick={s.removeSelected} />
      <span className="divider" />
      <IconButton icon={Paintbrush} title="Copy this tool's settings" disabled={!oneTool} onClick={s.copyConfig} />
      <IconButton icon={PaintBucket} title="Paste settings into the selected tools" disabled={!chosen} onClick={s.pasteConfig} />
      <IconButton icon={Box} title="Put the selected tools in a container (Ctrl+G)" disabled={!chosen} onClick={s.wrap} />
      <IconButton icon={LayoutGrid} title="Arrange the workflow neatly" onClick={s.arrange} />
      <span className="divider" />
      <IconButton icon={DatabaseZap} label="Cache & run" title="Keep this tool's result and run. Until something before it changes, the tools before it won't run again." disabled={!oneTool} onClick={cacheAndRun} />
      {cached && <IconButton icon={Eraser} label="Clear cache" title="Run every tool again next time" onClick={s.clearCache} />}
    </div>
  )
}

function ZoomBar() {
  const flow = useStore((s) => s.flow)
  const minimap = useStore((s) => s.settings.minimap)
  const { setSettings } = useStore.getState()
  const full = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.())
  return (
    <div className="zoom-bar" role="toolbar" aria-label="View">
      <IconButton icon={Plus} title="Zoom in" onClick={() => flow?.zoomIn({ duration: 150 })} />
      <IconButton icon={Minus} title="Zoom out" onClick={() => flow?.zoomOut({ duration: 150 })} />
      <IconButton icon={ScanSearch} title="Show the whole workflow" onClick={() => flow?.fitView({ duration: 300, ...fitOptions(minimap) })} />
      <IconButton icon={MapIcon} title={minimap ? 'Hide the map' : 'Show the map'} active={minimap} onClick={() => setSettings({ minimap: !minimap })} />
      <IconButton icon={Maximize} title="Full screen" onClick={full} />
    </div>
  )
}
