// The one-line note under a tool on the canvas.
const short = (text, length = 34) => (text.length > length ? `${text.slice(0, length - 1)}…` : text)
const list = (items) => (items?.length > 2 ? `${items.slice(0, 2).join(', ')} +${items.length - 2}` : items?.join(', '))
const file = (path) => String(path ?? '').split(/[\\/]/).pop()
const OPERATORS = { '==': '=', '!=': '≠', '>=': '≥', '<=': '≤', is_null: 'is null', is_not_null: 'is not null', is_empty: 'is empty', is_not_empty: 'is not empty', is_blank: 'is blank', is_not_blank: 'is not blank' }
export const showCondition = (c) => `${c.column} ${OPERATORS[c.operator] ?? String(c.operator ?? '=').replaceAll('_', ' ')}${/^is_/.test(c.operator) ? '' : ` ${c.value ?? ''}`}`.trim()

const NOTES = {
  filter: (p) => (p.filterType === 'custom' ? p.customExpression : (p.conditions ?? (p.column ? [p] : [])).filter((c) => c.column).map((c, i) => (i ? `${c.logic ?? 'AND'} ` : '') + showCondition(c)).join(' ')),
  sort: (p) => list((p.rules ?? []).filter((r) => r.column).map((r) => `${r.column} ${r.order === 'desc' ? '↓' : '↑'}`)),
  formula: (p) => list((p.formulas ?? []).filter((f) => f.expression).map((f) => f.output_column)),
  select: (p) => (p.columns?.length ? `${p.columns.filter((c) => c.keep !== false).length} columns` : ''),
  join: (p) => list([].concat(p.left_keys ?? p.left_key ?? []).map((k, i) => (k === [].concat(p.right_keys ?? p.right_key ?? [])[i] ? k : `${k} = ${[].concat(p.right_keys ?? p.right_key ?? [])[i] ?? '?'}`))),
  summarize: (p) => list((p.actions ?? []).filter((a) => a.column).map((a) => ((a.action ?? 'group_by') === 'group_by' ? `by ${a.column}` : `${a.action} ${a.column}`))),
  validate_data: (p) => (p.rules?.length ? `${p.rules.length} rule${p.rules.length > 1 ? 's' : ''}` : ''),
  visualization: (p) => [p.title || p.chartType].filter(Boolean).join(' '),
  predict: (p) => p.target,
  forecast: (p) => p.value,
  pivot: (p) => [p.columns, p.values].filter(Boolean).join(' × '),
  fileOutput: (p) => (p.saveFile === false ? 'Not saving' : file(p.outputPath)),
}

export function noteFor(type, p = {}) {
  let note = NOTES[type]?.(p)
  if (note === undefined || note === null) {
    note = file(p.filePath || p.folderPath || p.imagePath || p.path) || p.table_name || (Array.isArray(p.columns) ? list(p.columns.filter((c) => typeof c === 'string')) : '')
      || p.column || p.output_column || p.expression || (p.url ? p.url.replace(/^https?:\/\//, '') : '')
  }
  return short(String(note || ''))
}
export const number = (n) => (n ?? 0).toLocaleString()
