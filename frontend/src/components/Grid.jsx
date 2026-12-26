import { useMemo } from 'react'
import { AllCommunityModule, ModuleRegistry, themeQuartz } from 'ag-grid-community'
import { AgGridReact } from 'ag-grid-react'
import { url } from '../lib/api'
import { familyOf } from '../lib/schema'
import { TypeDot } from '../fields/basic'

ModuleRegistry.registerModules([AllCommunityModule])

const theme = themeQuartz.withParams({
  backgroundColor: 'var(--panel)', foregroundColor: 'var(--ink)', headerBackgroundColor: 'var(--panel-2)', headerTextColor: 'var(--ink-2)', oddRowBackgroundColor: 'var(--stripe)', borderColor: 'var(--line)', accentColor: 'var(--accent)',
  fontFamily: 'var(--font-data)', fontSize: 'var(--size-data)', headerFontSize: 'var(--size-data)', headerFontWeight: 600, spacing: 5, rowHeight: 28, headerHeight: 32, wrapperBorderRadius: 0, wrapperBorder: false, browserColorScheme: 'inherit',
})

const format = (value, column) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'object') return JSON.stringify(value)
  if (typeof value === 'number') {
    if (column.semantic_type === 'percentage') return `${(value * 100).toLocaleString(undefined, { maximumFractionDigits: 2 })}%`
    if (column.semantic_type === 'currency') return value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    // 0.1 + 0.2 is stored as 0.30000000000000004. Show what people expect, and leave the data as it is.
    return String(Number(value.toPrecision(14)))
  }
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  if (/^Datetime/.test(column.type)) return String(value).replace('T', ' ').replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '')
  return String(value)
}

const IMAGE = /\.(png|jpe?g|gif|webp|bmp)$/i

function Cell({ value, valueFormatted }) {
  if (value === null || value === undefined) return <i className="null">null</i>
  if (value === '') return <i className="null">empty</i>
  if (typeof value === 'string' && IMAGE.test(value) && !/^https?:/.test(value)) {
    return <span className="image-cell"><img src={url('/local-image', { path: value })} alt="" loading="lazy" onError={(e) => { e.target.hidden = true }} />{value}</span>
  }
  if (typeof value === 'string' && /^https?:\/\/\S+$/.test(value)) return <a href={value} target="_blank" rel="noreferrer">{value}</a>
  return valueFormatted
}

function Header({ displayName, column, progressSort, enableFilterButton, showFilter, type }) {
  const sort = column.getSort()
  return (
    <div className="grid-head">
      <button type="button" title={`${displayName}. Click to sort the rows shown.`} onClick={(e) => progressSort(e.shiftKey)}>
        <TypeDot type={type} /><span>{displayName}</span>{sort && <b aria-label={sort === 'asc' ? 'ascending' : 'descending'}>{sort === 'asc' ? '↑' : '↓'}</b>}
      </button>
      {enableFilterButton && <button type="button" className={column.isFilterActive() ? 'on' : undefined} title={`Filter ${displayName}`} aria-label={`Filter ${displayName}`} onClick={(e) => showFilter(e.currentTarget)}>⌄</button>}
    </div>
  )
}

export default function Grid({ schema, rows, wrap, narrow }) {
  const columns = useMemo(() => [
    { headerName: '#', valueGetter: 'node.rowIndex + 1', width: 58, pinned: 'left', sortable: false, filter: false, resizable: false, cellClass: 'row-number', suppressMovable: true },
    ...schema.map((c, i) => {
      const family = familyOf(c.type)
      // Values are read by name rather than by path, because a column can be called "a.b".
      return {
        colId: `c${i}`, headerName: c.name, valueGetter: (p) => p.data[c.name], valueFormatter: (p) => format(p.value, c), cellRenderer: Cell, headerComponent: Header, headerComponentParams: { type: c.type },
        filter: family === 'number' ? 'agNumberColumnFilter' : 'agTextColumnFilter', cellDataType: false, cellClass: family === 'number' ? 'number-cell' : undefined, wrapText: wrap, autoHeight: wrap,
        ...(narrow ? { width: 90, minWidth: 50 } : { minWidth: 70, width: Math.min(320, Math.max(100, 62 + 8 * Math.max(c.name.length, ...rows.slice(0, 30).map((r) => format(r[c.name], c).length)))) }),
      }
    }),
  ], [schema, rows, wrap, narrow])
  return (
    <div className="grid">
      <AgGridReact theme={theme} columnDefs={columns} rowData={rows} enableCellTextSelection ensureDomOrder suppressDragLeaveHidesColumns animateRows={false} suppressScrollOnNewData />
    </div>
  )
}
