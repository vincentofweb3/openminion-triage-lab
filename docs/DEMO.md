# Demo script

A 3 minute demo for the hackathon submission. Every command is copy-paste ready, and every
number in the narration comes from a run that really happened in this environment
`[VERIFIED: local file reports/runs/ISS-101-20261129T163407Z.json]` and
`[VERIFIED: local file reports/diagnostics-live.json]`.

## The one command version

The whole sequence below is one command, so the recording is a single take:

```bash
uv run openminion-triage demo --issue ISS-101 --live \
  --config .openminion/agents-agentrouter.json --model gpt-6.2-sol --timeout 1800
```

It prints five numbered steps: the corpus, the model backed run, the receipt, the diagnostics
report and what we learned. It was rehearsed live in 59 seconds
`[VERIFIED: local file .openminion/logs/demo-rehearsal.log, kept out of git]`.

With no live config it falls back to the offline echo provider and says so on screen.

## Before the recording

The bridge and the config live outside git. Start them once, before the camera rolls:

```bash
cd /path/to/03-cortensor-openminion
uv sync --all-groups
uv run openminion-triage bridge --port 8765 --upstream https://agentrouter.org/v1
```

```bash
uv run python - <<'PY'
from openminion_triage.agent import write_provider_config

write_provider_config(
    ".openminion/agents-agentrouter.json",
    "openai",
    "gpt-6.2-sol",
    api_key_env="OPENAI_API_KEY",
    base_url="http://127.0.0.1:8765/v1",
    extra={"timeout_seconds": 300},
)
PY
```

The key stays in the environment. It is never written into the repository, the config or a
receipt.

If the provider is one that speaks chat completions, skip the bridge and point the config at
the provider directly with `openminion setup --provider <p> --model <m> --no-chat`.

## 0:00 - 0:25, the corpus and the one command

```bash
uv run openminion-triage list-issues
```

Say: five issues, one command per issue, every run writes a receipt.

## 0:25 - 1:40, a real model-backed run

```bash
uv run openminion-triage run --issue ISS-101 --live \
  --config .openminion/agents-agentrouter.json --model gpt-6.2-sol --timeout 1800
```

On screen:

```text
issue ISS-101
  mode     live
  provider openai / gpt-6.2-sol
  session   d1030213cba846f2bff3ae3c522b6cc9
  run id    169eae1536044d8f810f441222d250ca
  state     completed
  tools     ['read_issue', 'list_issues', 'issue_stats']
  stats     {'input_tokens': 13113, 'output_tokens': 3967, 'cache_read_tokens': 0,
             'llm_calls': 4, 'tool_calls': 1, 'tool_errors': 0, 'duration_ms': 50544}
## ISS-101 — high

- category: startup bug
- summary: The Python application cannot start without a config file because an unhandled
  FileNotFoundError aborts the process.
- next action: Handle FileNotFoundError when loading the config by creating a default config,
  and add a regression test that verifies startup succeeds when the file is absent.
- confidence: 0.98
- evidence:
  - ISS-101 reports that the process aborts instead of creating a default config.
  - The tracker records a 100% reproduction rate and 12 user reports.
  - Tracker labels: bug, startup, python.
  evidence
    - [partial] read_issue: The Python application cannot start without a config file ...
    - [none] unlinked: The tracker records a 100% reproduction rate and 12 user reports.
  receipt   reports/runs/ISS-101-20261129T163407Z.json
```

Say: the model called `read_issue` through the SDK registry, the answer validated against the
`TriageDecision` schema, and every claim in the decision is printed with the tool call that
produced it. Two claims are `unlinked`, and they are printed as `unlinked` instead of being
dropped.

## 1:40 - 2:20, the same run as evidence

```bash
uv run openminion-triage receipt --in reports/runs/ISS-101-20261129T163407Z.json --relink
```

Say: the receipt is the evidence. It holds the decision, the tool observations, the SDK facts
and the claim to tool links for that exact run. `--relink` recomputes the links with the current
linker, which also matches numbers and labels, and says so on screen; the recorded file does not
change. All four claims of this run now trace back to the `read_issue` call.

## 2:20 - 2:50, the diagnostics report

```bash
uv run openminion-triage report --in reports/diagnostics-live.json
```

On screen, the header:

```text
- provider: `openai`
- model: `gpt-6.2-sol`
- mode: `live`
- probes: 18 (16 exercised, 0 failed, 2 skipped)
- agent runs: 6
```

Say: eighteen building blocks, each with a status that was recorded, not claimed. Two are
skipped and the report says why. The offline report has one genuine failure, the echo provider
cannot satisfy the schema, and it stays failed.

## 2:50 - 3:00, what we learned

Open `docs/WHAT-WE-LEARNED.md` on screen and read the five headings.

Say: the most useful finding is not a crash, it is a contract. One optional field in a task
sidecar can silently turn a correct turn into a clarification, and the SDK reports that as a
clarification rather than as a contract violation.

## 3:00 - 3:30, the upstream report and the fix pull request

Open the issue in the browser, on the report and on the maintainer's reply, then on the pull
request.

```text
report        https://github.com/openminion/openminion/issues/912
acknowledged  https://github.com/openminion/openminion/issues/912#issuecomment-7295339732
pull request  https://github.com/openminion/openminion/pull/975
```

Say: this project found one original bug in the SDK. The provider config could not carry a custom
request header, so a provider that needs one refuses every turn. The report carries an offline
reproduction that needs no credential. The maintainer reproduced it independently and invited a
bounded fix. The fix pull request is against `dev`, and the maintainer's review asked for
changes; say which review points the current revision answers, and say plainly that it is not
merged.

## If the live provider is not reachable

The offline path needs no key and no network, and it is the same SDK with the SDK's own echo
provider:

```bash
uv run openminion-triage run --issue ISS-101
uv run openminion-triage report --in reports/diagnostics-echo.json
```

Say: the offline report is 18 probes, 15 exercised, 1 failed, 2 skipped. The one failure is
the structured output, because the echo provider answers with plain text. That is the honest
reason the live path exists.

## What the video must contain

The submission checklist asks for a 1 to 5 minute video `[VERIFIED:
https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5]`. This script
covers the four required elements:

| Requirement | Where it is in the video |
|-------------|--------------------------|
| the agent running | 0:25 to 1:40, one live turn against `gpt-6.2-sol` |
| its result | the decision and the evidence links on screen |
| the building blocks tested | 2:20 to 2:50, the live probe table |
| what worked and what did not | 2:50 to 3:00, `docs/WHAT-WE-LEARNED.md` |
| the upstream report and the fix pull request | 3:00 to 3:30, issue 912 and pull request 975 |

## Recording checklist

- Start the bridge before the camera rolls, then run the one command version.
- Keep the terminal at a readable size, the run takes about 52 seconds and the whole sequence
  about a minute.
- If the provider is down, the fallback on this page still shows the offline report and the
  offline run, and the narration says the live path failed. Do not fake a live run.
- Do not show the key or a terminal prompt that prints the environment. The config names the
  key environment variable and the SDK reads the value itself.
- Open the issue and the pull request in the browser before the recording, so the tab is already
  loaded and the page does not stall on camera.
