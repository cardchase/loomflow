// Settings that hold a list: formulas, columns, rules and conditions.
import { lazy, Suspense, useState } from 'react'
import { ArrowDown, ArrowUp, BookOpen, GripVertical, Plus, Search } from 'lucide-react'
import { cx } from '../lib/cx'
import { familyOf } from '../lib/schema'
import { useStore } from '../store'
import { IconButton } from '../components/ui'
import { ColumnSelect, Field, RemoveButton, Select, Text, Toggle, TypeDot } from './basic'

const CodeEditor = lazy(() => import('./CodeField'))
export const Code = (props) => <Suspense fallback={<div className="code-field loading" />}><CodeEditor {...props} /></Suspense>

const TYPES = [
  { value: 'Auto', label: 'Automatic' }, { value: 'String', label: 'Text' }, { value: 'Int64', label: 'Whole number' }, { value: 'Float64', label: 'Decimal number' },
  { value: 'Boolean', label: 'True or false' }, { value: 'Date', label: 'Date' }, { value: 'Datetime', label: 'Date and time' },
]
const REAL_TYPES = TYPES.slice(1)

const useList = (value, set, blank) => {
  const items = Array.isArray(value) ? value : []
  return {
    items,
    add: (item) => set([...items, item ?? blank]),
    change: (i, values) => set(items.map((x, at) => (at === i ? { ...x, ...values } : x))),
    remove: (i) => set(items.filter((_, at) => at !== i)),
    move: (from, to) => {
      if (to < 0 || to >= items.length || from === to) return
      const next = [...items]
      next.splice(to, 0, next.splice(from, 1)[0])
      set(next)
    },
  }
}
const AddButton = ({ children, onClick }) => <button type="button" className="add" title={children} onClick={onClick}><Plus size={14} />{children}</button>

function FunctionHelp({ insert }) {
  const functions = useStore((s) => s.functions)
  const [open, setOpen] = useState(false)
  const [find, setFind] = useState('')
  const shown = functions.filter((f) => `${f.name} ${f.description} ${f.group}`.toLowerCase().includes(find.toLowerCase()))
  return (
    <div className="function-help">
      <button type="button" className="link" title="Every function you can use" aria-expanded={open} onClick={() => setOpen(!open)}><BookOpen size={13} /> {open ? 'Hide functions' : 'Functions'}</button>
      {open && (
        <div className="function-list">
          <span className="mini-search"><Search size={13} aria-hidden /><input value={find} onChange={(e) => setFind(e.target.value)} placeholder="Find a function" aria-label="Find a function" /></span>
          <ul>{shown.map((f) => <li key={f.name}><button type="button" title={`Add ${f.name} to the formula`} onClick={() => insert(f)}><code>{f.usage}</code><small>{f.description}</small></button></li>)}</ul>
        </div>
      )}
    </div>
  )
}

export function Expression({ value, set, columns, placeholder, label }) {
  const functions = useStore((s) => s.functions)
  const append = (text) => set(`${value ?? ''}${value && !/[\s([]$/.test(value) ? ' ' : ''}${text}`)
  return (
    <>
      <Code language="expression" value={value} onChange={set} columns={columns ?? []} functions={functions} placeholder={placeholder ?? 'e.g. [Price] * [Quantity]'} label={label} />
      {columns?.length > 0 && (
        <div className="chips">{columns.slice(0, 40).map((c) => <button type="button" key={c.name} title={`Add [${c.name}] to the formula`} onClick={() => append(`[${c.name}]`)}><TypeDot type={c.type} />{c.name}</button>)}</div>
      )}
      <FunctionHelp insert={(f) => append(`${f.name}(`)} />
    </>
  )
}

export function Formulas({ value, set, columns }) {
  const list = useList(value, set, { output_column: '', expression: '', data_type: 'Auto' })
  // A formula can use the columns made by the ones above it.
  const upTo = (i) => list.items.slice(0, i).reduce((all, f) => (f.output_column && !all.some((c) => c.name === f.output_column) ? [...all, { name: f.output_column, type: 'Auto' }] : all), columns ?? [])
  return (
    <div className="cards">
      {list.items.map((f, i) => (
        <div className="card" key={i}>
          <div className="card-head">
            <b>{i + 1}</b>
            <Text value={f.output_column} set={(v) => list.change(i, { output_column: v })} placeholder="Column name" label="Column to write" />
            <Select value={f.data_type ?? 'Auto'} set={(v) => list.change(i, { data_type: v })} options={TYPES} label="Type" />
            {list.items.length > 1 && <IconButton icon={ArrowUp} size={13} title="Move up" disabled={i === 0} onClick={() => list.move(i, i - 1)} />}
            <RemoveButton what="this formula" onClick={() => list.remove(i)} />
          </div>
          <Expression value={f.expression} set={(v) => list.change(i, { expression: v })} columns={upTo(i)} label={`Formula ${i + 1}`} />
        </div>
      ))}
      <AddButton onClick={() => list.add()}>Add a formula</AddButton>
    </div>
  )
}

export function SelectColumns({ value, set, columns }) {
  const [find, setFind] = useState('')
  const [dragged, setDragged] = useState(null)
  const saved = Array.isArray(value) ? value : []
  const byName = Object.fromEntries(saved.map((c) => [c.name, c]))
  const incoming = columns ?? []
  // Saved order first, then columns that are new since.
  const rows = [...saved, ...incoming.filter((c) => !byName[c.name]).map((c) => ({ name: c.name, keep: true, rename: '', type: '' }))]
  const typeOf = (name) => incoming.find((c) => c.name === name)?.type
  const store = (next) => set(next.map((c, i) => ({ ...c, order_index: i })))
  const change = (name, values) => store(rows.map((c) => (c.name === name ? { ...c, ...values } : c)))
  const move = (from, to) => {
    if (to < 0 || to >= rows.length || from === to) return
    const next = [...rows]
    next.splice(to, 0, next.splice(from, 1)[0])
    store(next)
  }
  if (!rows.length) return <p className="empty">Connect data to choose its columns.</p>
  const shown = rows.map((c, i) => ({ c, i })).filter(({ c }) => `${c.name} ${c.rename ?? ''}`.toLowerCase().includes(find.toLowerCase()))
  const kept = rows.filter((c) => c.keep !== false).length
  return (
    <div className="select-columns">
      <div className="multi-head">
        <span>{kept} of {rows.length} kept</span>
        <button type="button" className="link" title="Keep every column" onClick={() => store(rows.map((c) => ({ ...c, keep: true })))}>All</button>
        <button type="button" className="link" title="Drop every column" onClick={() => store(rows.map((c) => ({ ...c, keep: false })))}>None</button>
        <button type="button" className="link" title="Forget all changes made here" onClick={() => set([])}>Reset</button>
      </div>
      {rows.length > 8 && <span className="mini-search"><Search size={13} aria-hidden /><input value={find} onChange={(e) => setFind(e.target.value)} placeholder="Find a column" aria-label="Find a column" /></span>}
      <div className="column-table">
        {shown.map(({ c, i }) => {
          const type = typeOf(c.name)
          const missing = incoming.length > 0 && !type
          return (
            <div
              key={c.name} className={cx('column-row', c.keep === false && 'dropped', missing && 'missing', dragged === i && 'dragged')} onDragOver={(e) => dragged !== null && e.preventDefault()}
              onDrop={(e) => { e.preventDefault(); if (dragged !== null) move(dragged, i); setDragged(null) }}
            >
              <span
                className="grip" draggable role="button" tabIndex={0} title="Drag, or use the up and down arrow keys, to change the order" aria-label={`Move ${c.name}`} onDragStart={() => setDragged(i)} onDragEnd={() => setDragged(null)}
                onKeyDown={(e) => { const step = { ArrowUp: -1, ArrowDown: 1 }[e.key]; if (step) { e.preventDefault(); move(i, i + step) } }}
              ><GripVertical size={13} /></span>
              <input type="checkbox" checked={c.keep !== false} aria-label={`Keep ${c.name}`} title={`Keep ${c.name}`} onChange={(e) => change(c.name, { keep: e.target.checked })} />
              <TypeDot type={type ?? 'Auto'} />
              <span className="column-name" title={missing ? `${c.name} is not in the incoming data` : c.name}>{c.name}</span>
              {missing ? <RemoveButton what={c.name} onClick={() => store(rows.filter((x) => x.name !== c.name))} /> : (
                <>
                  <Text value={c.rename} set={(v) => change(c.name, { rename: v })} placeholder="New name" label={`New name for ${c.name}`} />
                  <Select value={c.type && c.type !== type ? c.type : ''} set={(v) => change(c.name, { type: v })} options={REAL_TYPES} placeholder="Same type" label={`Type of ${c.name}`} />
                </>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

const ACTIONS = [
  ['group_by', 'Group by'], ['sum', 'Total'], ['mean', 'Average'], ['count', 'Count'], ['count_all', 'Count all rows'], ['count_unique', 'Count different'], ['count_null', 'Count missing'], ['min', 'Smallest'], ['max', 'Largest'],
  ['median', 'Median'], ['mode', 'Most common'], ['std', 'Standard deviation'], ['var', 'Variance'], ['first', 'First'], ['last', 'Last'], ['concat', 'Join text'], ['concat_unique', 'Join different text'],
].map(([value, label]) => ({ value, label }))
const NUMBERS_ONLY = new Set(['sum', 'mean', 'median', 'std', 'var'])

export function Summarize({ value, set, columns }) {
  const list = useList(value, set, { column: '', action: 'group_by', output: '' })
  const add = (c) => list.add({ column: c.name, action: list.items.length && familyOf(c.type) === 'number' ? 'sum' : 'group_by', output: '' })
  return (
    <div className="cards">
      {columns?.length > 0 && (
        <Field label="Click a column to add it" group>
          <div className="chips">{columns.map((c) => <button type="button" key={c.name} title={`Add ${c.name}`} onClick={() => add(c)}><TypeDot type={c.type} />{c.name}</button>)}</div>
        </Field>
      )}
      {list.items.map((a, i) => {
        const type = columns?.find((c) => c.name === a.column)?.type
        const action = a.action ?? 'group_by'
        return (
          <div className={cx('card rule', action === 'group_by' && 'grouping')} key={i}>
            <div className="card-head">
              <Select value={action} set={(v) => list.change(i, { action: v })} options={ACTIONS} label="What to do" />
              <IconButton icon={ArrowUp} size={13} title="Move up" disabled={i === 0} onClick={() => list.move(i, i - 1)} />
              <IconButton icon={ArrowDown} size={13} title="Move down" disabled={i === list.items.length - 1} onClick={() => list.move(i, i + 1)} />
              <RemoveButton what="this rule" onClick={() => list.remove(i)} />
            </div>
            <ColumnSelect value={a.column} set={(v) => list.change(i, { column: v })} columns={columns} label="Column" required />
            <Text value={a.output} set={(v) => list.change(i, { output: v })} placeholder={a.column ? (action === 'group_by' ? a.column : `${action}_${a.column}`) : 'Name of the result'} label="Name of the result" />
            {NUMBERS_ONLY.has(action) && familyOf(type) === 'text' && type && <small className="warn-text">{a.column} holds text. Only values that look like numbers are counted.</small>}
          </div>
        )
      })}
      <AddButton onClick={() => list.add()}>Add a rule</AddButton>
    </div>
  )
}

const OPERATORS = {
  text: [['==', 'is'], ['!=', 'is not'], ['contains', 'contains'], ['not_contains', 'does not contain'], ['starts_with', 'starts with'], ['ends_with', 'ends with'], ['in', 'is one of'], ['not_in', 'is not one of'], ['is_blank', 'is blank'], ['is_not_blank', 'is not blank'], ['>', 'comes after'], ['<', 'comes before']],
  number: [['==', 'equals'], ['!=', 'does not equal'], ['>', 'is more than'], ['>=', 'is at least'], ['<', 'is less than'], ['<=', 'is at most'], ['in', 'is one of'], ['not_in', 'is not one of'], ['is_null', 'is missing'], ['is_not_null', 'is not missing']],
  date: [['==', 'is'], ['!=', 'is not'], ['>', 'is after'], ['>=', 'is on or after'], ['<', 'is before'], ['<=', 'is on or before'], ['is_null', 'is missing'], ['is_not_null', 'is not missing']],
  boolean: [['==', 'is'], ['!=', 'is not'], ['is_null', 'is missing'], ['is_not_null', 'is not missing']],
}
const EVERY_OPERATOR = [...OPERATORS.text, ...OPERATORS.number.slice(2, 6), ['is_null', 'is missing'], ['is_not_null', 'is not missing'], ['is_empty', 'is empty'], ['is_not_empty', 'is not empty']]
  .filter(([v], i, all) => all.findIndex(([x]) => x === v) === i)

export function FilterSettings({ params, set, columns }) {
  const basic = params.filterType !== 'custom'
  // Files from before conditions were a list hold a single one next to the other settings.
  const saved = params.conditions?.length ? params.conditions : [{ column: params.column ?? '', operator: params.operator ?? '==', value: params.value ?? '', logic: 'AND' }]
  const store = (conditions) => set({ conditions, column: undefined, operator: undefined, value: undefined }, 'conditions')
  const change = (i, values) => store(saved.map((c, at) => (at === i ? { ...c, ...values } : c)))
  return (
    <>
      <div className="segments" role="group" aria-label="Kind of filter">
        <button type="button" className={cx(basic && 'active')} title="Choose columns and values" aria-pressed={basic} onClick={() => set({ filterType: 'basic' })}>Conditions</button>
        <button type="button" className={cx(!basic && 'active')} title="Write a formula" aria-pressed={!basic} onClick={() => set({ filterType: 'custom' })}>Formula</button>
      </div>
      {basic ? (
        <div className="cards">
          {saved.map((c, i) => {
            const type = columns?.find((x) => x.name === c.column)?.type
            const family = familyOf(type ?? 'Auto')
            const options = (type && OPERATORS[family]) || EVERY_OPERATOR
            return (
              <div key={i}>
                {i > 0 && (
                  <div className="logic segments small" role="group" aria-label="How to combine">
                    {['AND', 'OR'].map((l) => <button type="button" key={l} className={cx((c.logic ?? 'AND') === l && 'active')} title={l === 'AND' ? 'Both must be true' : 'Either can be true'} onClick={() => change(i, { logic: l })}>{l === 'AND' ? 'and' : 'or'}</button>)}
                  </div>
                )}
                <div className="card">
                  <div className="card-head">
                    <ColumnSelect value={c.column} set={(v) => change(i, { column: v })} columns={columns} label="Column" required />
                    {saved.length > 1 && <RemoveButton what="this condition" onClick={() => store(saved.filter((_, at) => at !== i))} />}
                  </div>
                  <Select value={c.operator ?? '=='} set={(v) => change(i, { operator: v })} options={options.map(([value, label]) => ({ value, label }))} label="Condition" />
                  {!/^is_/.test(c.operator) && (family === 'boolean'
                    ? <Select value={String(c.value ?? '')} set={(v) => change(i, { value: v })} options={['true', 'false']} label="Value" />
                    : <Text value={c.value} set={(v) => change(i, { value: v })} label="Value" type={type?.startsWith('Date') && !type.startsWith('Datetime') ? 'date' : 'text'} placeholder={['in', 'not_in'].includes(c.operator) ? 'Separate values with commas' : 'Value'} />)}
                </div>
              </div>
            )
          })}
          <AddButton onClick={() => store([...saved, { column: '', operator: '==', value: '', logic: 'AND' }])}>Add a condition</AddButton>
        </div>
      ) : (
        <Field label="Keep a row when" group help="Rows where this is true go to T, the rest to F."><Expression value={params.customExpression} set={(v) => set({ customExpression: v })} columns={columns} placeholder={'e.g. [Age] > 30 AND [City] = "Paris"'} label="Filter formula" /></Field>
      )}
    </>
  )
}

export function SortSettings({ params, set, columns }) {
  const rules = params.rules?.length ? params.rules : [{ column: '', order: 'asc' }]
  const list = useList(rules, (next) => set({ rules: next }), { column: '', order: 'asc' })
  return (
    <div className="cards">
      {rules.map((r, i) => (
        <div className="card" key={i}>
          <div className="card-head">
          <b>{i ? 'then' : 'by'}</b>
          <ColumnSelect value={r.column} set={(v) => list.change(i, { column: v })} columns={columns} label="Column" required />
          <IconButton icon={ArrowUp} size={13} title="Move up" disabled={i === 0} onClick={() => list.move(i, i - 1)} />
          {rules.length > 1 && <RemoveButton what="this column" onClick={() => list.remove(i)} />}
          </div>
          <div className="segments small" role="group" aria-label="Order">
            {[['asc', 'A to Z, low to high'], ['desc', 'Z to A, high to low']].map(([order, label]) => <button type="button" key={order} className={cx((r.order ?? 'asc') === order && 'active')} title={label} aria-pressed={(r.order ?? 'asc') === order} onClick={() => list.change(i, { order })}>{label}</button>)}
          </div>
        </div>
      ))}
      <AddButton onClick={() => list.add()}>Add a column</AddButton>
    </div>
  )
}

export function JoinKeys({ params, set, left, right }) {
  const one = (v, old) => (Array.isArray(v) && v.length ? v : [old ?? ''])
  const l = one(params.left_keys, params.left_key)
  const r = one(params.right_keys, params.right_key)
  const pairs = Array.from({ length: Math.max(l.length, r.length) }, (_, i) => [l[i] ?? '', r[i] ?? ''])
  const store = (next) => set({ left_keys: next.map((p) => p[0]), right_keys: next.map((p) => p[1]), left_key: undefined, right_key: undefined }, 'keys')
  const type = (columns, name) => familyOf(columns?.find((c) => c.name === name)?.type ?? 'Auto')
  const pickLeft = (i, name) => store(pairs.map((p, at) => (at === i ? [name, p[1] || (right?.some((c) => c.name === name) ? name : '')] : p)))
  return (
    <Field label="Match rows where" group>
      <div className="cards">
        {pairs.map(([a, b], i) => {
          const [ta, tb] = [type(left, a), type(right, b)]
          return (
            <div className="card" key={i}>
              <div className="join-pair">
                <span className="port-letter">L</span><ColumnSelect value={a} set={(v) => pickLeft(i, v)} columns={left} label="Left column" required />
                {pairs.length > 1 && <RemoveButton what="this pair" onClick={() => store(pairs.filter((_, at) => at !== i))} />}
              </div>
              <div className="join-pair"><span className="port-letter">R</span><ColumnSelect value={b} set={(v) => store(pairs.map((p, at) => (at === i ? [p[0], v] : p)))} columns={right} label="Right column" required /></div>
              {a && b && ta !== tb && ![ta, tb].includes('unknown') && <small className="warn-text">One holds {ta === 'text' ? 'text' : `${ta}s`}, the other {tb === 'text' ? 'text' : `${tb}s`}. They are compared as text.</small>}
            </div>
          )
        })}
        <AddButton onClick={() => store([...pairs, ['', '']])}>Match on another column</AddButton>
      </div>
    </Field>
  )
}

export function Rules({ value, set, columns, field }) {
  const checks = field.checks ?? []
  const list = useList(value, set, { column: '', check: checks[0]?.value, value: '' })
  const NO_VALUE = new Set(['not_empty', 'unique', 'number', 'date', 'email'])
  return (
    <div className="cards">
      {!list.items.length && <p className="empty">Each rule checks a column. Rows that break one go to the Fail output, with the reason.</p>}
      {list.items.map((r, i) => (
        <div className="card" key={i}>
          <div className="card-head">
            <b>{i + 1}</b>
            <Select value={r.check} set={(v) => list.change(i, { check: v })} options={checks} label="Check" />
            <RemoveButton what="this rule" onClick={() => list.remove(i)} />
          </div>
          {r.check === 'expression' ? <Expression value={r.value} set={(v) => list.change(i, { value: v })} columns={columns} label={`Rule ${i + 1}`} /> : (
            <>
              <ColumnSelect value={r.column} set={(v) => list.change(i, { column: v })} columns={columns} label="Column" required />
              {!NO_VALUE.has(r.check) && <Text value={r.value} set={(v) => list.change(i, { value: v })} placeholder={r.check === 'one_of' ? 'Separate values with commas' : r.check === 'pattern' ? 'e.g. [A-Z]{2}\\d{4}' : 'Value'} label="Value" />}
            </>
          )}
        </div>
      ))}
      <AddButton onClick={() => list.add()}>Add a rule</AddButton>
    </div>
  )
}

export function OutputColumns({ value, set }) {
  const list = useList(value, set, { name: '', type: 'String' })
  return (
    <div className="cards">
      {list.items.map((c, i) => (
        <div className="card row" key={i}>
          <b title={`Group ${i + 1} of the pattern`}>{i + 1}</b>
          <Text value={c.name} set={(v) => list.change(i, { name: v })} placeholder="Column name" label={`Name for group ${i + 1}`} />
          <Select value={c.type ?? 'String'} set={(v) => list.change(i, { type: v })} options={REAL_TYPES} label="Type" />
          <RemoveButton what="this column" onClick={() => list.remove(i)} />
        </div>
      ))}
      <AddButton onClick={() => list.add()}>Add a column</AddButton>
    </div>
  )
}

export function TypeOverrides({ value, set, columns }) {
  const [open, setOpen] = useState(false)
  const chosen = value && typeof value === 'object' ? value : {}
  const names = columns?.map((c) => c.name) ?? Object.keys(chosen)
  if (!names.length) return <p className="empty">Choose a file to see its columns.</p>
  const count = Object.values(chosen).filter(Boolean).length
  return (
    <>
      <Toggle value={open} set={setOpen} label={count ? `Change types (${count} changed)` : 'Change types'} />
      {open && (
        <div className="column-table">
          {names.map((name) => {
            const type = columns?.find((c) => c.name === name)?.type
            return (
              <div className="column-row types" key={name}>
                <TypeDot type={chosen[name] || type || 'Auto'} /><span className="column-name" title={name}>{name}</span>
                <Select value={chosen[name] ?? ''} set={(v) => { const next = { ...chosen, [name]: v }; if (!v) delete next[name]; set(next) }} options={REAL_TYPES} placeholder="As read" label={`Type of ${name}`} />
              </div>
            )
          })}
        </div>
      )}
    </>
  )
}
