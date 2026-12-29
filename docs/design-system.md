# Design system

Every colour and font is a variable in `frontend/src/styles/theme.css`, with a value for the light and the dark theme. Use the variables, not fixed values.

| Element | Convention |
| --- | --- |
| **Fonts** | Outfit for headings, tool names and buttons. Inter for text. JetBrains Mono for formulas, code and logs. They are bundled, and people can change them under Appearance |
| **Tool colours** | Each group has its own colour, such as `--cat-inout` and `--cat-prep`. An element with `data-cat="prep"` receives it as `--cat` |
| **Status** | A tick for finished, a triangle for failed, a clock for waiting and a skip sign for skipped. Orange means that the settings changed after the last run. A blue glow with a database symbol means that the result is cached |
| **Column types** | `A` text, `1` number, `D` date, `✓` true or false, `{}` nested, `?` not known yet |
| **Panels** | White or dark blue with thin lines. The bars on the canvas are translucent |
| **Motion** | Short, and switched off for people who ask their computer for less movement |

## Accessibility

- Never use colour as the only signal. Every status also has a symbol.
- Give every button a `title` that says what it does.
- Make every control usable with the keyboard, and give it a label.

## Wording

Write for someone who knows their data but not the software. Use short sentences, name the thing the person sees on screen, and let an error message say what to do next.
