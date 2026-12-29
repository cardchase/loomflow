// The one place that holds the state of the app: open workflows, their results, settings and messages.
import { applyEdgeChanges, applyNodeChanges } from '@xyflow/react'
import { create } from 'zustand'
import { api, reportError } from './lib/api'
import {
  absolutePosition, arrange, descendants, fitOptions, freeSpot, inputsOf, isTool, labelOf, makeEdge, makesLoop, nextId, NODE_SIZE, outputsOf, parentsFirst, readWorkflow, settleInContainers, sizeOf, writeWorkflow,
} from './lib/graph'

const HISTORY = 50
const TABS_KEY = 'loomflow_autosave_workflow_tabs'

const read = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}
const write = (key, value) => {
  try {
    localStorage.setItem(key, JSON.stringify(value))
    return true
  } catch {
    return false // Storage is full or blocked. The backup on the server still works.
  }
}

export const DEFAULT_SETTINGS = {
  primaryFont: 'Outfit', secondaryFont: 'Inter', dataPreviewFont: 'Inter', dataPreviewFontSize: '12', theme: 'light', canvasBackground: 'dots', wireStyle: 'default',
  animatedWires: false, direction: 'horizontal', minimap: true, fontStyleBold: false, fontStyleItalic: false, fontStyleUnderline: false, compactGrid: false, wrapText: false, showTools: true,
}

const newId = () => `tab_${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`
const emptyTab = (values = {}) => ({
  id: newId(), name: 'New workflow', nodes: [], edges: [], viewport: null, dirty: false, savedAs: null,
  results: {}, stale: {}, scans: {}, logs: [], running: false, stopping: false, version: 0, past: [], future: [], port: {}, ...values,
})

function restoreTabs() {
  const saved = read(TABS_KEY, [])
  const tabs = []
  for (const tab of Array.isArray(saved) ? saved : []) {
    try {
      const flow = readWorkflow(tab)
      tabs.push(emptyTab({ ...flow, viewport: flow.viewport ?? null, id: String(tab.id ?? newId()), name: tab.name || 'Workflow', dirty: Boolean(tab.dirty ?? tab.isDirty), savedAs: tab.savedAs ?? null, stale: tab.stale ?? {} }))
    } catch {
      // A tab that can't be read is left out, so the rest still open.
    }
  }
  return tabs.length ? tabs : [emptyTab()]
}

const startTabs = restoreTabs()
const wanted = new URLSearchParams(window.location.search).get('tab')

export const useStore = create((set, get) => {
  const patchTab = (id, change) => set((s) => ({ tabs: s.tabs.map((t) => (t.id === id ? { ...t, ...(typeof change === 'function' ? change(t) : change) } : t)) }))
  const active = () => get().tabs.find((t) => t.id === get().activeId)
  const patch = (change) => patchTab(get().activeId, change)

  // Every edit goes through here: it can be undone, marks the tab as changed and marks later results as old.
  let lastKey = null
  let lastTime = 0
  const edit = (change, { key = null, touched = null } = {}) => {
    const now = Date.now()
    const merge = key && key === lastKey && now - lastTime < 1000
    lastKey = key
    lastTime = now
    patch((tab) => {
      const next = change(tab)
      if (!next) return {}
      const edges = next.edges ?? tab.edges
      const stale = { ...tab.stale }
      const old = touched ? descendants(typeof touched === 'function' ? touched(tab, next) : touched, edges) : []
      for (const id of old) stale[id] = true
      return { ...next, stale, dirty: true, future: [], past: merge ? tab.past : [...tab.past.slice(1 - HISTORY), { nodes: tab.nodes, edges: tab.edges }] }
    })
    if (touched && get().autoRun) get().queueAutoRun()
  }

  const step = (from, to) => patch((tab) => {
    if (!tab[from].length) return {}
    const target = tab[from][tab[from].length - 1]
    const before = Object.fromEntries(tab.nodes.map((n) => [n.id, n.data]))
    const changed = target.nodes.filter((n) => before[n.id] !== n.data).map((n) => n.id)
    const wires = (edges) => new Set(edges.map((e) => e.id))
    const [a, b] = [wires(tab.edges), wires(target.edges)]
    for (const e of [...tab.edges, ...target.edges]) if (a.has(e.id) !== b.has(e.id)) changed.push(e.target)
    const stale = { ...tab.stale }
    for (const id of descendants(changed, target.edges)) stale[id] = true
    lastKey = null
    return { ...target, stale, dirty: true, [from]: tab[from].slice(0, -1), [to]: [...tab[to], { nodes: tab.nodes, edges: tab.edges }] }
  })

  let toastId = 0
  let autoTimer = null

  const makeNode = (tab, type, position) => {
    const tool = get().tools[type]
    const extra = type === 'container' ? { style: { width: 360, height: 220 } } : type === 'comment' ? { style: { width: 240, height: 110 } } : {}
    const label = tool?.name ?? { container: 'Container', comment: 'Comment' }[type] ?? type
    return {
      id: `node_${nextId(tab.nodes)}`, type, position, selected: true, ...extra,
      data: { label, parameters: structuredClone(tool?.defaultParams ?? (type === 'comment' ? { text: '' } : {})), ...(type === 'container' ? { enabled: true, minimized: false } : {}) },
    }
  }
  const deselect = (nodes) => nodes.map((n) => (n.selected ? { ...n, selected: false } : n))

  return {
    engine: 'loading', tools: {}, toolList: [], functions: [], examples: [],
    tabs: startTabs, activeId: startTabs.some((t) => t.id === wanted) ? wanted : startTabs[0].id,
    settings: { ...DEFAULT_SETTINGS, ...read('loomflow_settings', {}) },
    favorites: read('loomflow_favorites', []), clipboard: read('loomflow_clipboard', null), copiedConfig: read('loomflow_copied_config', null),
    autoRun: false, toasts: [], dialog: null, panel: null, canvasMode: 'pan', flow: null,
    sandbox: window.location.pathname === '/sandbox' || new URLSearchParams(window.location.search).has('sandbox'),

    // -- start-up

    async connect() {
      const sandbox = get().sandbox
      const [{ tools }, functions, examples] = await Promise.all([
        api.get(sandbox ? '/sandbox/tools' : '/tools'), api.get('/functions').catch(() => ({ functions: [] })), api.get('/examples').catch(() => ({ examples: [] })),
      ])
      set({ engine: 'ready', toolList: tools, tools: Object.fromEntries(tools.map((t) => [t.id, t])), functions: functions.functions, examples: examples.examples })
      // The engine keeps the last results, so a refresh of the page doesn't lose them.
      for (const tab of get().tabs) {
        const status = await api.get('/status', { session_id: tab.id }).catch(() => null)
        if (!status) continue
        get().takeStatus(tab.id, status)
        if (status.is_running) get().follow(tab.id)
      }
    },
    setEngine: (engine) => set({ engine }),
    setFlow: (flow) => set({ flow }),
    setCanvasMode: (canvasMode) => set({ canvasMode }),
    setPanel: (panel) => set((s) => ({ panel: s.panel === panel ? null : panel })),

    // -- messages

    toast(message, kind = 'info', action = null) {
      const id = ++toastId
      set((s) => ({ toasts: [...s.toasts.filter((t) => t.message !== message).slice(-3), { id, message, kind, action }] }))
      setTimeout(() => get().closeToast(id), kind === 'error' ? 9000 : action ? 8000 : 4500)
    },
    closeToast: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
    /** Asks a question. Resolves to the chosen value, or null when the person closes it. */
    ask: (dialog) => new Promise((resolve) => {
      get().dialog?.resolve(null)
      set({ dialog: { ...dialog, resolve: (value) => { set({ dialog: null }); resolve(value) } } })
    }),

    // -- tabs

    openTab(values) {
      const tab = emptyTab(values)
      const current = active()
      // An untouched empty tab makes room for what is opened.
      const replace = current && !current.nodes.length && !current.dirty && values?.nodes
      set((s) => ({ tabs: replace ? s.tabs.map((t) => (t.id === current.id ? tab : t)) : [...s.tabs, tab], activeId: tab.id }))
      return tab.id
    },
    openWorkflow(raw, name, savedAs = null) {
      const flow = readWorkflow(raw, get().toolList)
      const unknown = [...new Set(flow.nodes.filter((n) => isTool(n) && !get().tools[n.type]).map((n) => n.type))]
      if (unknown.length) get().toast(`This version of Loomflow does not have: ${unknown.join(', ')}.`, 'error')
      return get().openTab({ ...flow, viewport: null, name: name ?? raw.name ?? 'Workflow', savedAs, note: raw.description })
    },
    async openExample(id) {
      try {
        const raw = await api.get(`/examples/${id}`)
        get().openWorkflow(raw)
        setTimeout(() => get().run(), 250)
      } catch (error) {
        get().toast(error.message, 'error')
      }
    },
    selectTab: (id) => set({ activeId: id }),
    renameTab: (id, name) => name.trim() && patchTab(id, { name: name.trim(), dirty: true }),
    async closeTab(id) {
      const tab = get().tabs.find((t) => t.id === id)
      if (tab.dirty && tab.nodes.length) {
        const answer = await get().ask({ title: `Close “${tab.name}”?`, text: 'It has changes that you have not saved to a file or to Loomflow.', choices: [{ label: 'Close without saving', value: true, kind: 'danger' }] })
        if (!answer) return
      }
      if (tab.running) api.post('/cancel', {}, { session_id: id }).catch(() => {})
      api.delete(`/session/${encodeURIComponent(id)}`).catch(() => {})
      set((s) => {
        const at = s.tabs.findIndex((t) => t.id === id)
        const tabs = s.tabs.filter((t) => t.id !== id)
        if (!tabs.length) tabs.push(emptyTab())
        return { tabs, activeId: s.activeId === id ? tabs[Math.min(at, tabs.length - 1)].id : s.activeId }
      })
    },
    markSaved: (id, savedAs) => patchTab(id, (t) => ({ dirty: false, savedAs: savedAs ?? t.savedAs })),
    setViewport: (id, viewport) => patchTab(id, { viewport }),
    fileOf: (id) => writeWorkflow(get().tabs.find((t) => t.id === (id ?? get().activeId))),

    // -- canvas

    changeNodes(changes) {
      const real = changes.filter((c) => c.type !== 'remove')
      patch((tab) => {
        const resized = real.some((c) => c.type === 'dimensions' && c.resizing !== undefined)
        return { nodes: applyNodeChanges(real, tab.nodes), ...(resized ? { dirty: true } : {}) }
      })
    },
    changeEdges: (changes) => patch((tab) => ({ edges: applyEdgeChanges(changes.filter((c) => c.type !== 'remove'), tab.edges) })),
    /** Remembers how things were before a drag or a resize. */
    remember: () => patch((tab) => ({ past: [...tab.past.slice(1 - HISTORY), { nodes: tab.nodes, edges: tab.edges }], future: [], dirty: true })),
    settle: (ids) => patch((tab) => ({ nodes: settleInContainers(tab.nodes, ids) })),
    undo: () => step('past', 'future'),
    redo: () => step('future', 'past'),

    addTool(type, position, { source = null, edgeId = null, target = null } = {}) {
      const tab = active()
      const at = { x: position.x - NODE_SIZE / 2, y: position.y - NODE_SIZE / 2 }
      const node = makeNode(tab, type, type === 'container' || type === 'comment' ? position : at)
      const input = inputsOf(get().tools[type])[0]?.id
      const output = outputsOf(get().tools[type])[0]?.id
      edit((t) => {
        let edges = t.edges
        const wire = edgeId && edges.find((e) => e.id === edgeId)
        if (wire && isTool(node) && input) {
          edges = edges.filter((e) => e.id !== edgeId || !output)
          edges = [...edges, makeEdge(wire.source, wire.sourceHandle, node.id, input), ...(output ? [makeEdge(node.id, output, wire.target, wire.targetHandle)] : [])]
        } else if (source && input) {
          edges = [...edges, makeEdge(source.id, source.port, node.id, input)]
        } else if (target && output) {
          edges = [...edges, makeEdge(node.id, output, target.id, target.port)]
        }
        const nodes = [...deselect(t.nodes), node]
        return { nodes: isTool(node) || type === 'comment' ? settleInContainers(nodes, [node.id]) : [node, ...nodes.filter((n) => n !== node)], edges }
      }, { touched: isTool(node) ? [node.id] : null })
      return node.id
    },
    /** Adds a tool after the selected one, wired to it, as when a tool in the panel is clicked. */
    addNext(type) {
      const tab = active()
      const tool = get().tools[type]
      const selected = tab.nodes.filter((n) => n.selected && isTool(n))
      const before = selected.length === 1 ? selected[0] : null
      const outputs = before ? outputsOf(get().tools[before.type]) : []
      const flow = get().flow
      if (before && outputs.length && inputsOf(tool).length && (isTool({ type }))) {
        const used = tab.edges.filter((e) => e.source === before.id)
        const port = outputs.find((o) => !used.some((e) => e.sourceHandle === o.id)) ?? outputs[0]
        const at = absolutePosition(before, tab.nodes)
        const across = (outputs.indexOf(port) - (outputs.length - 1) / 2) * 110
        const vertical = get().settings.direction === 'vertical'
        const spot = freeSpot(vertical ? { x: at.x + across, y: at.y + 130 } : { x: at.x + 150, y: at.y + across }, tab.nodes)
        const id = get().addTool(type, { x: spot.x + NODE_SIZE / 2, y: spot.y + NODE_SIZE / 2 }, { source: { id: before.id, port: port.id } })
        get().reveal(id)
        return
      }
      const box = document.querySelector('.canvas')?.getBoundingClientRect()
      const middle = flow && box ? flow.screenToFlowPosition({ x: box.left + box.width * (tab.nodes.length ? 0.5 : 0.25), y: box.top + box.height / 2 }) : { x: 100, y: 100 }
      const spot = freeSpot(middle, tab.nodes)
      get().reveal(get().addTool(type, spot))
    },
    /** Brings a tool into view if it is outside the visible part of the canvas. */
    reveal(id, always = false) {
      const { flow } = get()
      const tab = active()
      const node = tab.nodes.find((n) => n.id === id)
      const box = document.querySelector('.canvas')?.getBoundingClientRect()
      if (!node || !flow || !box) return
      const at = absolutePosition(node, tab.nodes)
      const spot = flow.flowToScreenPosition({ x: at.x + NODE_SIZE / 2, y: at.y + NODE_SIZE / 2 })
      const outside = spot.x < box.left + 60 || spot.x > box.right - 60 || spot.y < box.top + 60 || spot.y > box.bottom - 80
      if (outside || always) flow.setCenter(at.x + NODE_SIZE / 2, at.y + NODE_SIZE / 2, { zoom: Math.max(0.7, flow.getZoom()), duration: 350 })
    },
    addWire({ source, sourceHandle, target, targetHandle }) {
      const tab = active()
      if (makesLoop(source, target, tab.edges)) return get().toast('That wire would make the workflow loop back on itself.', 'error')
      const node = tab.nodes.find((n) => n.id === target)
      const port = inputsOf(get().tools[node?.type]).find((i) => i.id === targetHandle)
      const wire = makeEdge(source, sourceHandle, target, targetHandle)
      edit((t) => {
        if (t.edges.some((e) => e.id === wire.id)) return null
        const taken = !port?.multiple && t.edges.some((e) => e.target === target && e.targetHandle === targetHandle)
        // An input that takes one table gets its wire replaced.
        const kept = taken ? t.edges.filter((e) => !(e.target === target && e.targetHandle === targetHandle)) : t.edges
        return { edges: [...kept, wire] }
      }, { touched: [target] })
    },
    removeEdges: (ids) => edit((t) => ({ edges: t.edges.filter((e) => !ids.includes(e.id)) }), { touched: (t) => t.edges.filter((e) => ids.includes(e.id)).map((e) => e.target) }),
    removeNodes(ids) {
      const gone = new Set(ids)
      for (const n of active().nodes) if (gone.has(n.parentId)) gone.add(n.id)
      if (!gone.size) return
      edit((t) => ({
        nodes: t.nodes.filter((n) => !gone.has(n.id)), edges: t.edges.filter((e) => !gone.has(e.source) && !gone.has(e.target)),
        results: Object.fromEntries(Object.entries(t.results).filter(([id]) => !gone.has(id))),
      }), { touched: (t) => t.edges.filter((e) => gone.has(e.source) && !gone.has(e.target)).map((e) => e.target) })
    },
    removeSelected() {
      const tab = active()
      const nodes = tab.nodes.filter((n) => n.selected).map((n) => n.id)
      if (nodes.length) return get().removeNodes(nodes)
      const edges = tab.edges.filter((e) => e.selected).map((e) => e.id)
      if (edges.length) get().removeEdges(edges)
    },
    selectNodes: (ids) => patch((t) => ({ nodes: t.nodes.map((n) => (Boolean(n.selected) === ids.includes(n.id) ? n : { ...n, selected: ids.includes(n.id) })), edges: t.edges.map((e) => (e.selected ? { ...e, selected: false } : e)) })),
    selectAll: () => patch((t) => ({ nodes: t.nodes.map((n) => ({ ...n, selected: true })) })),
    arrange: () => {
      edit((t) => ({ nodes: arrange(t.nodes, t.edges, get().settings.direction) }))
      setTimeout(() => get().flow?.fitView({ duration: 350, ...fitOptions(get().settings.minimap) }), 60)
    },

    // -- settings of a tool

    setParams: (id, values, key) => edit((t) => ({
      nodes: t.nodes.map((n) => (n.id === id ? { ...n, data: { ...n.data, parameters: { ...n.data.parameters, ...(typeof values === 'function' ? values(n.data.parameters) : values) } } } : n)),
    }), { key: `${id}:${key ?? Object.keys(values).join()}`, touched: ['label', 'note', 'isCached'].includes(key ?? Object.keys(values).join()) || !isTool(active().nodes.find((n) => n.id === id) ?? {}) ? null : [id] }),
    setData: (id, values) => edit((t) => ({ nodes: t.nodes.map((n) => (n.id === id ? { ...n, data: { ...n.data, ...values } } : n)) }),
      { key: `${id}:${Object.keys(values).join()}`, touched: 'enabled' in values ? (t) => t.nodes.filter((n) => n.parentId === id).map((n) => n.id) : null }),
    setScan: (id, columns) => patch((t) => ({ scans: { ...t.scans, [id]: columns } })),
    setPort: (id, port) => patch((t) => ({ port: { ...t.port, [id]: port } })),

    // -- copy and paste

    copy(cut = false) {
      const tab = active()
      const chosen = new Set(tab.nodes.filter((n) => n.selected).map((n) => n.id))
      for (const n of tab.nodes) if (chosen.has(n.parentId)) chosen.add(n.id)
      if (!chosen.size) return get().toast('Select one or more tools first.')
      const nodes = tab.nodes.filter((n) => chosen.has(n.id)).map((n) => {
        const { parentId, ...rest } = n
        return parentId && !chosen.has(parentId) ? { ...rest, position: absolutePosition(n, tab.nodes) } : n
      })
      const clipboard = { ...writeWorkflow({ nodes, edges: tab.edges.filter((e) => chosen.has(e.source) && chosen.has(e.target)) }), pastes: 0 }
      set({ clipboard })
      write('loomflow_clipboard', clipboard)
      if (cut) get().removeNodes([...chosen])
      get().toast(`${cut ? 'Cut' : 'Copied'} ${nodes.length} item${nodes.length > 1 ? 's' : ''}.`)
    },
    paste() {
      const clip = get().clipboard ?? read('loomflow_clipboard', null)
      if (!clip?.nodes?.length) return get().toast('There is nothing to paste yet. Copy a tool first.')
      const shift = 40 * ((clip.pastes ?? 0) + 1)
      set({ clipboard: { ...clip, pastes: (clip.pastes ?? 0) + 1 } })
      const ids = {}
      let next = nextId(active().nodes)
      for (const n of clip.nodes) ids[n.id] = `node_${next++}`
      const nodes = structuredClone(clip.nodes).map((n) => ({
        ...n, id: ids[n.id], selected: true, parentId: n.parentId ? ids[n.parentId] : undefined,
        position: n.parentId ? n.position : { x: n.position.x + shift, y: n.position.y + shift },
      }))
      const edges = clip.edges.map((e) => makeEdge(ids[e.source], e.sourceHandle, ids[e.target], e.targetHandle))
      edit((t) => ({ nodes: parentsFirst([...deselect(t.nodes), ...nodes]), edges: [...t.edges, ...edges] }), { touched: nodes.map((n) => n.id) })
    },
    copyConfig() {
      const node = active().nodes.find((n) => n.selected && isTool(n))
      if (!node) return get().toast('Select a tool first.')
      const copiedConfig = { type: node.type, parameters: structuredClone(node.data.parameters) }
      set({ copiedConfig })
      write('loomflow_copied_config', copiedConfig)
      get().toast(`Copied the settings of ${labelOf(node)}.`)
    },
    pasteConfig() {
      const { copiedConfig } = get()
      const targets = active().nodes.filter((n) => n.selected && n.type === copiedConfig?.type)
      if (!copiedConfig) return get().toast('Copy the settings of a tool first.')
      if (!targets.length) return get().toast(`Select a ${get().tools[copiedConfig.type]?.name ?? 'matching'} tool to paste these settings into.`)
      const ids = targets.map((n) => n.id)
      edit((t) => ({ nodes: t.nodes.map((n) => (ids.includes(n.id) ? { ...n, data: { ...n.data, parameters: { ...structuredClone(copiedConfig.parameters), label: n.data.parameters.label } } } : n)) }), { touched: ids })
      get().toast('Pasted the settings.')
    },

    // -- containers

    wrap() {
      const tab = active()
      const chosen = tab.nodes.filter((n) => n.selected && n.type !== 'container' && !n.parentId)
      if (!chosen.length) return get().toast('Select the tools to put in a container first.')
      const boxes = chosen.map((n) => ({ ...absolutePosition(n, tab.nodes), ...sizeOf(n) }))
      const left = Math.min(...boxes.map((b) => b.x)) - 50
      const top = Math.min(...boxes.map((b) => b.y)) - 65
      const box = makeNode(tab, 'container', { x: left, y: top })
      box.style = { width: Math.max(...boxes.map((b) => b.x + b.width)) + 50 - left, height: Math.max(...boxes.map((b) => b.y + b.height)) + 60 - top }
      const ids = new Set(chosen.map((n) => n.id))
      edit((t) => ({
        nodes: parentsFirst([box, ...t.nodes.map((n) => (ids.has(n.id) ? { ...n, selected: false, parentId: box.id, position: { x: n.position.x - left, y: n.position.y - top } } : { ...n, selected: false }))]),
      }))
    },
    unwrap: (id) => edit((t) => ({
      nodes: t.nodes.filter((n) => n.id !== id).map((n) => {
        if (n.parentId !== id) return n
        const { parentId, ...rest } = n
        return { ...rest, position: absolutePosition(n, t.nodes) }
      }),
    }), { touched: (t) => t.nodes.filter((n) => n.parentId === id).map((n) => n.id) }),

    // -- running

    takeStatus: (id, { statuses, global_logs: logs, is_running: running, version }) => patchTab(id, (t) => {
      const results = {}
      const stale = { ...t.stale }
      for (const [nodeId, result] of Object.entries(statuses)) {
        results[nodeId] = { ...t.results[nodeId], ...result }
        if (running && ['success', 'error'].includes(result.status) && 'schema' in result) delete stale[nodeId]
      }
      return { results, stale, logs, version, running: running || t.starting }
    }),
    async follow(id) {
      for (let failures = 0; failures < 5;) {
        const tab = get().tabs.find((t) => t.id === id)
        if (!tab) return
        try {
          const status = await api.get('/status', { session_id: id, since: tab.version })
          get().takeStatus(id, status)
          failures = 0
          if (!status.is_running && !get().tabs.find((t) => t.id === id)?.starting) return
        } catch {
          failures++
        }
        await new Promise((done) => setTimeout(done, 350))
      }
    },
    async run(id = get().activeId, quiet = false) {
      const tab = get().tabs.find((t) => t.id === id)
      if (!tab || tab.running) return
      if (!tab.nodes.some(isTool)) return quiet ? undefined : get().toast(`Add a tool to the canvas first. ${get().settings.showTools ? 'Drag one from the panel on the left.' : 'Press / to find one.'}`)
      patchTab(id, { running: true, starting: true, stopping: false, version: 0, results: Object.fromEntries(Object.entries(tab.results).map(([k, r]) => [k, { ...r, status: 'waiting' }])) })
      const { nodes, edges } = tab
      const file = writeWorkflow(tab)
      get().follow(id)
      try {
        const reply = await api.post('/execute', { nodes: file.nodes, edges: file.edges, session_id: id, workflow_name: tab.name })
        if (reply.status === 'error' && reply.error) throw new Error(reply.error)
        patchTab(id, (t) => {
          // Only what was changed while the run was going is still out of date.
          const before = Object.fromEntries(nodes.map((n) => [n.id, n.data]))
          const changed = t.nodes.filter((n) => n.data !== before[n.id]).map((n) => n.id)
          const wires = new Set(edges.map((e) => e.id))
          for (const e of t.edges) if (!wires.has(e.id)) changed.push(e.target)
          const stale = Object.fromEntries([...descendants(changed, t.edges)].map((x) => [x, true]))
          return { running: false, starting: false, stopping: false, results: reply.results, logs: reply.global_logs, version: reply.version ?? 0, stale }
        })
        const failed = reply.failed_nodes ?? []
        const seconds = /in ([\d.]+s)/.exec(reply.global_logs?.at(-1) ?? '')?.[1]
        if (reply.status === 'cancelled') get().toast('Stopped the run.')
        else if (failed.length) {
          const node = nodes.find((n) => n.id === failed[0])
          get().toast(`${labelOf(node)}: ${reply.results[failed[0]]?.error ?? 'failed'}${failed.length > 1 ? ` (and ${failed.length - 1} more)` : ''}`, 'error', {
            label: 'Show', run: () => { get().selectTab(id); get().selectNodes([failed[0]]); get().reveal(failed[0], true) },
          })
        } else if (!quiet) get().toast(`Finished${seconds ? ` in ${seconds}` : ''}.`, 'success')
      } catch (error) {
        patchTab(id, (t) => ({ running: false, starting: false, stopping: false, results: Object.fromEntries(Object.entries(t.results).filter(([, r]) => !['waiting', 'running'].includes(r.status))) }))
        get().toast(error.message, 'error')
      }
    },
    stop() {
      patch({ stopping: true })
      api.post('/cancel', {}, { session_id: get().activeId }).catch((e) => get().toast(e.message, 'error'))
    },
    stopNode: (nodeId) => api.post(`/cancel/${nodeId}`, {}, { session_id: get().activeId }).catch((e) => get().toast(e.message, 'error')),
    setAutoRun(autoRun) {
      set({ autoRun })
      if (autoRun) get().queueAutoRun()
    },
    queueAutoRun() {
      clearTimeout(autoTimer)
      const id = get().activeId
      autoTimer = setTimeout(() => {
        const tab = get().tabs.find((t) => t.id === id)
        if (!get().autoRun || !tab) return
        // A run that would write to a file or a service each time you type is never started by itself.
        const writes = tab.nodes.find((n) => get().tools[n.type]?.inputs?.length && !get().tools[n.type].outputs?.length && n.type !== 'browse' && n.data.parameters.saveFile !== false)
        if (writes) {
          set({ autoRun: false })
          get().toast(`Auto-run was switched off, because ${labelOf(writes)} would save again after every change.`)
        } else if (tab.running) get().queueAutoRun()
        else get().run(id, true)
      }, 900)
    },
    clearCache: () => {
      edit((t) => ({ nodes: t.nodes.map((n) => (n.data.parameters?.isCached ? { ...n, data: { ...n.data, parameters: { ...n.data.parameters, isCached: false } } } : n)) }))
      get().toast('Every tool will run again next time.')
    },

    // -- preferences

    setSettings: (values) => set((s) => {
      const settings = { ...s.settings, ...values }
      write('loomflow_settings', settings)
      return { settings }
    }),
    toggleTools: () => get().setSettings({ showTools: !get().settings.showTools }),
    toggleFavorite: (type) => set((s) => {
      const favorites = s.favorites.includes(type) ? s.favorites.filter((f) => f !== type) : [...s.favorites, type]
      write('loomflow_favorites', favorites)
      return { favorites }
    }),
  }
})

export const useTab = (pick) => useStore((s) => pick(s.tabs.find((t) => t.id === s.activeId)))
export const activeTab = () => useStore.getState().tabs.find((t) => t.id === useStore.getState().activeId)

// -- keeping work safe

let localTimer = null
let serverTimer = null
let warned = false
const stored = (t) => ({ id: t.id, ...writeWorkflow(t), dirty: t.dirty, savedAs: t.savedAs, stale: t.stale })
const saveTabs = () => {
  if (!write(TABS_KEY, useStore.getState().tabs.map(stored)) && !warned) {
    warned = true
    useStore.getState().toast('The browser has no room left to remember open workflows. Save your work to a file.', 'error')
  }
}

useStore.subscribe((s, before) => {
  if (s.activeId !== before.activeId) window.history.replaceState(null, '', `?${new URLSearchParams({ ...Object.fromEntries(new URLSearchParams(window.location.search)), tab: s.activeId })}`)
  if (s.tabs === before.tabs) return
  clearTimeout(localTimer)
  localTimer = setTimeout(saveTabs, 400)
  const changed = s.tabs.find((t) => t.dirty && t.nodes.length && !before.tabs.some((b) => b.nodes === t.nodes && b.edges === t.edges))
  if (!changed) return
  clearTimeout(serverTimer)
  serverTimer = setTimeout(() => {
    const tab = useStore.getState().tabs.find((t) => t.id === changed.id)
    if (tab?.dirty) api.post('/autosave', { ...writeWorkflow(tab), workflow_name: tab.name }).catch(() => {})
  }, 2000)
})
window.addEventListener('pagehide', saveTabs)
window.addEventListener('beforeunload', (event) => {
  if (useStore.getState().tabs.some((t) => (t.dirty && t.nodes.length) || t.running)) event.preventDefault()
})
window.addEventListener('error', (event) => reportError(`${event.message} ${event.error?.stack ?? ''}`))
window.addEventListener('unhandledrejection', (event) => reportError(event.reason?.stack ?? event.reason))
