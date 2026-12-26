import React from 'react'
import ReactDOM from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource-variable/outfit'
import '@fontsource-variable/jetbrains-mono'
import '@fontsource-variable/geist'
import '@fontsource-variable/geist-mono'
import '@fontsource-variable/roboto'
import '@fontsource-variable/open-sans'
import '@fontsource/fira-sans/400.css'
import '@fontsource/fira-sans/600.css'
import '@xyflow/react/dist/base.css'
import './styles/theme.css'
import './styles/app.css'
import './styles/canvas.css'
import './styles/panels.css'
import App from './App'
import { reportError } from './lib/api'

class Boundary extends React.Component {
  state = { error: null }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    reportError(`${error.stack}\n${info.componentStack}`)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div className="crash">
        <h1>Something went wrong</h1>
        <p>Your workflows are safe in this browser. Reload the page to carry on.</p>
        <button type="button" className="button primary" onClick={() => window.location.reload()}>Reload</button>
        <pre>{String(this.state.error)}</pre>
      </div>
    )
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(<Boundary><App /></Boundary>)
