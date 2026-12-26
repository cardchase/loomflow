// Opens the running Loomflow in a browser, runs an example and saves what it looks like. Used by test_release.ps1.
import { createRequire } from 'node:module'

const { chromium } = createRequire(new URL('../../frontend/package.json', import.meta.url))('@playwright/test')
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 2 })
const problems = []
page.on('pageerror', (e) => problems.push(e.message))
await page.goto(process.env.LOOMFLOW_URL)
await page.getByText('Sales report').first().click()
await page.locator('button.run').click()
await page.locator('.tool-node[data-tool=visualization]').first().click()
await page.waitForTimeout(3000)
await page.screenshot({ path: `${process.env.SHOTS}/installed.png` })
await browser.close()
if (problems.length) throw new Error(problems.join('\n'))
