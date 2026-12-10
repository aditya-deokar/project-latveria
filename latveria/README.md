# Latveria runtime engine

The deterministic core of Project Latveria. Everything in this directory is
invoked by the `/latveria` orchestrator or by the agent pipeline; no agent
writes state here directly.

```text
latveria/
├── config.json     runtime configuration (labels, routing, concurrency, ...)
├── checks.sh       this repository's checks; the gate runs it
├── dashboard.html  Command Board (reads job state over HTTP)
└── bin/
    ├── job.py      state machine; the only writer of job.json
    ├── gate.py     deterministic quality gate
    └── route.py    risk & surface router
```

Design contract: see `DESIGN.md` §4–§5. Implementation: Phase 05 of
`plan/phase-05-runtime-dashboard.md`.
