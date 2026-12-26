// Saving and opening workflows.
import { activeTab, useStore } from '../store'
import { api, saveFile } from './api'
import { isTool, labelOf } from './graph'

const safeName = (name) => name.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'Workflow'

const secretFields = (type) => (useStore.getState().tools[type]?.ui_schema ?? []).filter((f) => f.type === 'password' || f.sensitive).map((f) => f.field)

/** The workflow as it is saved. Asks first when it holds passwords or keys. */
async function fileToSave(where) {
  const { fileOf, ask } = useStore.getState()
  const file = fileOf()
  const secret = file.nodes.filter((n) => secretFields(n.type).some((f) => n.data.parameters[f]))
  if (!secret.length) return file
  const answer = await ask({
    title: 'Include passwords and keys?',
    text: `${secret.map(labelOf).join(', ')} hold${secret.length > 1 ? '' : 's'} a password, key or connection string. Anyone who opens ${where} could read it.`,
    choices: [{ label: 'Include them', value: 'with', kind: '' }, { label: 'Save without them', value: 'without' }],
  })
  if (!answer) return null
  if (answer === 'with') return file
  return {
    ...file,
    nodes: file.nodes.map((n) => ({ ...n, data: { ...n.data, parameters: Object.fromEntries(Object.entries(n.data.parameters).filter(([k]) => !secretFields(n.type).includes(k))) } })),
  }
}

export async function saveToFile() {
  const tab = activeTab()
  const file = await fileToSave('the file')
  if (!file) return
  saveFile(`${safeName(tab.name)}.json`, JSON.stringify(file, null, 2), 'application/json')
  useStore.getState().markSaved(tab.id)
}

/** Saves to the Loomflow server, where schedules can run it. Returns its id. */
export async function saveToLoomflow() {
  const { ask, toast, markSaved, renameTab } = useStore.getState()
  const tab = activeTab()
  if (!tab.nodes.some(isTool)) return toast('Add a tool before you save.')
  let name = tab.name
  if (!tab.savedAs) {
    name = await ask({ title: 'Save to Loomflow', text: 'Saved workflows can be opened from any browser that reaches this Loomflow, and run on a schedule.', input: { label: 'Name', value: tab.name }, choices: [{ label: 'Save', value: true }] })
    if (!name) return null
  }
  const file = await fileToSave('it in this Loomflow')
  if (!file) return null
  try {
    if (!tab.savedAs || name !== tab.name) {
      const { workflows } = await api.get('/workflows')
      const same = workflows.find((w) => w.name.toLowerCase() === name.toLowerCase())
      if (same && same.id !== tab.savedAs) {
        const replace = await ask({ title: `Replace “${same.name}”?`, text: 'Loomflow already has a workflow with this name.', choices: [{ label: 'Replace', value: true, kind: 'danger' }] })
        if (!replace) return null
      }
    }
    const { id } = await api.post('/workflows', { name, workflow: { ...file, name } })
    if (name !== tab.name) renameTab(tab.id, name)
    markSaved(tab.id, id)
    toast(`Saved “${name}”.`, 'success')
    return id
  } catch (error) {
    toast(error.message, 'error')
    return null
  }
}

export async function openFiles(files) {
  const { openWorkflow, toast } = useStore.getState()
  for (const file of files) {
    try {
      openWorkflow(JSON.parse(await file.text()), file.name.replace(/\.json$/i, ''))
    } catch (error) {
      toast(`${file.name}: ${error instanceof SyntaxError ? 'this is not a workflow file.' : error.message}`, 'error')
    }
  }
}

const plain = /^[A-Za-z_][\w .-]*$/
const scalar = (v) => (typeof v === 'string' && !(plain.test(v) && !/^(true|false|null|yes|no|on|off|y|n)$/i.test(v) && v === v.trim()) ? JSON.stringify(v) : String(v))
const yaml = (value, pad = '') => {
  if (Array.isArray(value)) {
    if (!value.length) return ' []\n'
    return `\n${value.map((v) => (v && typeof v === 'object' && Object.keys(v).length ? `${pad}-${yaml(v, `${pad}  `).replace(/^\n\s*/, ' ')}` : `${pad}- ${v && typeof v === 'object' ? (Array.isArray(v) ? '[]' : '{}') : scalar(v)}\n`)).join('')}`
  }
  if (value && typeof value === 'object') {
    const entries = Object.entries(value).filter(([, v]) => v !== undefined)
    if (!entries.length) return ' {}\n'
    return `\n${entries.map(([k, v]) => `${pad}${scalar(k)}:${yaml(v, `${pad}  `)}`).join('')}`
  }
  return ` ${scalar(value)}\n`
}

/** A short text form of the workflow, handy for reviews and for AI assistants. Never holds secrets. */
export function exportYaml() {
  const file = useStore.getState().fileOf()
  const text = yaml({
    name: file.name,
    nodes: file.nodes.filter((n) => n.type !== 'comment').map((n) => ({
      id: n.id, type: n.type, label: labelOf(n), ...(n.parentId ? { container: n.parentId } : {}),
      parameters: Object.fromEntries(Object.entries(n.data.parameters).filter(([k, v]) => !secretFields(n.type).includes(k) && v !== '' && v !== null)),
    })),
    edges: file.edges.map((e) => ({ source: e.source, sourcePort: e.sourceHandle, target: e.target, targetPort: e.targetHandle })),
  }).trimStart()
  saveFile(`${safeName(file.name)}.yaml`, text, 'text/yaml')
}
