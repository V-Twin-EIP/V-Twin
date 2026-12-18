# Technology watch (O1 · `track:tech-watch`)

Evidence index for the technology-watch objective. Journal tracked in [#29](https://github.com/V-Twin-EIP/V-Twin/issues/29).
Rule: an entry is added only if it feeds a study, POC, benchmark or decision.

> Status: work in progress, last updated 2026-10-23.

**Cadence:** 15 min at the end of the weekly team meeting. Each week one person adds 1 to 3 lines to the journal before the meeting
**Follow-up period:** 26/10/2026 → <to be confirmed>.

## 1. Starting point

| Technology | Team level | Status |
| :--- | :--- | :--- |
| Python, NumPy, SciPy | <mastered> | not new |
| React / TypeScript | Team experience | Existing skills; Next.js selected for the UI on October 26. Framework-specific learning remains to assess. |
| uv, GitHub Actions CI | <mastered> | not new |
| MQTT | <never used> | **new exploration** (POC + study #31) |
| InfluxDB| <never used> | **new exploration** (study #32, benchmark #43) |
| OBD-II / CAN acquisition | <never used> | **new exploration** (study #30, POC) |

Technology that will be integrated into the product (#44): **<to be decided: e.g. MQTT or the chosen DB>**.
It counts as new exploration because no team member had used MQTT before this project.

## 2. Sources followed

| Source | Type | Link | Why credible |
| :--- | :--- | :--- | :--- |
| <MQTT / Mosquitto official docs> | Official docs | https://mqtt.org/ | Reference spec |
| <InfluxDB / TimescaleDB docs and GitHub issues> | Docs + GitHub | https://docs.influxdata.com/ | Maintainers answer |
Screenshots of RSS feeds, newsletters and bookmarks: `docs/technology-watch/assets/`.

## 3. Journal

| Date | Source | Question | Result or limit | Decision | Linked to |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-10-26 | Mentoring meeting notes (26/10) + [study #33](../research/etudes-comparaison/04_prediction_usure_moteur_pinn_vs_ml.md) | Should a PINN (neural network constrained by physical laws) be studied for the wear model? | Discussed at the meeting; flav: it should be studied as part of the technology watch. Limits: the mentor does not know the method and is unsure the team can obtain large datasets. Nothing tested yet. | Study the PINN under the watch: issue #54 opened 2026-11-08 (Slakkos, Adam; note due 2026-11-13). Next proof: a minimal reproducible trial on one ring/liner observable, and the data needed to run it. | #33, #54 |
| 2026-10-26 | Mentoring meeting notes (26/10) | Are the KPI targets (60 s per calculation, under 1 s to explore a result) ready to be fixed? | flav: a bit early to give targets. The performance of the nominal case and of the 8 GB machine still has to be measured. | Targets deferred: no numeric target until a baseline is measured. | #39, #42, #43 |
| 2026-11-12 | Raissi 2019, Almqvist 2021, Guan 2025, Mills 2015 ([PINN note](pinn-segment-chemise.md)) | Can a PINN predict the top ring's minimum oil-film thickness, and with which data? | No PINN study specific to the ring–liner contact found. Physics enters the loss as a penalty, not a guarantee; ring profile and cavitation are known difficulties. Measured films of 2–3 µm exist for another single-cylinder engine (ultrasound). Hydra ring parameters and a measured reference are missing. | PINN kept as a deferred candidate (ADR 0004). Next proof: 1D Reynolds trial, two oils, PINN versus finite differences on accuracy and cost. | #33, #54, #4 |
| 2026-11-13 | Mentoring meeting (13/11), Slakkos's notes | Is a POC on synthetic data enough before the benchmark? Would a "demo" integration of MQTT count for #44? | Expected feedback: real data rather than only synthetic data. Integrating a technology without a product need is "very artificial". The watch becomes interesting if it also looks at how engines are tested (test methods and benches, including other sectors such as small marine engines). Notes taken during the meeting, to be completed by the team. | Next transport step benchmarks MQTT against HTTP before any adoption; #44 waits for a real product need; a watch track on engine test methods is to be opened. | #34, #35, #42, #44 |
| 2026-12-04 | [Transport benchmark](../../benchmarks/transport/README.md), raw results in [`benchmarks/reports`](../../benchmarks/reports/transport-mqtt-http-2026-12-04.json) | On the same machine and load, does MQTT beat HTTP/REST? | No loss or duplicate on either path (500 Hz, 2000 Hz, receiver restart; 3 runs each). On local loopback HTTP is slightly faster (median 0.10 ms vs 0.15–0.18 ms at 2000 Hz) and uses 15–20 % less CPU. During an outage MQTT keeps messages in the broker; HTTP keeps them in the producer's memory. Limits: one machine, no network, synthetic data, no WebSocket/SSE. | MQTT is not adopted on performance grounds. It stays the candidate for the later twin; the next trials are a degraded network and several consumers. | #31, #35, #42 |
| 2026-12-18 | [Transport benchmark, two consumers](../../benchmarks/transport/README.md#essai-à-deux-consommateurs-18-décembre), raw results in [`benchmarks/reports`](../../benchmarks/reports/transport-two-consumers-2026-12-18.json) | When one stream feeds two consumers, what does each transport cost, and is the second consumer served as well as the first? | 500 Hz, 10 s, 3 runs each: both consumers got all 5000 messages, no loss or duplicate, on both paths. MQTT serves both consumers alike (the broker fans out); with HTTP the producer posts to each receiver in turn, so the second consumer's median latency is about twice the first's (0.46–0.64 ms vs 0.21–0.28 ms) and HTTP's CPU edge disappears (2.69–3.51 s vs 2.40–3.14 s, overlapping). MQTT p95/p99 spikes were noisier, on a machine that was not idle. | First measured argument for a broker: it keeps the producer independent of the number of consumers. It is an architecture argument, not a speed one. MQTT stays a candidate, not adopted; the degraded-network trial remains. | #35, #42 |

## 4. Work produced from the watch

| Item | Issue | Document / evidence | Status |
| :--- | :--- | :--- | :--- |
| Study: acquisition (OBD-II / CAN / sensors) | [#30](https://github.com/V-Twin-EIP/V-Twin/issues/30) | [01_telemetrie_obd2_vs_can.md](../research/etudes-comparaison/01_telemetrie_obd2_vs_can.md) | Done |
| Study: telemetry transport (MQTT / WebSocket / REST / SSE) | [#31](https://github.com/V-Twin-EIP/V-Twin/issues/31) | [02_protocoles_reseau_mqtt_vs_websocket.md](../research/etudes-comparaison/02_protocoles_reseau_mqtt_vs_websocket.md) | Done |
| Study: time-series storage (InfluxDB / TimescaleDB) | [#32](https://github.com/V-Twin-EIP/V-Twin/issues/32) | [03_stockage_series_temporelles_timescaledb_vs_influxdb.md](../research/etudes-comparaison/03_stockage_series_temporelles_timescaledb_vs_influxdb.md) | Done |
| Study: wear estimation (physical / ML / hybrid) | [#33](https://github.com/V-Twin-EIP/V-Twin/issues/33) | [04_prediction_usure_moteur_pinn_vs_ml.md](../research/etudes-comparaison/04_prediction_usure_moteur_pinn_vs_ml.md) | Done |
| PINN follow-up note: ring–liner film thickness | [#54](https://github.com/V-Twin-EIP/V-Twin/issues/54) | [pinn-segment-chemise.md](pinn-segment-chemise.md) | Done; trial not started |
| POC: acquisition | [#34](https://github.com/V-Twin-EIP/V-Twin/issues/34) | — | Not started |
| POC: MQTT telemetry | [#35](https://github.com/V-Twin-EIP/V-Twin/issues/35) | [poc/mqtt-telemetry](../../poc/mqtt-telemetry/README.md) | Done (synthetic data) |
| Benchmark: transport | [#42](https://github.com/V-Twin-EIP/V-Twin/issues/42) | [benchmarks/transport](../../benchmarks/transport/README.md) | MQTT vs HTTP done (local, synthetic), plus a two-consumer trial; degraded network still to run |
| Benchmark: storage | [#43](https://github.com/V-Twin-EIP/V-Twin/issues/43) | — | Not started |
| Integration of a new technology | [#44](https://github.com/V-Twin-EIP/V-Twin/issues/44) | — | Not started |
| Final synthesis | [#45](https://github.com/V-Twin-EIP/V-Twin/issues/45) | — | Not started |

## 5. Community interactions (target: 1 to 2, active)

| Date | Where | Precise question | Link / trace | Answer | What we learned / applied |
| :--- | :--- | :--- | :--- | :--- | :--- |
| | | | | | |

## 6. Team sharing notes

| Date | Presented | Decision or action |
| :--- | :--- | :--- |
| 2026-10-26 | Technical comparatives (database, language, data bus, ...) presented to the mentor; see studies #30–#33 | No objection recorded in the meeting notes. Actions recorded: be more synthetic; prepare the meeting better. |
| 2026-11-12 | Discussion on telemetry data acquisition (MQTT vs CAN) | MQTT selected as the primary telemetry communication approach for individual users. CAN remains a potential complementary acquisition method for manufacturers, depending on access to manufacturer-specific data. |

## 7. Decisions (adopted or rejected)

| Decision | Status | Why | Evidence (study / POC / benchmark / ADR) |
| :--- | :--- | :--- | :--- |
| Ingestion duale CAN / OBD-II | Direction for the later twin, not implemented | Team decision of 2026-11-12: individual users through OBD-II with MQTT transport; CAN as a complementary path for manufacturers, depending on access to their data. The sandbox V1 uses explicit parameters and needs no vehicle acquisition. Neural interpolation of missing signals is not selected. | [Study #30](../research/etudes-comparaison/01_telemetrie_obd2_vs_can.md), [ADR 0004](../architecture/adr/0004-study-review-and-v1-boundary.md), acquisition POC [#34](https://github.com/V-Twin-EIP/V-Twin/issues/34) not started |
| Transport hybride MQTT v5 + WebSocket | MQTT selected for twin telemetry (2026-11-12), POC done; not adopted after the first benchmark (2026-12-04); WebSocket not selected | MQTT v5 / QoS 1 with persistent sessions delivered every message in nominal, 500 Hz, 2000 Hz, consumer-outage and broker-restart runs; a broker crash lost messages until periodic broker autosave was enabled. The sandbox V1 keeps HTTP polling. WebSocket streaming waits for a measured need; The first MQTT vs HTTP benchmark (2026-12-04) found no performance advantage for MQTT on one machine; its case rests on outages and several consumers. The two-consumer trial (2026-12-18) gave the first measured argument: the broker keeps the producer independent of the number of consumers, while HTTP doubles the producer's work and delays the second consumer. Outages on a degraded network are still to be measured. | [Study #31](../research/etudes-comparaison/02_protocoles_reseau_mqtt_vs_websocket.md), [MQTT POC #35](../../poc/mqtt-telemetry/README.md), [benchmark #42](../../benchmarks/transport/README.md), [ADR 0004](../architecture/adr/0004-study-review-and-v1-boundary.md) |
| TimescaleDB pour séries temporelles | Candidate for the later twin, deferred | The sandbox V1 keeps local files and a catalogue. TimescaleDB stays the preferred candidate for telemetry history; adoption waits for benchmark #43 on V-Twin data. | [Study #32](../research/etudes-comparaison/03_stockage_series_temporelles_timescaledb_vs_influxdb.md), [ADR 0004](../architecture/adr/0004-study-review-and-v1-boundary.md) |
| Approche hybride PINN pour usure | Candidate, deferred (ADR 0004) | Study #33 claimed <20 ms inference and guaranteed physics; neither is sourced nor measured for V-Twin. The PINN note keeps a physical reference for V1 and defines a minimal comparison trial. | [Study #33](../research/etudes-comparaison/04_prediction_usure_moteur_pinn_vs_ml.md), [PINN note #54](pinn-segment-chemise.md), [ADR 0004](../architecture/adr/0004-study-review-and-v1-boundary.md) |

## 8. Mentoring summary

Updated before each review (next: 2026-10-26).
- What the watch changed in decisions:
- New technologies explored and level reached:
- Community learnings:
- Questions for the mentor: