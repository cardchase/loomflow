import { useEffect, useMemo, useRef } from 'react'
import { autocompletion, closeBrackets, closeBracketsKeymap, completionKeymap, snippet } from '@codemirror/autocomplete'
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands'
import { python } from '@codemirror/lang-python'
import { sql } from '@codemirror/lang-sql'
import { bracketMatching, HighlightStyle, StreamLanguage, syntaxHighlighting } from '@codemirror/language'
import { Compartment, EditorState } from '@codemirror/state'
import { EditorView, keymap, lineNumbers, placeholder as hint } from '@codemirror/view'
import { tags } from '@lezer/highlight'

const colors = HighlightStyle.define([
  { tag: tags.keyword, color: 'var(--code-keyword)' }, { tag: [tags.string, tags.special(tags.string)], color: 'var(--code-string)' },
  { tag: [tags.number, tags.bool, tags.null], color: 'var(--code-number)' }, { tag: tags.comment, color: 'var(--ink-3)', fontStyle: 'italic' },
  { tag: [tags.function(tags.variableName), tags.standard(tags.variableName)], color: 'var(--code-function)' }, { tag: tags.propertyName, color: 'var(--code-column)', fontWeight: 600 },
])

const formula = StreamLanguage.define({
  token(s) {
    if (s.eatSpace()) return null
    if (s.match(/^"(?:[^"\\]|\\.)*"?/) || s.match(/^'(?:[^'\\]|\\.)*'?/)) return 'string'
    if (s.match(/^\[[^\]]*\]?/)) return 'propertyName'
    if (s.match(/^(\/\/|#).*/)) return 'comment'
    if (s.match(/^\d+(\.\d+)?/)) return 'number'
    if (s.match(/^(if|then|elseif|else|endif|and|or|not|in|true|false|null|case|when|end)\b/i)) return 'keyword'
    if (s.match(/^[A-Za-z_]\w*(?=\s*\()/)) return 'variableName.function'
    if (s.match(/^\w+/)) return null
    s.next()
    return null
  },
})

const WORDS = ['IF', 'THEN', 'ELSEIF', 'ELSE', 'ENDIF', 'AND', 'OR', 'NOT', 'IN', 'TRUE', 'FALSE', 'NULL']

/** A small code editor. `columns` and `functions` feed its suggestions. */
export default function CodeField({ value, onChange, language, columns = [], functions = [], placeholder, label }) {
  const box = useRef(null)
  const view = useRef(null)
  const live = useRef({})
  const hints = useMemo(() => new Compartment(), [])
  useEffect(() => {
    live.current = { onChange, columns, functions, language }
  })

  useEffect(() => {
    const suggest = (context) => {
      const { columns: cols, functions: fns, language: lang } = live.current
      if (lang === 'expression') {
        const bracket = context.matchBefore(/\[[^\]]*$/)
        if (bracket) {
          return { from: bracket.from, options: cols.map((c) => ({ label: `[${c.name}]`, type: 'property', detail: c.type, apply: (v, _, from, to) => v.dispatch({ changes: { from, to: v.state.sliceDoc(to, to + 1) === ']' ? to + 1 : to, insert: `[${c.name}]` }, selection: { anchor: from + c.name.length + 2 } }) })), validFor: /^\[[^\]]*$/ }
        }
        const word = context.matchBefore(/\w+$/)
        if (!word && !context.explicit) return null
        return {
          from: word?.from ?? context.pos,
          options: [
            ...cols.map((c) => ({ label: `[${c.name}]`, displayLabel: c.name, type: 'property', detail: c.type, boost: 1 })).map((o) => ({ ...o, label: o.displayLabel, apply: `[${o.displayLabel}]` })),
            ...fns.map((f) => ({ label: f.name, type: 'function', detail: f.usage.slice(f.name.length), info: f.description, apply: snippet(`${f.name}(\${})`) })),
            ...WORDS.map((w) => ({ label: w, type: 'keyword' })),
          ],
        }
      }
      const quote = context.matchBefore(/["'][\w ]*$/)
      const word = context.matchBefore(/\w+$/)
      if (lang === 'python' && quote) return { from: quote.from + 1, options: cols.map((c) => ({ label: c.name, type: 'property', detail: c.type })) }
      return lang === 'python' && word ? { from: word.from, options: ['df', 'df_out', 'pl', 'pl.col(', 'with_columns(', 'filter(', 'group_by(', 'agg(', 'select(', 'sort(', 'to_pandas()'].map((label) => ({ label, type: 'function' })) } : null
    }
    const syntax = { python: python(), sql: sql() }[language] ?? formula
    const editor = new EditorView({
      parent: box.current,
      state: EditorState.create({
        doc: value ?? '',
        extensions: [
          history(), bracketMatching(), closeBrackets(), syntax, syntaxHighlighting(colors), EditorView.lineWrapping, language === 'python' ? lineNumbers() : [],
          autocompletion(language === 'sql' ? {} : { override: [suggest] }), hints.of(placeholder ? hint(placeholder) : []),
          EditorView.contentAttributes.of({ 'aria-label': label ?? 'Code' }),
          keymap.of([...closeBracketsKeymap, ...completionKeymap, ...defaultKeymap.filter((k) => k.key !== 'Mod-Enter'), ...historyKeymap, ...(language === 'python' ? [indentWithTab] : [])]),
          EditorView.updateListener.of((u) => u.docChanged && live.current.onChange(u.state.doc.toString())),
        ],
      }),
    })
    view.current = editor
    return () => editor.destroy()
    // The editor keeps its own text. Later changes from outside arrive in the effect below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language])

  useEffect(() => {
    const editor = view.current
    const now = editor.state.doc.toString()
    if ((value ?? '') !== now) editor.dispatch({ changes: { from: 0, to: now.length, insert: value ?? '' } })
  }, [value])

  return <div className={`code-field ${language}`} ref={box} />
}
