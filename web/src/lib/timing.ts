/**
 * Browser-side stop points for #46: a chart counts as readable only once its
 * line is actually drawn in the DOM for the expected run and axis, not when an
 * HTTP response or a state update arrives.
 *
 * Every measurement is appended to `window.__vtwinTimings`, which the browser
 * bench reads. Durations use `performance.now()` in the page's time origin.
 */

export type TimingKind = 'run' | 'open' | 'axis'

export interface TimingRecord {
  kind: TimingKind
  startedAt: string
  /** First required chart drawn (displacement), in ms since the user action. */
  firstChartMs: number | null
  /** Every required line drawn in both charts. */
  completeMs: number | null
  status: 'ok' | 'timeout'
  detail: string
}

export interface ProbeState {
  first: boolean
  complete: boolean
}

declare global {
  interface Window {
    __vtwinTimings?: TimingRecord[]
  }
}

const MIN_PATH_LENGTH = 20

/**
 * A line is readable when its path has a geometry AND a visible stroke: an
 * unresolved colour variable leaves a path in the DOM with `stroke: none`.
 */
function lineDrawn(chart: Element, slot: 'a' | 'b'): boolean {
  const path = chart.querySelector(`.vtwin-line-${slot} path.recharts-line-curve`)
  if (!path || (path.getAttribute('d')?.length ?? 0) <= MIN_PATH_LENGTH) return false
  const stroke = getComputedStyle(path).stroke
  return stroke !== 'none' && !/rgba\(0, 0, 0, 0\)|transparent/.test(stroke)
}

function charts(root: ParentNode): { displacement: Element | null; velocity: Element | null } {
  return {
    displacement: root.querySelector('[data-vtwin-chart="displacement"]'),
    velocity: root.querySelector('[data-vtwin-chart="velocity"]'),
  }
}

/** A run was launched: wait for new runs (not the ones shown before the click). */
export function runProbe(
  before: { a: string | null; b: string | null },
  root: ParentNode = document,
): () => ProbeState {
  return () => {
    const { displacement, velocity } = charts(root)
    const fresh = (chart: Element | null, slot: 'a' | 'b') => {
      const id = chart?.getAttribute(`data-vtwin-run-${slot}`)
      return Boolean(chart && id && id !== before[slot] && lineDrawn(chart, slot))
    }
    return {
      first: fresh(displacement, 'a'),
      complete:
        fresh(displacement, 'a') &&
        fresh(velocity, 'a') &&
        fresh(displacement, 'b') &&
        fresh(velocity, 'b'),
    }
  }
}

/** A stored run was opened in one slot. */
export function openProbe(slot: 'a' | 'b', runId: string, root: ParentNode = document) {
  return (): ProbeState => {
    const { displacement, velocity } = charts(root)
    const shown = (chart: Element | null) =>
      Boolean(
        chart && chart.getAttribute(`data-vtwin-run-${slot}`) === runId && lineDrawn(chart, slot),
      )
    return { first: shown(displacement), complete: shown(displacement) && shown(velocity) }
  }
}

/** The curves were redrawn on another axis. */
export function axisProbe(axis: string, root: ParentNode = document) {
  return (): ProbeState => {
    const { displacement, velocity } = charts(root)
    const shown = (chart: Element | null) => {
      if (!chart || chart.getAttribute('data-vtwin-axis') !== axis) return false
      const slots = (['a', 'b'] as const).filter((slot) =>
        chart.getAttribute(`data-vtwin-run-${slot}`),
      )
      return slots.length > 0 && slots.every((slot) => lineDrawn(chart, slot))
    }
    return { first: shown(displacement), complete: shown(displacement) && shown(velocity) }
  }
}

/**
 * Poll the probe on every animation frame from the user action until every
 * required chart is drawn, or until the timeout. Returns a cancel function.
 */
export function measureCharts(
  kind: TimingKind,
  start: number,
  probe: () => ProbeState,
  onDone: (record: TimingRecord) => void,
  detail = '',
  timeoutMs = 60_000,
  win: Window = window,
): () => void {
  let first: number | null = null
  let frame = 0
  let cancelled = false
  const startedAt = new Date().toISOString()
  const finish = (record: TimingRecord) => {
    win.__vtwinTimings = [...(win.__vtwinTimings ?? []), record]
    onDone(record)
  }
  const tick = () => {
    if (cancelled) return
    const now = win.performance.now()
    const state = probe()
    if (state.first && first === null) first = now - start
    if (state.complete) {
      finish({
        kind,
        startedAt,
        firstChartMs: first ?? now - start,
        completeMs: now - start,
        status: 'ok',
        detail,
      })
      return
    }
    if (now - start > timeoutMs) {
      finish({
        kind,
        startedAt,
        firstChartMs: first,
        completeMs: null,
        status: 'timeout',
        detail,
      })
      return
    }
    frame = win.requestAnimationFrame(tick)
  }
  frame = win.requestAnimationFrame(tick)
  return () => {
    cancelled = true
    win.cancelAnimationFrame(frame)
  }
}
