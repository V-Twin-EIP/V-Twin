// Drive the real dashboard in an installed Chrome and record the browser stop
// points of #46 (window.__vtwinTimings, see src/lib/timing.ts). Started by
// scripts/benchmark_browser.py, which owns the server, the memory collector and
// the report. Prints one JSON document on stdout.
//
// Usage: node web/scripts/browser-bench.mjs --url <launch url> --profile <dir>
//        [--warmups 3] [--attempts 30] [--headed]

import { chromium } from 'playwright-core'

const args = {}
for (let index = 2; index < process.argv.length; index++) {
  const key = process.argv[index].replace(/^--/, '')
  const value = process.argv[index + 1]
  if (value === undefined || value.startsWith('--')) args[key] = true
  else {
    args[key] = value
    index++
  }
}
const warmups = Number(args.warmups ?? 3)
const attempts = Number(args.attempts ?? 30)
const timeout = 120_000

const context = await chromium.launchPersistentContext(String(args.profile), {
  channel: 'chrome',
  headless: !args.headed,
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 1,
})
const page = context.pages()[0] ?? (await context.newPage())
const failures = []
page.on('pageerror', (error) => failures.push({ phase: 'page', error: String(error) }))

async function timingsCount() {
  return page.evaluate(() => (window.__vtwinTimings ?? []).length)
}

async function nextTiming(before, kind) {
  await page.waitForFunction(
    ([count, expected]) => {
      const all = window.__vtwinTimings ?? []
      return all.length > count && all[all.length - 1].kind === expected
    },
    [before, kind],
    { timeout },
  )
  return page.evaluate(() => window.__vtwinTimings.at(-1))
}

async function openDashboard(reload = false) {
  if (reload) await page.reload()
  else await page.goto(String(args.url))
  const launch = page.getByRole('button', { name: 'Lancer les deux calculs' })
  await launch.waitFor({ timeout })
  await page.waitForFunction(
    () =>
      [...document.querySelectorAll('button')].some(
        (button) => button.textContent?.includes('Lancer') && !button.disabled,
      ),
    undefined,
    { timeout },
  )
  return launch
}

async function runOnce(launch, index, warmup) {
  const before = await timingsCount()
  const wallStart = Date.now()
  await launch.click()
  try {
    const record = await nextTiming(before, 'run')
    await page.waitForFunction(
      () => document.body.innerText.includes('Entrées différentes'),
      undefined,
      { timeout },
    )
    const text = await page.evaluate(() => document.body.innerText)
    const correct =
      text.includes('86,00 mm') && text.includes('(+100 %)') && text.includes('15,0 ms')
    return { index, warmup, wallStart, wallEnd: Date.now(), record, correct }
  } catch (error) {
    failures.push({ phase: 'run', index, error: String(error) })
    return { index, warmup, wallStart, wallEnd: Date.now(), record: null, correct: false }
  }
}

async function completedRunIds() {
  return page.evaluate(async () => {
    const token = sessionStorage.getItem('vtwin.session')
    const response = await fetch('/api/v1/runs?limit=50', {
      headers: { 'X-VTwin-Session': token ?? '' },
    })
    const body = await response.json()
    return body.runs.filter((run) => run.state === 'completed').map((run) => run.run_id)
  })
}

async function openOnce(runId, index, expected) {
  const before = await timingsCount()
  const wallStart = Date.now()
  try {
    await page.getByRole('combobox').first().click()
    await page.getByRole('option', { name: new RegExp(runId.slice(-8)) }).click()
    const record = await nextTiming(before, 'open')
    return { index, runId, expected, wallStart, wallEnd: Date.now(), record }
  } catch (error) {
    failures.push({ phase: 'open', index, runId, error: String(error) })
    await page.keyboard.press('Escape').catch(() => undefined)
    return { index, runId, expected, wallStart, wallEnd: Date.now(), record: null }
  }
}

async function axisOnce(index) {
  const target = index % 2 === 0 ? 'Temps' : 'Angle'
  const before = await timingsCount()
  const wallStart = Date.now()
  try {
    await page.getByRole('button', { name: target, exact: true }).click()
    const record = await nextTiming(before, 'axis')
    return { index, target, wallStart, wallEnd: Date.now(), record }
  } catch (error) {
    failures.push({ phase: 'axis', index, error: String(error) })
    return { index, target, wallStart, wallEnd: Date.now(), record: null }
  }
}

const launch = await openDashboard()
const runs = []
for (let index = 0; index < warmups + attempts; index++)
  runs.push(await runOnce(launch, index, index < warmups))

// Reload: an empty client cache, then open stored results that must be fetched,
// then the same results again from the client cache.
await openDashboard(true)
const ids = (await completedRunIds()).slice(0, attempts)
const opens = []
for (const [index, runId] of ids.entries()) opens.push(await openOnce(runId, index, 'fetched'))
for (const [index, runId] of ids.entries()) opens.push(await openOnce(runId, index, 'cached'))

const axes = []
for (let index = 0; index < attempts; index++) axes.push(await axisOnce(index))

const result = {
  browser: { name: 'Google Chrome', version: context.browser()?.version() ?? null },
  userAgent: await page.evaluate(() => navigator.userAgent),
  headless: !args.headed,
  viewport: { width: 1440, height: 900, deviceScaleFactor: 1 },
  warmups,
  attempts,
  runs,
  opens,
  axes,
  failures,
}
await context.close()
process.stdout.write(JSON.stringify(result) + '\n')
