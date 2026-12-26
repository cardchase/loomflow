import { cx } from '../lib/cx'
import { Field, Select, Toggle } from '../fields/basic'
import { DEFAULT_SETTINGS, useStore } from '../store'
import { Modal } from './ui'

const FONTS = ['Outfit', 'Inter', 'Geist', 'Roboto', 'Open Sans', 'Fira Sans', 'JetBrains Mono', 'Geist Mono']

export function Appearance({ onClose }) {
  const s = useStore((x) => x.settings)
  const { setSettings: set } = useStore.getState()
  const choice = (key, options) => (
    <div className="segments">{options.map(([value, label]) => <button type="button" key={value} className={cx(s[key] === value && 'active')} title={label} aria-pressed={s[key] === value} onClick={() => set({ [key]: value })}>{label}</button>)}</div>
  )
  return (
    <Modal title="Appearance" onClose={onClose} footer={<button type="button" className="button" onClick={() => set(DEFAULT_SETTINGS)}>Back to the defaults</button>}>
      <Field label="Theme" group>{choice('theme', [['light', 'Light'], ['dark', 'Dark']])}</Field>
      <Field label="Workflows run" group>{choice('direction', [['horizontal', 'Left to right'], ['vertical', 'Top to bottom']])}</Field>
      <Field label="Wires" group>{choice('wireStyle', [['default', 'Curved'], ['smoothstep', 'Rounded'], ['step', 'Square'], ['straight', 'Straight']])}</Field>
      <Field label="Canvas background" group>{choice('canvasBackground', [['dots', 'Dots'], ['lines', 'Lines'], ['cross', 'Crosses'], ['none', 'Plain']])}</Field>
      <Toggle value={s.animatedWires} set={(v) => set({ animatedWires: v })} label="Moving wires" help="Wires always move while a workflow runs." />
      <Toggle value={s.minimap} set={(v) => set({ minimap: v })} label="Small map of the workflow" />
      <div className="columns">
        <Field label="Headings font"><Select value={s.primaryFont} set={(v) => set({ primaryFont: v })} options={FONTS} /></Field>
        <Field label="Text font"><Select value={s.secondaryFont} set={(v) => set({ secondaryFont: v })} options={FONTS} /></Field>
        <Field label="Data font"><Select value={s.dataPreviewFont} set={(v) => set({ dataPreviewFont: v })} options={FONTS} /></Field>
        <Field label={`Data text size: ${s.dataPreviewFontSize}`}><input type="range" min="10" max="20" step="0.5" value={s.dataPreviewFontSize} onChange={(e) => set({ dataPreviewFontSize: e.target.value })} /></Field>
      </div>
      <Toggle value={s.fontStyleBold} set={(v) => set({ fontStyleBold: v })} label="Bold text everywhere" />
      <Toggle value={s.fontStyleItalic} set={(v) => set({ fontStyleItalic: v })} label="Italic text everywhere" />
      <Toggle value={s.fontStyleUnderline} set={(v) => set({ fontStyleUnderline: v })} label="Underlined text everywhere" />
    </Modal>
  )
}
