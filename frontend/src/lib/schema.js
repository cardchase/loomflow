// Works out which columns reach a tool, so its settings can offer them before the workflow has run.
import { inputsOf, outputsOf } from './graph'

const put = (columns, name, type) => {
  if (!name) return columns
  const at = columns.findIndex((c) => c.name === name)
  if (at < 0) return [...columns, { name, type }]
  return columns.map((c, i) => (i === at ? { ...c, type } : c))
}
const pick = (columns, names) => (names ?? []).map((n) => columns.find((c) => c.name === n) ?? { name: n, type: 'String' })
const numeric = (action, column, columns) => {
  if (/^count/.test(action)) return 'Int64'
  if (['mean', 'median', 'std', 'var'].includes(action)) return 'Float64'
  if (/^concat/.test(action)) return 'String'
  return columns.find((c) => c.name === column)?.type ?? 'String'
}
const suffixed = (left, right, shared) => {
  const taken = new Set(left.map((c) => c.name))
  return right.filter((c) => !shared.has(c.name)).map((c) => {
    let name = c.name
    while (taken.has(name)) name += '_right'
    taken.add(name)
    return { ...c, name }
  })
}

// Tools that add, drop or rename columns in a way that can be told from their settings.
// Tools not listed either keep their columns or are only known after a run.
const RULES = {
  select: (p, { input }) => {
    if (!p.columns?.length) return input
    const kept = p.columns.filter((c) => c.name && c.keep !== false && input.some((i) => i.name === c.name))
      .map((c) => ({ name: c.rename || c.name, type: c.type || input.find((i) => i.name === c.name).type }))
    const known = new Set(p.columns.map((c) => c.name))
    return p.keepUnknown ? [...kept, ...input.filter((c) => !known.has(c.name))] : kept
  },
  formula: (p, { input }) => (p.formulas ?? []).reduce((all, f) => put(all, f.output_column, f.data_type && f.data_type !== 'Auto' ? f.data_type : 'Auto'), input),
  multi_row_formula: (p, { input }) => put(input, p.output_column, p.data_type ?? 'Auto'),
  multi_field_formula: (p, { input }) => (p.copy ? (p.columns ?? []).reduce((all, c) => put(all, `${p.prefix || 'New_'}${c}`, 'Auto'), input) : input),
  record_id: (p, { input }) => (p.position === 'last' ? put(input, p.column_name || 'RecordID', 'Int64') : [{ name: p.column_name || 'RecordID', type: 'Int64' }, ...input.filter((c) => c.name !== (p.column_name || 'RecordID'))]),
  rank: (p, { input }) => put(input, p.output_column || 'Rank', 'Int64'),
  binning: (p, { input }) => put(input, p.output_column || 'Tile', 'Auto'),
  datetime: (p, { input }) => put(input, p.output_column || p.column, p.action === 'Date/Time to String' ? 'String' : 'Date'),
  regex: (p, { input }) => {
    if (p.mode === 'replace') return put(input, p.output_column || p.column, 'String')
    if (p.mode === 'match') return put(input, p.output_column || `${p.column}_Matched`, 'Boolean')
    if (p.mode === 'rows') return put(input, p.output_column || `${p.column}_Match`, 'String')
    return (p.outputColumns ?? []).reduce((all, c) => put(all, c.name, c.type || 'String'), input)
  },
  generate_rows: (p, { input }) => put(input ?? [], p.column_name || 'Value', p.kind === 'dates' ? 'Date' : 'Int64'),
  summarize: (p, { input }) => {
    const rules = (p.actions ?? []).filter((a) => a.column)
    if (!rules.length) return input
    const groups = rules.filter((a) => (a.action ?? 'group_by') === 'group_by')
    return [...groups.map((a) => ({ name: a.output || a.column, type: input.find((c) => c.name === a.column)?.type ?? 'String' })),
      ...rules.filter((a) => (a.action ?? 'group_by') !== 'group_by').map((a) => ({ name: a.output || `${a.action}_${a.column}`, type: numeric(a.action, a.column, input) }))]
  },
  count_records: () => [{ name: 'Count', type: 'Int64' }],
  unpivot: (p, { input }) => [...pick(input, p.id_vars), { name: p.variable_name || 'name', type: 'String' }, { name: p.value_name || 'value', type: 'Auto' }],
  transpose: (p, { input }) => [...pick(input, p.id_vars), { name: p.variable_name || 'Header', type: 'String' }, { name: p.value_name || 'Value', type: 'String' }],
  running_total: (p, { input }) => {
    const prefix = { sum: 'RunTot_', average: 'MovAvg_', percent: 'Pct_', change: 'Change_', percent_change: 'PctChange_' }[p.method ?? 'sum']
    return (p.columns ?? []).reduce((all, c) => put(all, prefix + c, 'Float64'), input)
  },
  weighted_average: (p, { input }) => [...pick(input, p.group_by), { name: p.output_column || 'WeightedAverage', type: 'Float64' }],
  union: (p, { input }) => input,
  join: (p, { left, right }, port) => {
    if (port === 'L') return left
    if (port === 'R') return right
    const keys = p.left_keys ?? []
    return [...left, ...suffixed(left, right, new Set(keys.filter((k, i) => k === p.right_keys?.[i])))]
  },
  append_fields: (p, { input, source }) => [...input, ...suffixed(input, source, new Set())],
  find_replace: (p, { input, lookup }) => (p.action === 'append' ? [...input, ...suffixed(input, pick(lookup, p.append_columns), new Set())] : input),
  validate_data: (p, { input }, port) => (port === 'summary' ? [['Rule', 'String'], ['Rows_Checked', 'Int64'], ['Failed', 'Int64'], ['Pass_Rate', 'Float64']].map(([name, type]) => ({ name, type }))
    : port === 'fail' ? put(input, 'Failed_Rules', 'String') : input),
  outliers: (p, { input }, port) => (port === 'outlier' ? put(input, 'Outlier_In', 'String') : input),
  mask_data: (p, { input }) => (p.method === 'drop' ? input.filter((c) => !p.columns?.includes(c.name)) : input),
  clustering: (p, { input }, port) => (port === 'output' ? put(input, 'Group', 'Int64') : null),
}
// These tools make tables that depend on the data, so their columns are only known after a run.
const UNKNOWN = new Set(['pivot', 'json_parse', 'text_to_columns', 'dynamicInput', 'download', 'python_code', 'dynamic_rename', 'predict', 'forecast', 'evaluate', 'correlation',
  'hypothesis_test', 'frequency_table', 'fieldInfo', 'data_profiler', 'fuzzy_match', 'visualization', 'reportBuilder', 'imageCaption', 'llm_chunker', 'gemini_ai'])

const FOLDER = [['FilePath', 'String'], ['FileName', 'String'], ['Extension', 'String'], ['Size', 'Int64'], ['Modified', 'Datetime']].map(([name, type]) => ({ name, type }))

/** Splits a line on a separator, leaving separators inside quotes alone. */
function splitLine(line, separator) {
  const cells = ['']
  let quoted = false
  for (const letter of line) {
    if (letter === '"') quoted = !quoted
    else if (letter === separator && !quoted) cells.push('')
    else cells[cells.length - 1] += letter
  }
  return cells.map((c) => c.trim())
}

/** The columns of pasted text, read from its first line. */
function textColumns({ textContent, delimiter, has_header: header }) {
  const line = String(textContent ?? '').split(/\r?\n/).find((l) => l.trim())
  if (!line) return null
  const chosen = delimiter === '\\t' ? '\t' : delimiter
  const separator = chosen && chosen !== 'auto' ? chosen : ['\t', ',', ';', '|'].sort((a, b) => splitLine(line, b).length - splitLine(line, a).length)[0]
  return splitLine(line, separator).map((name, i) => ({ name: header === false ? `Field_${i + 1}` : name || `Column_${i + 1}`, type: 'Auto' }))
}

const fromResult = (result, port) => (result?.ports ? result.ports[port]?.schema : result?.schema) ?? null

/**
 * The columns a tool puts on one of its outputs, or null if they are not known yet.
 * `stale` holds the tools whose result is older than their settings.
 */
export function outputColumns(nodeId, port, tab, tools, trail = []) {
  const node = tab.nodes.find((n) => n.id === nodeId)
  if (!node || trail.includes(nodeId)) return null
  const result = tab.results[nodeId]
  const actual = result?.status === 'success' || result?.status === 'skipped' ? fromResult(result, port) : null
  if (actual?.length && !tab.stale[nodeId]) return actual

  const tool = tools[node.type]
  const p = node.data.parameters
  if (node.type === 'folderInput') return FOLDER
  if (node.type === 'textInput') return textColumns(p)
  if (!inputsOf(tool).length || (node.type === 'python_code' && !tab.edges.some((e) => e.target === nodeId))) return tab.scans[nodeId] ?? actual
  if (UNKNOWN.has(node.type)) return actual
  const inputs = {}
  for (const input of inputsOf(tool)) {
    inputs[input.id] = inputColumns(nodeId, input.id, tab, tools, [...trail, nodeId])
    if (!inputs[input.id] && !input.optional) return actual
  }
  const rule = RULES[node.type]
  if (rule) return rule(p, inputs, port) ?? actual
  return outputsOf(tool).length ? inputs.input ?? actual : null
}

/** The columns that arrive at an input. Several wires are combined, as in a Union. */
export function inputColumns(nodeId, port, tab, tools, trail = []) {
  let all = null
  for (const edge of tab.edges) {
    if (edge.target !== nodeId || edge.targetHandle !== port) continue
    const columns = outputColumns(edge.source, edge.sourceHandle, tab, tools, trail)
    if (columns) all = columns.reduce((sum, c) => (sum.some((x) => x.name === c.name) ? sum : [...sum, c]), all ?? [])
  }
  return all
}

const FAMILIES = [
  [/^(U?Int|Float|Decimal)/, 'number'], [/^(Date|Time|Duration)/, 'date'], [/^Bool/, 'boolean'], [/^(List|Array|Struct)/, 'nested'], [/^(Auto|Null)/, 'unknown'],
]
export const familyOf = (type) => FAMILIES.find(([pattern]) => pattern.test(type ?? ''))?.[1] ?? 'text'
export const TYPE_WORDS = { number: 'Number', date: 'Date or time', boolean: 'True or false', nested: 'List or record', text: 'Text', unknown: 'Known after a run' }
