import { defineConfig } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// Runs against the built interface and a real engine that keeps its files in a temporary folder.
// Set PYTHON to the interpreter that has backend/requirements.txt installed.
const port = 8765

export default defineConfig({
  testDir: 'e2e',
  timeout: 40_000,
  expect: { timeout: 8000 },
  workers: 3,
  fullyParallel: true,
  use: { baseURL: `http://127.0.0.1:${port}`, viewport: { width: 1500, height: 900 }, actionTimeout: 6000 },
  webServer: {
    command: `npm run build && ${process.env.PYTHON ?? 'python'} ../backend/run.py`,
    url: `http://127.0.0.1:${port}/api/health`,
    timeout: 90_000,
    env: { PORT: String(port), LOOMFLOW_DATA_DIR: process.env.LOOMFLOW_DATA_DIR ?? mkdtempSync(join(tmpdir(), 'loomflow-e2e-')) },
  },
})
