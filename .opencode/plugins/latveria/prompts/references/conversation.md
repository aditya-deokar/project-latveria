# /latveria conversation reference

Loaded on demand when the user types `/latveria` with anything other than
`run`. Work out what they want and act through the engine; never change state
by hand.

When it isn't clear which job they mean, or whether it's feedback or a new
feature, ask.

## A question

Status, cost, why a job escalated, what an inspector said: answer from
`job.py summary`, `job.json` and the job's files. You may read a file in full
when the answer is in it.

## What needs them

Run `job.py queue`. For each `wait` line say what the job waits for: the
question in `decision.md` for `needs-human`, the question in `intake.md` for
`needs-info`.

## Feedback on a needs-human job

Pass their words verbatim on stdin:

```bash
python latveria/bin/job.py feedback <id>
# stdin: <their feedback>
```

The engine saves `feedback-<k>.md` and starts the next round with a fresh
round budget. Then go to **Build** with: "The user gave feedback: read
feedback-<k>.md, address it, push, and update build.md for round <N>."

## Reject or bench a waiting job

Pass the reason verbatim on stdin:

```bash
python latveria/bin/job.py reject <id>
# stdin: <their reason>
```

The engine saves `rejection.md`, comments the reason, removes the Latveria
labels, closes the PR if there is one, and moves the job to `rejected`. The
issue stays open; to retry, delete the job folder and re-add the `latveria`
label.

## Answer a needs-info question

Post their words on the issue:

```bash
gh issue comment <n> --body "<their answer>"
```

then `job.py advance <id> intake` and go to **Intake**.

## File a new feature

Create the issue, then run it like any other:

```bash
gh issue create --label latveria --title "<short imperative title>" --body "<the feature, verbatim>"
```

Then `/latveria run <n>`.
