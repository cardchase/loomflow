# Look and feel

Every colour and font is a variable in `frontend/src/styles/theme.css`, with a value for the light and the dark theme. Use the variables, not fixed colours.

- **Fonts.** Outfit for headings, tool names and buttons. Inter for text. JetBrains Mono for formulas, code and logs. People can change them under Appearance. They are bundled, so nothing is loaded from other websites.
- **Tool colours.** Each group has its own colour, `--cat-inout`, `--cat-prep` and so on. An element with `data-cat="prep"` gets it as `--cat`.
- **Status.** A tick for finished, a triangle for failed, a clock for waiting, a skip sign for skipped. Orange means the settings changed after the last run. A blue glow and a database sign mean the result is cached. Every colour comes with a sign.
- **Column types.** `A` text, `1` number, `D` date, `✓` true or false, `{}` nested, `?` not known yet.
- **Panels.** White or dark blue, with thin lines. The bars on the canvas are see-through with a blur.
- **Movement.** Short, and switched off for people who ask their computer for less movement.
- **Tooltips.** Every button has a `title`.
