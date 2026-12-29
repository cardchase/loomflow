# Loomflow interface

The browser interface of Loomflow. See the [architecture guide](../docs/architecture.md) for how it works with the engine.

React, React Flow, Zustand and Vite.

| Where | What |
| --- | --- |
| `src/store.js` | All state: open workflows, results, settings and messages |
| `src/lib/graph.js` | Changes to the shape of a workflow, reading and writing files |
| `src/lib/schema.js` | Works out which columns reach a tool before the workflow has run |
| `src/components/` | The screen: canvas, tool panel, settings panel, results, dialogs |
| `src/fields/` | The settings a tool can have |
| `src/styles/theme.css` | Colours and fonts for both themes |
| `e2e/` | Browser tests |

`npm run dev` starts the interface on port 5173 and expects the engine on port 8000. Copy `.env.example` to `.env.local` to use another address. `npm run lint` and `npm run e2e` check the work.
