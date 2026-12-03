// Browser smoke test of the dashboard (#51) against a running `vtwin serve`:
// two cases and their comparison, an invalid input refused with its field path,
// and the CLI-export import fallback. Prints one JSON line; exit code 1 on failure.
//
// Usage: node web/scripts/dashboard-smoke.mjs --url <launch url> --export <vtwin export file>
//        [--screenshot <png>] [--headed]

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

const timeout = 60_000
const browser = await chromium.launch({ channel: 'chrome', headless: !args.headed })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
const errors = []
page.on('pageerror', (error) => errors.push(String(error)))
const checks = {}
const text = () => page.evaluate(() => document.body.innerText)

try {
  await page.goto(String(args.url))
  const launch = page.getByRole('button', { name: 'Lancer les deux calculs' })
  await page.waitForFunction(
    () =>
      [...document.querySelectorAll('button')].some(
        (button) => button.textContent?.includes('Lancer') && !button.disabled,
      ),
    undefined,
    { timeout },
  )
  checks.token_from_fragment = !(await page.evaluate(() => location.hash.includes('session=')))

  await launch.click()
  await page.getByText(/Entrées différentes : régime 2\s?000 → 4\s?000/).waitFor({ timeout })
  const body = await text()
  checks.two_cases_completed = (body.match(/Terminé/g) ?? []).length >= 2
  checks.same_stroke = body.includes('Run B : 86,00 mm')
  checks.double_speed = body.includes('(+100 %)')
  checks.half_period = body.includes('Run B : 15,0 ms')
  // Four lines with a geometry and a visible stroke (an unresolved colour
  // variable leaves the path in the DOM with stroke: none).
  checks.charts_drawn = await page.evaluate(
    () =>
      [...document.querySelectorAll('path.recharts-line-curve')].filter(
        (path) =>
          (path.getAttribute('d') ?? '').length > 20 && getComputedStyle(path).stroke !== 'none',
      ).length >= 4,
  )
  if (args.screenshot) await page.screenshot({ path: String(args.screenshot) })

  const variant = page.getByLabel('Régime').nth(1)
  await variant.fill('50000')
  await launch.click()
  await page.getByText('Case document is invalid.').waitFor({ timeout })
  checks.invalid_input_refused = (await text()).includes('operating_point.crank_speed.value')
  await variant.fill('4000')

  await page.locator('input[type="file"]').setInputFiles(String(args.export))
  await page.waitForFunction(() => document.body.innerText.includes('· import'), undefined, {
    timeout,
  })
  checks.cli_import_displayed = true
} catch (error) {
  errors.push(String(error))
}
await browser.close()

const passed = errors.length === 0 && Object.values(checks).every(Boolean)
process.stdout.write(JSON.stringify({ passed, checks, errors }) + '\n')
process.exit(passed ? 0 : 1)
