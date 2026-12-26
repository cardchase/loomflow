// Everything about the shape of a workflow. No React and no state in here.
import { Graph, layout } from '@dagrejs/dagre'

export const isTool = (node) => node.type !== 'container' && node.type !== 'comment'
export const labelOf = (node) => node?.data?.parameters?.label || node?.data?.label || node?.type || 'Tool'
export const inputsOf = (tool) => tool?.inputs ?? [{ id: 'input', label: 'Input' }]
export const outputsOf = (tool) => tool?.outputs ?? [{ id: 'output', label: 'Output' }]
export const NODE_SIZE = 48

export const nextId = (nodes) => {
  const used = nodes.map((n) => Number(/^node_(\d+)$/.exec(n.id)?.[1] ?? 0)).filter((n) => n < 1e6)
  return Math.max(0, ...used) + 1
}

export const makeEdge = (source, sourceHandle, target, targetHandle) => ({
  id: `e-${source}-${sourceHandle}-${target}-${targetHandle}`, source, sourceHandle, target, targetHandle,
})

/** Reads any saved workflow, old or new, and leaves out what only mattered on screen. */
export function readWorkflow(raw, tools) {
  if (!raw || !Array.isArray(raw.nodes)) throw new Error('This file is not a Loomflow workflow.')
  const known = Object.fromEntries((tools ?? []).map((t) => [t.id, t]))
  const seen = new Set()
  const nodes = []
  for (const n of raw.nodes) {
    if (!n?.id || !n.type || seen.has(n.id)) continue
    seen.add(n.id)
    const data = n.data ?? {}
    const node = {
      id: String(n.id),
      type: n.type,
      position: { x: Number(n.position?.x) || 0, y: Number(n.position?.y) || 0 },
      data: { label: data.label ?? known[n.type]?.name ?? n.type, parameters: { ...(n.parameters ?? data.parameters ?? {}) } },
    }
    if (n.parentId) node.parentId = String(n.parentId)
    if (!isTool(node)) {
      if (node.type === 'container') {
        node.data.enabled = data.enabled !== false
        node.data.minimized = data.minimized === true
        if (data.backgroundColor) node.data.color = data.color
      }
      if (data.color) node.data.color = data.color
      node.style = {
        width: Number(data.previousWidth ?? n.style?.width ?? n.width) || 300,
        height: Number(data.previousHeight ?? n.style?.height ?? n.height) || 180,
      }
    } else {
      delete node.data.parameters.detectedSchema
    }
    nodes.push(node)
  }
  const ids = new Set(nodes.map((n) => n.id))
  for (const n of nodes) if (n.parentId && !ids.has(n.parentId)) delete n.parentId
  const edges = []
  for (const e of raw.edges ?? []) {
    // Older files point the wires of a collapsed container at the container and keep the real ends beside them.
    const edge = makeEdge(
      String(e.originalSource ?? e.source), e.originalSourceHandle ?? e.sourceHandle ?? e.sourcePort ?? 'output',
      String(e.originalTarget ?? e.target), e.originalTargetHandle ?? e.targetHandle ?? e.targetPort ?? 'input',
    )
    if (ids.has(edge.source) && ids.has(edge.target) && !edges.some((x) => x.id === edge.id)) edges.push(edge)
  }
  return { nodes: parentsFirst(nodes), edges, viewport: raw.viewport }
}

/** What goes into a file: no selection, no measurements, no results. */
export function writeWorkflow({ name, nodes, edges, viewport, description }) {
  return {
    name,
    ...(description ? { description } : {}),
    nodes: nodes.map(({ id, type, position, parentId, style, data }) => ({
      id, type, position, ...(parentId ? { parentId } : {}), ...(style ? { style } : {}), data,
    })),
    edges: edges.map(({ id, source, sourceHandle, target, targetHandle }) => ({ id, source, sourceHandle, target, targetHandle })),
    viewport,
  }
}

/** React Flow needs a container to come before the tools inside it. */
export function parentsFirst(nodes) {
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]))
  const out = []
  const placed = new Set()
  const place = (node) => {
    if (placed.has(node.id)) return
    placed.add(node.id)
    if (node.parentId && byId[node.parentId]) place(byId[node.parentId])
    out.push(node)
  }
  nodes.forEach(place)
  return out
}

export function absolutePosition(node, nodes) {
  let { x, y } = node.position
  let parent = node.parentId && nodes.find((n) => n.id === node.parentId)
  for (let depth = 0; parent && depth < 20; depth++) {
    x += parent.position.x
    y += parent.position.y
    parent = parent.parentId && nodes.find((n) => n.id === parent.parentId)
  }
  return { x, y }
}

export const sizeOf = (node) => ({
  width: node.measured?.width ?? node.style?.width ?? NODE_SIZE,
  height: node.measured?.height ?? node.style?.height ?? NODE_SIZE,
})

/** Moves a tool into the container it was dropped on, or out of the one it left. */
export function settleInContainers(nodes, movedIds) {
  const containers = nodes.filter((n) => n.type === 'container' && !n.data.minimized)
  const boxes = containers.map((c) => ({ id: c.id, ...absolutePosition(c, nodes), ...sizeOf(c) }))
  const movedContainers = new Set(movedIds.filter((id) => boxes.some((b) => b.id === id)))
  let changed = false
  const next = nodes.map((node) => {
    if (node.type === 'container') return node
    const moved = movedIds.includes(node.id)
    if (!moved && !(movedContainers.size && !node.parentId)) return node
    if (moved && movedContainers.has(node.parentId)) return node
    const at = absolutePosition(node, nodes)
    const size = sizeOf(node)
    const centre = { x: at.x + size.width / 2, y: at.y + size.height / 2 }
    const home = boxes.findLast((b) => (moved || movedContainers.has(b.id)) &&
      centre.x >= b.x && centre.x <= b.x + b.width && centre.y >= b.y && centre.y <= b.y + b.height)
    if ((home?.id ?? undefined) === node.parentId) return node
    changed = true
    const { parentId, ...rest } = node
    return home ? { ...rest, parentId: home.id, position: { x: at.x - home.x, y: at.y - home.y } } : { ...rest, position: at }
  })
  return changed ? parentsFirst(next) : nodes
}

export function descendants(startIds, edges) {
  const found = new Set()
  const queue = [...startIds]
  while (queue.length) {
    const id = queue.pop()
    if (found.has(id)) continue
    found.add(id)
    for (const e of edges) if (e.source === id) queue.push(e.target)
  }
  return found
}

export const makesLoop = (source, target, edges) => source === target || descendants([target], edges).has(source)

const numberIn = (id) => Number(/\d+/.exec(id)?.[0] ?? 0)

/** Tool numbers, in the order they run: one branch is finished before the next starts, as in the engine. */
export function runOrder(nodes, edges) {
  const waiting = Object.fromEntries(nodes.filter(isTool).map((n) => [n.id, new Set()]))
  for (const e of edges) if (e.target in waiting && e.source in waiting) waiting[e.target].add(e.source)
  const lowestLast = (ids) => ids.sort((a, b) => numberIn(b) - numberIn(a))
  const stack = lowestLast(Object.keys(waiting).filter((id) => !waiting[id].size))
  const order = {}
  let count = 0
  while (stack.length) {
    const id = stack.pop()
    order[id] = ++count
    stack.push(...lowestLast(Object.keys(waiting).filter((next) => waiting[next].delete(id) && !waiting[next].size)))
  }
  return order
}

export function arrange(nodes, edges, direction) {
  const graph = new Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: direction === 'vertical' ? 'TB' : 'LR', nodesep: 60, ranksep: 90 })
  // A container moves as one block, so what is inside keeps its place.
  const home = (node) => {
    let at = node
    while (at.parentId) at = nodes.find((n) => n.id === at.parentId)
    return at
  }
  const top = nodes.filter((n) => !n.parentId && n.type !== 'comment')
  for (const n of top) {
    const size = sizeOf(n)
    graph.setNode(n.id, isTool(n) ? { width: 110, height: 90 } : size)
  }
  for (const e of edges) {
    const a = home(nodes.find((n) => n.id === e.source)).id
    const b = home(nodes.find((n) => n.id === e.target)).id
    if (a !== b) graph.setEdge(a, b)
  }
  layout(graph)
  return nodes.map((n) => {
    const spot = !n.parentId && n.type !== 'comment' && graph.node(n.id)
    if (!spot) return n
    const size = sizeOf(n)
    return { ...n, position: { x: Math.round(spot.x - size.width / 2), y: Math.round(spot.y - size.height / 2) } }
  })
}

/** A free spot near `start`, so new tools never land on top of others. */
export function freeSpot(start, nodes) {
  const taken = (p) => nodes.some((n) => {
    if (n.type === 'container') return false
    const at = absolutePosition(n, nodes)
    return Math.abs(at.x - p.x) < 90 && Math.abs(at.y - p.y) < 80
  })
  for (const [dx, dy] of [[0, 0], [0, 1], [0, -1], [1, 0], [1, 1], [1, -1], [0, 2], [0, -2], [1, 2], [2, 0], [2, 1], [0, 3], [1, 3], [2, 2], [3, 0], [0, 4]]) {
    const spot = { x: start.x + dx * 130, y: start.y + dy * 110 }
    if (!taken(spot)) return spot
  }
  return { x: start.x + 40 * Math.random(), y: start.y + 480 }
}

/** What the canvas shows: tools in a collapsed container are hidden and their wires end at the container. */
export function visibleGraph(nodes, edges) {
  const collapsed = new Set(nodes.filter((n) => n.type === 'container' && n.data.minimized).map((n) => n.id))
  if (!collapsed.size) return { nodes, edges }
  const inside = Object.fromEntries(nodes.filter((n) => collapsed.has(n.parentId)).map((n) => [n.id, n.parentId]))
  const seen = new Set()
  return {
    nodes: nodes.map((n) => {
      if (inside[n.id]) return { ...n, hidden: true }
      if (!collapsed.has(n.id)) return n
      return { ...n, style: { width: Math.max(200, labelOf(n).length * 8 + 110), height: 38 } }
    }),
    edges: edges.flatMap((e) => {
      const source = inside[e.source] ?? e.source
      const target = inside[e.target] ?? e.target
      if (source === target) return []
      if (source === e.source && target === e.target) return [e]
      const shown = { ...e, source, target, sourceHandle: source === e.source ? e.sourceHandle : 'output', targetHandle: target === e.target ? e.targetHandle : 'input', deletable: false }
      const key = `${shown.source}|${shown.sourceHandle}|${shown.target}|${shown.targetHandle}`
      if (seen.has(key)) return []
      seen.add(key)
      return [shown]
    }),
  }
}

/** How to fit a workflow on the canvas without the bars or the map covering its tools. */
export const fitOptions = (minimap) => ({
  maxZoom: 1.1,
  padding: { top: '80px', bottom: '36px', left: '76px', right: minimap ? '190px' : '60px' },
})
