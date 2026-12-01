# Upstream bug report and fix attempt

The one original bug this project found, and the fix attempt for it. The upstream report is
filed, and the pull request is prepared but not opened: the event asks for the report, then
the team acknowledgement, then the fix pull request
`[VERIFIED: https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5]`.

| Artifact | Where |
|----------|-------|
| The upstream report | `[VERIFIED: https://github.com/openminion/openminion/issues/912]` |
| The fix branch, locally | `feat/provider-config-headers` on a clone of `openminion/openminion` at `dev` |
| The reproduction | `docs/BUILDING-BLOCKS.md`, rough edge 13 |

## What the bug is

Every provider adapter builds its request headers itself and no adapter reads a header list
from the provider config, so a provider that needs a header of its own refuses every turn.
The provider config is a typed dataclass per provider, so a `headers` key in the config file
is dropped by the parser before the adapter ever sees it.

Reproduction, offline, no credential: a local server answers `401` unless the request carries
a marker header.

```text
--- without a headers block
    ProviderError: AUTH_ERROR: The configured model provider rejected authentication for this turn (openai auth failed: unauthorized client detected).
    marker header received: False
--- with a headers block
    ProviderError: AUTH_ERROR: The configured model provider rejected authentication for this turn (openai auth failed: unauthorized client detected).
    marker header received: False
```

## What the fix does

- `src/openminion/base/config/providers.py`: one shared base dataclass for the provider fields
  every provider has, with the new `headers: dict[str, str]` field on it. The seven provider
  dataclasses inherit it, so the file gets shorter.
- `src/openminion/base/config/parser/providers.py`: the parser reads a `headers` mapping and
  the serializer writes it back from the dataclass.
- `src/openminion/modules/llm/providers/message_payloads.py`: `_resolve_config_headers` reads
  the mapping from a provider payload.
- The OpenAI, OpenRouter, Anthropic, Cortensor and Ollama adapters merge the configured
  headers under their own, so `Authorization` and `Content-Type` stay with the adapter. Groq
  and Cerebras inherit the OpenAI adapter.
- `tests/llm/test_provider_config_headers.py`: seven tests, one per adapter plus the conflict
  rule and the no headers case.

## Why the diff touches `base/`

The provider config is a typed dataclass per provider, so a new config field is a `base/`
change, and the Base charter holds a LOC ceiling that the current tree sits exactly on. The
shared base dataclass pays for the new field: `base/config/providers.py` goes from 143 to 130
lines, `base/config/parser/providers.py` from 210 to 202, and the Base area from 9596 to 9575
against the ceiling of 9596. The two baseline rows are lowered as the validator asks.

The alternative the maintainers may prefer is a different shape, for example one provider
config object that owns the shared fields, or a request level header hook. The fix attempt
here is the smallest one that keeps the documented config file flow working.

## Validation evidence

Run on the `dev` branch at `a54d854` with the patch applied.

```text
$ .venv/bin/python scripts/validate/base_charter.py
[OK] Result
  - base layout, dependency direction, and monotonic budgets match the charter.
{"base_loc": 9575, "base_loc_limit": 9596, "ok": true, ...}

$ .venv/bin/python -m pytest tests/base tests/llm/test_provider_config_headers.py \
    tests/llm/test_providers_http.py tests/llm/test_provider_adapter_conformance.py \
    tests/test_openrouter_provider.py tests/llm/test_provider_setup_catalog.py -q
334 passed in 115.68s (0:01:55)

$ .venv/bin/python -m ruff check src/openminion/base/config/ src/openminion/modules/llm/providers/ \
    tests/llm/test_provider_config_headers.py
All checks passed!

$ .venv/bin/python -m ruff format --check src/openminion/base/config/ src/openminion/modules/llm/providers/ \
    tests/llm/test_provider_config_headers.py
121 files already formatted
```

The same reproduction, run against the patched source, now passes:

```text
--- with a headers block
    run_state: completed
    text: 'triage: ok'
    marker header received: True
    header names: ['accept', 'accept-encoding', 'authorization', 'connection', 'content-length',
                   'content-type', 'host', 'user-agent', 'x-client-marker']
```

## What is still open

- The pull request is not opened yet. The event asks for the report, the team acknowledgement
  and then the fix pull request, so the pull request waits for the acknowledgement.
- The upstream test suite was not run end to end in this environment. The provider free slice
  that covers the touched owners passed: 334 tests over `tests/base` and the provider test
  files `[UNKNOWN: the full suite was not run]`.
- The `openminion` release on PyPI is 0.1.24 and the patch was written against `dev`
  `[VERIFIED: https://pypi.org/project/openminion/]`.
