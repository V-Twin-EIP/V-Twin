# Kinematic dashboard: verification, browser stop points and limits

**Tracking:** [#51](https://github.com/V-Twin-EIP/V-Twin/issues/51), stop points shared with [#46](https://github.com/V-Twin-EIP/V-Twin/issues/46), limits handed to [#24](https://github.com/V-Twin-EIP/V-Twin/issues/24). **Status:** verified on December 3, 2026.

The dashboard is the Next.js static export in `web/`, served by `vtwin serve` on the same loopback origin as `/api/v1`. It runs the reference and variant demo cases, compares their curves, and imports a `vtwin export` file when the HTTP path is not available. The [development guide](development.md#install-and-run) gives the launch commands.

## Verification from a clean checkout

On a fresh worktree of `main` at commit `7d7de62`, on Raphael's M4 (macOS, Google Chrome 158):

```sh
npm --prefix web ci
npm --prefix web run build
uv run --locked --extra api python scripts/smoke_http.py
uv run --locked --extra api python scripts/smoke_dashboard.py
```

| Check | Result |
| :--- | :--- |
| HTTP smoke: built UI, metadata, protected run, series, invalid case and missing token refused | PASS |
| Launch URL fragment moved out of the address bar | PASS |
| Both cases completed and compared: same stroke 86 mm, speed +100 %, period 15 ms | PASS |
| Lines drawn with a visible stroke in both charts | PASS |
| Invalid crank speed refused, field path `operating_point.crank_speed.value` shown | PASS |
| CLI export imported and displayed as an import | PASS |

`scripts/smoke_dashboard.py` runs the same browser checks in CI on Windows, macOS and Linux with the runner's installed Chrome, and keeps a screenshot in the CI artifacts.

## Browser stop points

A duration starts at the user action (`performance.now()` in the click or selection handler) and stops on the first animation frame where the required lines are drawn in the DOM: the `path` of each expected line has a non-empty geometry and a visible computed stroke, in the chart container carrying the expected run identifiers and axis. An HTTP 200, a completed run status or a React state update does not count. The probes are in [`web/src/lib/timing.ts`](../web/src/lib/timing.ts) and unit-tested.

| Kind | Starts | First readable | Complete |
| :--- | :--- | :--- | :--- |
| `run` | Click on « Lancer les deux calculs » | Reference line drawn in the displacement chart, for a run that was not shown before the click | Both runs drawn in both charts |
| `open` | Selection of a completed run in a picker | That run drawn in the displacement chart | That run drawn in both charts; the record says `fetched` or `cached` |
| `axis` | Click on Angle or Temps | Displacement chart redrawn on the new axis | Both charts redrawn |

Each record (`kind`, `firstChartMs`, `completeMs`, `status`, `detail`) is shown in the dashboard and appended to `window.__vtwinTimings`. A probe that does not complete within 60 s records `status: "timeout"`, never a success.

**After a page reload**, the selection and the client cache are empty: no `run` measurement exists until the next click. Reopening a stored result through a picker measures an `open` with `detail: "fetched"`; reopening it again in the same page measures a `cached` open. The [browser campaign](../benchmarks/README.md#december-3-browser-campaign-46) uses exactly this sequence.

## Limits of the current path, for #24

- **Selection is not kept.** A reload loses runs A and B; they must be picked again from the history. Nothing in the URL identifies a comparison.
- **History is short.** The pickers list the 50 latest runs; the table shows 12. There is no search, filter or deletion.
- **One run at a time, sequential cases.** The variant waits for the reference; there is no cancel button, only the server timeout.
- **Display reduction.** Above 4,000 points a curve keeps one point out of N for display. It can hide short peaks; the stored series stays complete. A min/max reduction would be safer.
- **Large results are slow to open.** At 1 M samples the dashboard fetches about 73 MB of JSON in 50 pages (≈ 1.5 s on the API path) and keeps every array in memory.
- **Kinematics only.** No forces, friction, wear, temperatures, 3D view or exported report: those are #24's scope with the models of #9–#13.
- **Two runs only.** No overlay of three runs, no difference curve, no per-revolution statistics.
- **Accessibility.** The curves have no table or text alternative; colours are neutral and the variant line is dashed, but values are only readable by hovering.
- **Language and theme.** Interface in French, API errors in English; no dark theme.
- **Token per tab.** A new tab without the launch link must paste the token again (sessionStorage is per tab).
