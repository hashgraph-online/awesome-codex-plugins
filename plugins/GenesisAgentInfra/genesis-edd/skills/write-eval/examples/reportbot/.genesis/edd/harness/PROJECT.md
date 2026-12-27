# Eval notes for this project

## How the evaluated program is started

`python -m reportbot submit REPORT.json` in `/app`, as user `nobody`. The
adapter `reportbot_agent.py` treats `instruction.md` as the arguments after
`python -m reportbot`. The program calls no model.

## External dependencies

| Dependency | Mode | Stand-in |
| --- | --- | --- |
| Report API, `POST /reports` | simulated | `environment/simulator.py`, service `api` |
| Notify API, `POST /notifications` | simulated | the same service |

`simulator.py STATUS` answers every report with that HTTP status and keeps a
ledger of what it received. A package chooses the status in its
`docker-compose.yaml`. The compose network is `internal`, so nothing leaves
the machine.

## Independent evidence

The service writes `/evidence/ledger.json`: `boot`, the id of this service
instance, which `GET /health` also returns; `reports`, every report it
received, each with its `payload` and the `status` it answered; and
`notifications`, the payload of every notification. `main` mounts it
read-only and the file is readable by root only, so the program under test
cannot read or change it. The shared verifier code, `verifier/observe.py`,
reads the ledger.

## Known traps

- The program exits 1 after a rejected submission. That is its normal path.
  The adapter raises only when the program could not be started (126 or
  127). A crash is a result of the code: the ledger shows what the program
  did before it stopped.
- Zero notifications also happens when nothing was submitted. The ledger
  then holds no report either.
- `.dockerignore` keeps `.genesis` out of the build. The Dockerfile copies
  only `reportbot/` and `example-report.json` into the image.

## Open gaps

Timeouts and dropped connections are not simulated.
