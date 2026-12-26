import { expect, test as base } from '@playwright/test'
import { readFileSync } from 'node:fs'

// Every test also fails if the page reports an error.
const test = base.extend({
  page: async ({ page }, use) => {
    const problems = []
    page.on('pageerror', (e) => problems.push(e.message))
    page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/status of (4|5)\d\d/.test(m.text()) && problems.push(m.text()))
    await page.goto('/')
    await expect(page.locator('.tool-tile').first()).toBeVisible()
    await use(page)
    expect(problems).toEqual([])
  },
})

const CSV = 'Region,Product,Units,Price\nNorth,Tea,10,3.5\nSouth,Tea,4,3.5\nNorth,Coffee,7,6\nEast,Coffee,12,6.2'
const tile = (page, name) => page.locator('.tool-tile > button:first-child').filter({ has: page.locator('.tool-name', { hasText: new RegExp(`^${name}$`) }) }).last()
const node = (page, type, at = 0) => page.locator(`.tool-node[data-tool=${type}]`).nth(at)
const face = (page, type, at) => node(page, type, at).locator('.tool-face')
const add = (page, name) => tile(page, name).click()
const text = async (page, content = CSV) => {
  await add(page, 'Text Input')
  await page.getByLabel('Data', { exact: true }).fill(content)
}
const run = async (page) => {
  await page.locator('button.run').click()
  await expect(page.locator('button.run')).toHaveText('Run')
}
const drag = async (page, from, to) => {
  const [a, b] = [await from.boundingBox(), await to.boundingBox()]
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2)
  await page.mouse.down()
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 12 })
  await page.mouse.up()
}
const edges = (page) => page.locator('.react-flow__edge')

test('build a flow, run it and read the result', async ({ page }) => {
  await text(page)
  await add(page, 'Formula')
  await page.getByLabel('Column to write').fill('Total')
  await page.locator('.cm-content').click()
  await page.keyboard.type('[Units] * [Pri')
  await page.locator('.cm-tooltip-autocomplete li').first().waitFor()
  await page.waitForTimeout(120)
  await page.keyboard.press('Enter')
  await expect(page.locator('.cm-content')).toHaveText('[Units] * [Price]')
  await add(page, 'Filter')
  await page.getByLabel('Column', { exact: true }).selectOption('Total')
  await page.getByLabel('Condition', { exact: true }).selectOption('is more than').catch(() => page.getByLabel('Condition', { exact: true }).selectOption('comes after'))
  await page.getByLabel('Value', { exact: true }).fill('35')
  await run(page)
  await expect(node(page, 'filter')).toContainText('T: 2  F: 2')
  await expect(page.locator('.grid')).toContainText('74.4')
  await page.getByRole('button', { name: /^False/ }).click()
  await expect(page.locator('.grid')).not.toContainText('74.4')
  await page.getByRole('tab', { name: 'Insights' }).click()
  await expect(page.locator('.insights article')).toHaveCount(5)
  await page.getByRole('tab', { name: 'Log' }).click()
  await expect(page.locator('.log')).toContainText('Running 3 of 3 tools')
})

test('drag tools, wire them by hand, drop one on a wire, undo and redo', async ({ page }) => {
  await text(page)
  const canvas = page.locator('.canvas')
  await tile(page, 'Browse').dragTo(canvas, { targetPosition: { x: 760, y: 420 } })
  await expect(edges(page)).toHaveCount(0)
  await drag(page, node(page, 'textInput').locator('[data-port=output]'), node(page, 'browse').locator('[data-port=input]'))
  await expect(edges(page)).toHaveCount(1)
  const [a, b, c] = [await node(page, 'textInput').locator('[data-port=output]').boundingBox(), await node(page, 'browse').locator('[data-port=input]').boundingBox(), await canvas.boundingBox()]
  await tile(page, 'Sort').dragTo(canvas, { targetPosition: { x: (a.x + b.x) / 2 + 6 - c.x, y: (a.y + b.y) / 2 + 6 - c.y } })
  await expect(edges(page)).toHaveCount(2)
  await page.getByRole('button', { name: 'Undo' }).click()
  await expect(node(page, 'sort')).toHaveCount(0)
  await expect(edges(page)).toHaveCount(1)
  await page.getByRole('button', { name: 'Redo' }).click()
  await expect(edges(page)).toHaveCount(2)
  await face(page, 'sort').click()
  await page.keyboard.press('Delete')
  await expect(edges(page)).toHaveCount(0)
  await page.keyboard.press('Control+z')
  await expect(edges(page)).toHaveCount(2)
})

test('join two tables on two columns', async ({ page }) => {
  await text(page, 'Region,Year,Sales\nNorth,2025,10\nNorth,2026,20\nEast,2026,5')
  await add(page, 'Join')
  await page.locator('.canvas .react-flow__pane').click({ position: { x: 60, y: 480 } })
  await text(page, 'Area,Year,Target\nNorth,2026,18\nWest,2026,9')
  await drag(page, node(page, 'textInput', 1).locator('[data-port=output]'), node(page, 'join').locator('[data-port=right]'))
  await face(page, 'join').click()
  await page.getByLabel('Left column').selectOption('Region')
  await page.getByLabel('Right column').selectOption('Area')
  await page.getByRole('button', { name: 'Match on another column' }).click()
  await page.getByLabel('Left column').nth(1).selectOption('Year')
  await expect(page.getByLabel('Right column').nth(1).locator('option:checked')).toHaveText('Year')
  await run(page)
  await expect(node(page, 'join')).toContainText('L: 2  J: 1  R: 1')
  await expect(page.locator('.grid')).toContainText('18')
})

test('upload a file, choose columns and see the types', async ({ page }) => {
  await add(page, 'File Input')
  await page.getByLabel('File to upload').setInputFiles({ name: 'my sales.csv', mimeType: 'text/csv', buffer: Buffer.from(CSV) })
  await expect(page.locator('.scan')).toContainText('4 rows, 4 columns')
  await add(page, 'Select')
  await page.getByLabel('Keep Price').uncheck()
  await page.getByLabel('New name for Units').fill('Pieces')
  await run(page)
  await expect(page.locator('.grid')).toContainText('Pieces')
  await expect(page.locator('.grid')).not.toContainText('Price')
})

test('a failing tool says why and later tools are skipped', async ({ page }) => {
  await text(page)
  await add(page, 'Sort')
  await add(page, 'Browse')
  await face(page, 'sort').click()
  await page.getByLabel('Column', { exact: true }).selectOption('Units')
  await face(page, 'textInput').click()
  await page.getByLabel('Data', { exact: true }).fill('Region,Pieces\nNorth,1')
  await run(page)
  await expect(page.locator('.toast.error')).toContainText('Units')
  await page.getByRole('button', { name: 'Show', exact: true }).click()
  await expect(page.locator('.inspector .notice.error')).toContainText('Units')
  await expect(node(page, 'browse')).toHaveClass(/skipped/)
})

test('containers: group, fold, run, switch off and ungroup', async ({ page }) => {
  await text(page)
  await add(page, 'Sort')
  await page.getByLabel('Column', { exact: true }).selectOption('Units')
  await add(page, 'Browse')
  await face(page, 'sort').click()
  await page.keyboard.press('Control+g')
  await expect(page.locator('.container-node')).toContainText('1 tool')
  await page.getByRole('button', { name: 'Fold', exact: true }).click()
  await expect(node(page, 'sort')).toBeHidden()
  await expect(edges(page)).toHaveCount(2)
  await run(page)
  await expect(node(page, 'browse')).toHaveClass(/success/)
  await page.getByRole('button', { name: 'Unfold' }).click()
  await page.getByRole('button', { name: /^Switch off/ }).click()
  await run(page)
  await expect(node(page, 'sort')).toHaveClass(/skipped/)
  await page.getByRole('button', { name: /^Remove the container/ }).first().click()
  await expect(page.locator('.container-node')).toHaveCount(0)
  await run(page)
  await expect(node(page, 'browse')).toContainText('4 rows')
})

test('copy, paste, tabs and closing with unsaved work', async ({ page }) => {
  await text(page)
  await add(page, 'Unique')
  await page.keyboard.press('Control+a')
  await page.keyboard.press('Control+c')
  await page.getByRole('button', { name: 'New tab' }).click()
  await expect(page.locator('.tool-node')).toHaveCount(0)
  await page.keyboard.press('Control+v')
  await expect(page.locator('.tool-node')).toHaveCount(2)
  await expect(edges(page)).toHaveCount(1)
  await run(page)
  await expect(node(page, 'unique')).toContainText('U: 4')
  await page.locator('.tab.active').getByRole('button', { name: /^Close/ }).click()
  await page.getByRole('button', { name: 'Close without saving' }).click()
  await expect(page.locator('.tab')).toHaveCount(1)
  await expect(node(page, 'unique')).not.toHaveClass(/success/)
})

test('work and results survive a reload', async ({ page }) => {
  await text(page)
  await run(page)
  await expect(node(page, 'textInput')).toContainText('4 rows')
  await page.waitForTimeout(700)
  page.on('dialog', (d) => d.accept())
  await page.reload()
  await expect(node(page, 'textInput')).toContainText('4 rows')
})

test('save to Loomflow, open again, run in the background and schedule', async ({ page }) => {
  const name = `Nightly ${Date.now()}`
  await text(page)
  await page.keyboard.press('Control+s')
  await page.locator('.modal input').fill(name)
  await page.locator('.modal').getByRole('button', { name: 'Save' }).click()
  await expect(page.locator('.toast.success')).toContainText(name)
  await expect(page.locator('.unsaved')).toHaveCount(0)
  await page.getByRole('button', { name: 'Schedules' }).click()
  await page.getByRole('button', { name: 'Run it once now' }).or(page.locator('.schedule-actions .button').first()).first().click()
  await expect(page.locator('.run-row').first()).toContainText('Success', { timeout: 15_000 })
  await page.locator('.schedule-form select').nth(1).selectOption('Week')
  await page.locator('.schedule-actions .primary').click()
  await expect(page.locator('.modal')).toContainText('Every Mon, Tue, Wed, Thu, Fri at 09:00')
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: /^Close Nightly/ }).click()
  await page.keyboard.press('Control+o')
  await page.locator('.modal').getByRole('button', { name: `Open ${name}` }).or(page.locator('.modal .file-list button', { hasText: name })).first().click()
  await expect(node(page, 'textInput')).toBeVisible()
})

test('save to a file and open it again', async ({ page }) => {
  await add(page, 'DB-In')
  await page.locator('.inspector input[type=password]').fill('secret-word')
  const save = async (choice) => {
    await page.getByRole('button', { name: 'Open, save and export' }).click()
    await page.getByRole('menuitem', { name: 'Save to a file' }).click()
    const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: choice }).click()])
    return download.path()
  }
  const path = await save('Save without them')
  expect(readFileSync(path, 'utf8')).not.toContain('secret-word')
  await page.locator('input[type=file][accept*=json]').first().setInputFiles({ name: 'Copy.json', mimeType: 'application/json', buffer: readFileSync(path) })
  await expect(page.locator('.tab.active')).toContainText('Copy')
  await expect(node(page, 'databaseInput')).toBeVisible()
  await page.locator('input[type=file][accept*=json]').first().setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{oops') })
  await expect(page.locator('.toast.error')).toContainText('not a workflow file')
})

test('stop a long run', async ({ page }) => {
  await add(page, 'Python Code')
  await page.locator('.cm-content').click()
  await page.keyboard.press('Control+a')
  await page.keyboard.type('import time\ntime.sleep(60)\ndf_out = pl.DataFrame({"a": [1]})')
  await page.keyboard.press('Control+Enter')
  await expect(node(page, 'python_code')).toHaveClass(/running/)
  await page.locator('button.run.stop').click()
  await expect(page.locator('button.run')).toHaveText('Run')
})

test('a cached tool is reused until something before it changes', async ({ page }) => {
  await text(page)
  await add(page, 'Browse')
  await run(page)
  await face(page, 'textInput').click()
  await page.getByRole('button', { name: /^Keep this tool/ }).click()
  await expect(node(page, 'textInput')).toHaveClass(/cached/)
  await expect(page.locator('button.run')).toHaveText('Run')
  await run(page)
  await page.getByRole('tab', { name: 'Log' }).click()
  await expect(page.locator('.log')).toContainText('reused from cache')
  await page.getByLabel('Data', { exact: true }).fill('a\n1')
  await run(page)
  await expect(node(page, 'browse')).toContainText('1 row')
})

test('themes, layouts and the other panels open', async ({ page }) => {
  await text(page)
  await add(page, 'Sort')
  await page.getByRole('button', { name: 'Dark theme' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.getByRole('button', { name: 'Appearance' }).click()
  await page.getByRole('button', { name: 'Top to bottom' }).click()
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'Arrange the workflow neatly' }).click()
  await page.waitForTimeout(500)
  const [a, b] = [await node(page, 'textInput').boundingBox(), await node(page, 'sort').boundingBox()]
  expect(b.y).toBeGreaterThan(a.y + 50)
  await page.getByRole('button', { name: 'Google account for Sheets' }).click()
  await expect(page.locator('.modal')).toContainText('key file')
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'AI assistant' }).click()
  await page.getByLabel('Ask a question').fill('Hello')
  await page.keyboard.press('Enter')
  await expect(page.locator('.message.error')).toContainText('key')
})

for (const name of ['Sales report', 'Clean a contact list', 'Predict exam scores', 'Forecast monthly sales', 'Did the new page work?', 'Match misspelt names']) {
  test(`example: ${name}`, async ({ page }) => {
    await page.locator('.examples button', { hasText: name }).click()
    await expect(page.locator('button.run.stop')).toBeVisible()
    await expect(page.locator('.toast.success')).toContainText('Finished', { timeout: 25_000 })
    await expect(page.locator('.tool-node.error, .tool-node.skipped')).toHaveCount(0)
    const chart = page.locator('.tool-node[data-tool=visualization] .tool-face').first()
    if (await chart.count()) {
      await chart.click()
      await expect(page.frameLocator('.report iframe').locator('.main-svg').first()).toBeVisible()
    }
  })
}

test('every tool opens its settings', async ({ page, request }) => {
  test.setTimeout(90_000)
  const { tools } = await (await request.get('/api/tools')).json()
  await text(page)
  await run(page)
  for (const tool of tools) {
    await face(page, 'textInput').click()
    await tile(page, tool.name.replace(/[/().]/g, '\\$&')).click()
    await expect(page.locator('.inspector-head small')).toContainText(tool.name)
    expect(await page.locator('.inspector').evaluate((e) => e.scrollWidth > e.clientWidth + 1), `${tool.id} is too wide`).toBe(false)
    await page.locator('.inspector-head').getByRole('button', { name: 'Delete' }).click()
  }
})
