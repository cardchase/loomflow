import { useMemo, useRef, useState } from 'react'
import { Box, ChevronDown, PanelLeftClose, Search, Star, StickyNote, X } from 'lucide-react'
import { cx } from '../lib/cx'
import { CATEGORIES, iconFor } from '../lib/icons'
import { useStore } from '../store'
import { IconButton } from './ui'

const LAYOUT_TOOLS = [
  { id: 'comment', name: 'Comment', icon: StickyNote, description: 'A note on the canvas.' },
  { id: 'container', name: 'Container', icon: Box, description: 'A box to group tools. Switch it off to skip them, or fold it to save space.' },
]
// Words people coming from Alteryx or a spreadsheet may look for.
const ALSO = {
  databaseInput: 'sql postgres mysql oracle server snowflake', databaseOutput: 'sql postgres mysql oracle server', pivot: 'cross tab crosstab', unpivot: 'melt', transpose: 'melt', binning: 'bucket group',
  append_fields: 'cross join cartesian', find_replace: 'vlookup lookup', join: 'vlookup merge lookup', summarize: 'group by total sum average count aggregate', formula: 'calculate column if', data_cleansing: 'clean trim',
  imputation: 'null blank missing impute', predict: 'regression random forest machine learning model classify', clustering: 'k-means kmeans segment', forecast: 'time series arima ets', hypothesis_test: 't-test anova chi p-value significance',
  create_samples: 'train test holdout', download: 'http rest api request', select: 'rename type columns drop reorder', fuzzy_match: 'similar duplicate', mask_data: 'gdpr privacy hash anonymise', visualization: 'graph plot bar line', unique: 'duplicates distinct dedupe',
  validate_data: 'check test expect rule', text_to_columns: 'split', union: 'append stack', record_id: 'index row number', reportBuilder: 'html print', evaluate: 'accuracy score rmse', outliers: 'anomaly', folderInput: 'directory', textInput: 'paste type table',
}

export function Palette() {
  const list = useStore((s) => s.toolList)
  const favorites = useStore((s) => s.favorites)
  const engine = useStore((s) => s.engine)
  const showTools = useStore((s) => s.settings.showTools)
  const [text, setText] = useState('')
  const [closed, setClosed] = useState({})
  const input = useRef(null)
  const words = text.toLowerCase().split(/\s+/).filter(Boolean)
  const groups = useMemo(() => {
    const byGroup = CATEGORIES.map(([id, label]) => ({ id, label, tools: id === 'favorites' ? favorites.map((f) => list.find((t) => t.id === f)).filter(Boolean) : list.filter((t) => t.category === id) }))
    const known = new Set(CATEGORIES.map(([id]) => id))
    const rest = list.filter((t) => !known.has(t.category))
    return [...byGroup, { id: 'other', label: 'Other', tools: rest }, { id: 'layout', label: 'Canvas', tools: LAYOUT_TOOLS }].filter((g) => g.tools.length)
  }, [list, favorites])
  const found = words.length
    ? groups.filter((g) => g.id !== 'favorites').flatMap((g) => g.tools)
      .map((t) => {
        const name = t.name.toLowerCase()
        const rest = `${t.description ?? ''} ${ALSO[t.id] ?? ''} ${t.category ?? ''}`.toLowerCase()
        return { t, score: words.every((w) => name.includes(w)) ? (name.startsWith(words[0]) ? 3 : 2) : words.every((w) => name.includes(w) || rest.includes(w)) ? 1 : 0 }
      }).filter((x) => x.score).sort((a, b) => b.score - a.score).map((x) => x.t)
    : null

  // This button goes away with the panel, so the focus moves to the one that brings it back.
  const hide = () => {
    useStore.getState().toggleTools()
    document.getElementById('tools-toggle')?.focus()
  }

  // The panel stays loaded while it is hidden, so the search and the folded groups are kept.
  return (
    <aside className="palette" aria-label="Tools" hidden={!showTools}>
      <div className="palette-head">
        <div className="search">
          <Search size={15} aria-hidden />
          <input
            ref={input} id="tool-search" type="text" placeholder="Find a tool" aria-label="Find a tool" title="Find a tool ( / )" value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') { setText(''); e.target.blur() }
              if (e.key === 'Enter' && found?.length) { useStore.getState().addNext(found[0].id); setText('') }
            }}
          />
          {text && <IconButton icon={X} size={13} title="Clear" onClick={() => { setText(''); input.current.focus() }} />}
        </div>
        <IconButton icon={PanelLeftClose} title="Hide the tools (Ctrl+B)" onClick={hide} />
      </div>
      <div className="palette-scroll">
        {engine !== 'ready' && <p className="muted pad">{engine === 'loading' ? 'Loading tools…' : 'Tools appear here once the engine is running.'}</p>}
        {found && (found.length ? <ToolGrid tools={found} favorites={favorites} /> : <p className="muted pad">No tool matches “{text}”.</p>)}
        {!found && groups.map((g) => (
          <section key={g.id}>
            <button type="button" className="group-title" data-cat={g.id} aria-expanded={!closed[g.id]} title={`${closed[g.id] ? 'Show' : 'Hide'} ${g.label}`} onClick={() => setClosed({ ...closed, [g.id]: !closed[g.id] })}>
              <i />{g.label}<small>{g.tools.length}</small><ChevronDown size={14} className={cx('chevron', closed[g.id] && 'closed')} aria-hidden />
            </button>
            {!closed[g.id] && <ToolGrid tools={g.tools} favorites={favorites} />}
          </section>
        ))}
      </div>
    </aside>
  )
}

function ToolGrid({ tools, favorites }) {
  const { addNext, toggleFavorite } = useStore.getState()
  return (
    <div className="tool-grid">
      {tools.map((t) => {
        const Icon = typeof t.icon === 'string' ? iconFor(t) : t.icon ?? iconFor(t)
        const starred = favorites.includes(t.id)
        return (
          <div className="tool-tile" key={t.id} data-cat={t.category ?? 'layout'}>
            <button
              type="button" draggable title={`${t.name}: ${t.description ?? ''}\nDrag it to the canvas, or click to add it after the selected tool.`} onClick={() => addNext(t.id)}
              onDragStart={(e) => { e.dataTransfer.setData('application/loomflow', t.id); e.dataTransfer.effectAllowed = 'move' }}
            >
              <span className="tool-icon"><Icon size={18} aria-hidden /></span>
              <span className="tool-name">{t.name}</span>
            </button>
            {t.category && (
              <button type="button" className={cx('star', starred && 'on')} title={starred ? 'Remove from favorites' : 'Add to favorites'} aria-label={`${starred ? 'Remove' : 'Add'} ${t.name} ${starred ? 'from' : 'to'} favorites`} onClick={() => toggleFavorite(t.id)}>
                <Star size={12} fill={starred ? 'currentColor' : 'none'} />
              </button>
            )}
          </div>
        )
      })}
    </div>
  )
}
