import { afterEach, describe, expect, it } from 'vitest'

import { axisProbe, measureCharts, openProbe, runProbe, type TimingRecord } from './timing'

const D = 'M0,0L10,10L20,20L30,30L40,40'

function chart(quantity: string, axis: string, runs: { a?: string; b?: string }, drawn = true) {
  const lines = (['a', 'b'] as const)
    .filter((slot) => runs[slot])
    .map(
      (slot) =>
        `<g class="vtwin-line-${slot}"><path class="recharts-line-curve" d="${drawn ? D : ''}"></path></g>`,
    )
    .join('')
  const attrs = (['a', 'b'] as const)
    .filter((slot) => runs[slot])
    .map((slot) => `data-vtwin-run-${slot}="${runs[slot]}"`)
    .join(' ')
  return `<div data-vtwin-chart="${quantity}" data-vtwin-axis="${axis}" ${attrs}><svg>${lines}</svg></div>`
}

function render(html: string) {
  document.body.innerHTML = html
}

afterEach(() => {
  document.body.innerHTML = ''
  window.__vtwinTimings = []
})

describe('chart probes', () => {
  it('ignore the runs shown before a launch', () => {
    const probe = runProbe({ a: 'old-a', b: 'old-b' })
    render(chart('displacement', 'angle', { a: 'old-a', b: 'old-b' }))
    expect(probe()).toEqual({ first: false, complete: false })
    render(
      chart('displacement', 'angle', { a: 'new-a' }) + chart('velocity', 'angle', { a: 'new-a' }),
    )
    expect(probe()).toEqual({ first: true, complete: false })
    render(
      chart('displacement', 'angle', { a: 'new-a', b: 'new-b' }) +
        chart('velocity', 'angle', { a: 'new-a', b: 'new-b' }),
    )
    expect(probe()).toEqual({ first: true, complete: true })
  })

  it('reject a line without a visible stroke', () => {
    render(chart('displacement', 'angle', { a: 'x' }) + chart('velocity', 'angle', { a: 'x' }))
    for (const path of document.querySelectorAll('path')) path.setAttribute('style', 'stroke: none')
    expect(openProbe('a', 'x')()).toEqual({ first: false, complete: false })
  })

  it('require a drawn line, not only the container', () => {
    render(
      chart('displacement', 'angle', { a: 'x' }, false) + chart('velocity', 'angle', { a: 'x' }),
    )
    expect(openProbe('a', 'x')()).toEqual({ first: false, complete: false })
  })

  it('wait for the requested axis on both charts', () => {
    render(chart('displacement', 'time', { a: 'x' }) + chart('velocity', 'angle', { a: 'x' }))
    expect(axisProbe('time')()).toEqual({ first: true, complete: false })
  })
})

describe('measureCharts', () => {
  function fakeWindow() {
    let now = 0
    const frames: FrameRequestCallback[] = []
    const win = {
      performance: { now: () => now },
      requestAnimationFrame: (callback: FrameRequestCallback) => frames.push(callback),
      cancelAnimationFrame: () => undefined,
    } as unknown as Window
    const step = (ms: number) => {
      now += ms
      frames.shift()?.(now)
    }
    return { win, step }
  }

  it('records first and complete times from the user action', () => {
    const { win, step } = fakeWindow()
    const states = [
      { first: false, complete: false },
      { first: true, complete: false },
      { first: true, complete: true },
    ]
    const done: TimingRecord[] = []
    measureCharts(
      'run',
      0,
      () => states.shift()!,
      (record) => done.push(record),
      '',
      1000,
      win,
    )
    step(100)
    step(50)
    step(25)
    expect(done).toHaveLength(1)
    expect(done[0]).toMatchObject({ kind: 'run', firstChartMs: 150, completeMs: 175, status: 'ok' })
    expect(win.__vtwinTimings).toHaveLength(1)
  })

  it('records a timeout instead of a fake success', () => {
    const { win, step } = fakeWindow()
    const done: TimingRecord[] = []
    measureCharts(
      'open',
      0,
      () => ({ first: false, complete: false }),
      (record) => done.push(record),
      '',
      100,
      win,
    )
    step(60)
    step(60)
    expect(done[0]).toMatchObject({ status: 'timeout', completeMs: null })
  })
})
