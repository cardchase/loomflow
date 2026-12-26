import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-react'
import { cx } from '../lib/cx'
import { useStore } from '../store'

export function IconButton({ icon: Icon, label, title, active, className, size = 16, ...rest }) {
  return (
    <button type="button" className={cx('icon-button', active && 'active', label && 'with-label', className)} title={title ?? label} aria-label={title ?? label} aria-pressed={active} {...rest}>
      <Icon size={size} aria-hidden />
      {label && <span>{label}</span>}
    </button>
  )
}

export function Modal({ title, onClose, wide, children, footer }) {
  const box = useRef(null)
  const close = useRef(onClose)
  useEffect(() => {
    close.current = onClose
  })
  useEffect(() => {
    const before = document.activeElement
    const node = box.current
    if (!node.contains(document.activeElement)) (node.querySelector('[data-autofocus]') ?? node).focus()
    const onKey = (e) => {
      if (e.key === 'Escape') close.current()
      if (e.key !== 'Tab') return
      const stops = [...node.querySelectorAll('button, input, select, textarea, a[href]')].filter((x) => !x.disabled && x.offsetParent)
      const [first, last] = [stops[0], stops.at(-1)]
      if (!first) return
      if (e.shiftKey ? document.activeElement === first || document.activeElement === node : document.activeElement === last) {
        e.preventDefault()
        ;(e.shiftKey ? last : first).focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      before?.focus?.()
    }
  }, [])
  return (
    <div className="backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <section className={cx('modal', wide && 'wide')} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={box}>
        <header>
          <h2>{title}</h2>
          <IconButton icon={X} title="Close" onClick={onClose} />
        </header>
        <div className="modal-body">{children}</div>
        {footer && <footer>{footer}</footer>}
      </section>
    </div>
  )
}

/** The question the store is asking, if any. */
export function Question() {
  const dialog = useStore((s) => s.dialog)
  return dialog && <QuestionBox key={dialog.title} dialog={dialog} />
}

function QuestionBox({ dialog }) {
  const [text, setText] = useState(dialog.input?.value ?? '')
  const submit = (value) => dialog.resolve(dialog.input ? (value ? text.trim() || null : value) : value)
  return (
    <Modal title={dialog.title} onClose={() => dialog.resolve(null)} footer={(
      <>
        <button type="button" className="button" onClick={() => dialog.resolve(null)}>Cancel</button>
        {dialog.choices.map((c) => (
          <button type="button" key={c.label} className={cx('button', c.kind ?? 'primary')} disabled={dialog.input && !text.trim()} onClick={() => submit(c.value)}>{c.label}</button>
        ))}
      </>
    )}>
      {dialog.text && <p>{dialog.text}</p>}
      {dialog.input && (
        <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) submit(dialog.choices[0].value) }}>
          <label className="field">
            <span className="field-label">{dialog.input.label}</span>
            <input data-autofocus value={text} onChange={(e) => setText(e.target.value)} onFocus={(e) => e.target.select()} />
          </label>
        </form>
      )}
    </Modal>
  )
}

const TOAST_ICONS = { success: CheckCircle2, error: AlertTriangle, info: Info }

export function Toasts() {
  const toasts = useStore((s) => s.toasts)
  const close = useStore((s) => s.closeToast)
  return (
    <div className="toasts" role="status" aria-live="polite">
      {toasts.map((t) => {
        const Icon = TOAST_ICONS[t.kind]
        return (
          <div key={t.id} className={cx('toast', t.kind)}>
            <Icon size={17} aria-hidden />
            <span>{t.message}</span>
            {t.action && <button type="button" className="link" onClick={() => { t.action.run(); close(t.id) }}>{t.action.label}</button>}
            <IconButton icon={X} size={14} title="Dismiss" onClick={() => close(t.id)} />
          </div>
        )
      })}
    </div>
  )
}

/** A button that opens a small menu. Items: {label, icon, run, hint} or null for a line. */
export function Menu({ icon: Icon, label, title, items, align = 'left' }) {
  const [open, setOpen] = useState(false)
  const box = useRef(null)
  useEffect(() => {
    if (!open) return
    const away = (e) => (e.type === 'keydown' ? e.key === 'Escape' : !box.current?.contains(e.target)) && setOpen(false)
    document.addEventListener('pointerdown', away, true)
    document.addEventListener('keydown', away)
    return () => {
      document.removeEventListener('pointerdown', away, true)
      document.removeEventListener('keydown', away)
    }
  }, [open])
  return (
    <div className="menu" ref={box}>
      <button type="button" className={cx('icon-button', label && 'with-label', open && 'active')} title={title ?? label} aria-label={title ?? label} aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon size={16} aria-hidden />
        {label && <span>{label}</span>}
      </button>
      {open && (
        <div className={cx('menu-list', align)} role="menu">
          {items.map((item, i) => (item ? (
            <button type="button" role="menuitem" key={item.label} title={item.label} disabled={item.disabled} onClick={() => { setOpen(false); item.run() }}>
              {item.icon && <item.icon size={15} aria-hidden />}
              <span>{item.label}</span>
              {item.hint && <kbd>{item.hint}</kbd>}
            </button>
          ) : <hr key={`line-${i}`} />))}
        </div>
      )}
    </div>
  )
}

/** The thin bar between two panels. Drag it, or use the arrow keys. */
export function Splitter({ axis, value, set, min, max, reverse, label }) {
  const clamp = (v) => Math.round(Math.min(max(), Math.max(min, v)))
  const drag = (e) => {
    e.preventDefault()
    e.currentTarget.setPointerCapture(e.pointerId)
    const start = axis === 'x' ? e.clientX : e.clientY
    const node = e.currentTarget
    const move = (m) => set(clamp(value + ((axis === 'x' ? m.clientX : m.clientY) - start) * (reverse ? -1 : 1)))
    const end = () => {
      node.removeEventListener('pointermove', move)
      node.removeEventListener('pointerup', end)
      node.removeEventListener('pointercancel', end)
    }
    node.addEventListener('pointermove', move)
    node.addEventListener('pointerup', end)
    node.addEventListener('pointercancel', end)
  }
  const onKeyDown = (e) => {
    const step = { ArrowLeft: -20, ArrowUp: -20, ArrowRight: 20, ArrowDown: 20 }[e.key]
    if (step) set(clamp(value + step * (reverse ? -1 : 1)))
  }
  return <div className={`splitter ${axis}`} role="separator" tabIndex={0} aria-label={label} title={label} aria-orientation={axis === 'x' ? 'vertical' : 'horizontal'} aria-valuenow={value} onPointerDown={drag} onKeyDown={onKeyDown} />
}
