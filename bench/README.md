# The Latveria benchmark

Tasks that measure Latveria as a tool: each has an issue, a seed repository,
visible tests and **hidden** tests the agents never see.

## Layout

```text
bench/tasks/<id>/
├── task.md              the issue agents receive
├── seed/                the starting repository (committed as main)
├── hidden/test_hidden.py  the exam: copied in only by `bench.py score`
└── meta.json            title, difficulty, minutes, summary
```

## Workflow

1. List the tasks: `python latveria/bin/bench.py list`
2. Prepare a sandbox repository and a Latveria job:
   `python latveria/bin/bench.py prepare 01-median`
   (default root: `.latveria/bench/01-median`; it copies the engine, the seed
   and a config, initializes git and creates a dry-run job).
3. Run the pipeline in that repository (the `/latveria` plugin, or the engine
   with the Doombots).
4. Score the result:
   `python latveria/bin/bench.py score 01-median <dir> --label muse-ember-1.1 --cost 0.16 --record bench/results.jsonl`
5. Report:
   `python latveria/bin/bench.py report bench/results.jsonl --html bench/report.html`

## Rules

- `bench/tasks/*` is a protected path: a job branch cannot change the tasks or
  their hidden tests. They are still readable from the main checkout, so a
  truly hidden exam needs a separate hidden root (ADR-0011, open).
- Never copy `hidden/` into a candidate directory by hand; `score` does it in a
  throwaway copy.
- One result per (task, attempt). Repeat tasks to measure noise.
- The pass rate over tasks is the tool's level; a single task is an anecdote.
- Record the model and the cost in the label/`--cost`, so results stay comparable.
