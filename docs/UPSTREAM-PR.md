# Upstream bug report and fix pull request

The one original bug this project found, the upstream report, the team acknowledgement, and the
fix pull request that follows it.

| Artifact | Where |
|----------|-------|
| The upstream report | `[VERIFIED: https://github.com/openminion/openminion/issues/912]` |
| The team acknowledgement and scope | `[VERIFIED: https://github.com/openminion/openminion/issues/912#issuecomment-7371247602]` |
| The fix pull request | `[VERIFIED: https://github.com/openminion/openminion/pull/975]` |
| The pull request link on the issue | `[VERIFIED: https://github.com/openminion/openminion/issues/912#issuecomment-7377452991]` |
| The reproduction | `docs/BUILDING-BLOCKS.md`, rough edge 13 |

The event asks for the report, then the team acknowledgement, then the fix pull request
`[VERIFIED: https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5]`. All
three exist now.

## What the bug is

A provider config could not carry a custom request header through the root configuration path.
The root provider config is a typed dataclass per provider, and the root parser allowlist drops
unknown keys, so a `headers` mapping in a provider section never reached the provider request.

The upstream maintainer verified the bug at `a54d854c` and corrected the plan: the LLMCTL
`ProviderConfig` already declares a `headers` field and `resolve_provider_config` already
preserves it, so the missing support spans the root configuration and overlay wiring plus the
adapter request construction `[VERIFIED: https://github.com/openminion/openminion/issues/912]`.
There is no second header owner to add.

Reproduction, offline, no credential: a local server answers `401` unless the request carries a
marker header.

```text
--- without a headers block
    ProviderError: AUTH_ERROR: The configured model provider rejected authentication for this turn (openai auth failed: unauthorized client detected).
    marker header received: False
--- with a headers block
    ProviderError: AUTH_ERROR: The configured model provider rejected authentication for this turn (openai auth failed: unauthorized client detected).
    marker header received: False
```

## What the scope comment committed to

The scope comment on the issue answers the maintainer's requirements one by one
`[VERIFIED: https://github.com/openminion/openminion/issues/912#issuecomment-7371247602]`:

- Reuse the existing LLMCTL `ProviderConfig.headers` field. No new header owner, no contract
  version change.
- Map the root provider configuration to the LLMCTL owner, with the Base charter LOC ceiling
  respected by lowering, never raising, the affected rows.
- Adapter-owned headers stay authoritative, with case-insensitive duplicate handling.
- Validate header names and values at the configuration boundary, and keep header values out of
  errors, logs, exports and diffs.
- Cover omitted and empty mappings, custom marker delivery, invalid values, collisions and the
  neighbouring auth behavior with parsed-config-to-transport controls.
- Name the adapters and routes in scope, and stay away from a universal transport framework and
  from retries.

Adapters in scope: openai (complete and stream, which also covers groq and cerebras), anthropic,
openrouter, cortensor, ollama. Metadata and list-model routes are out of scope, as are retries and
any generic transport framework.

## What the fix does

- `src/openminion/base/config/providers.py`: one shared base dataclass for the provider fields
  every provider has, with the new `headers: dict[str, str]` field on it. The seven provider
  dataclasses inherit it, so the file gets shorter.
- `src/openminion/base/config/parser/providers.py`: the parser reads a `headers` mapping and
  the serializer writes it back from the dataclass.
- `src/openminion/modules/llm/config.py`: `ProviderConfig.headers` validates names and values at
  the configuration boundary. Invalid field names, non-string values, values with line breaks and
  case-insensitive duplicate names raise `INVALID_ARGUMENT`, and the header value is never part of
  the message or the details.
- `src/openminion/modules/llm/providers/message_payloads.py`: `_resolve_config_headers` reads the
  mapping from a provider payload, and `_merge_config_headers` merges it under the adapter-owned
  headers with case-insensitive collision handling.
- The openai, anthropic, openrouter, cortensor and ollama adapters merge the configured headers
  under their own, so `Authorization` and `Content-Type` stay with the adapter. Groq and Cerebras
  inherit the openai adapter.
- `tests/llm/test_provider_config_headers.py`: eleven parsed-config-to-transport tests.

The first local attempt was written before the maintainer corrected the scope, and the patch was
rewritten against the confirmed scope and the current `dev` head `75575ce`.

## Why the diff touches `base/`

The provider config is a typed dataclass per provider, so a new config field is a `base/` change,
and the Base charter holds a LOC ceiling that the current tree sits exactly on. The shared base
dataclass pays for the new field: `base/config/providers.py` goes from 143 to 127 lines,
`base/config/parser/providers.py` from 210 to 202, and the Base area from 9596 to 9572 against the
ceiling of 9596. The two baseline rows are lowered as the validator asks.

The alternative the maintainers may prefer is a different shape, for example one provider config
object that owns the shared fields, or a request level header hook. The fix here is the smallest
one that keeps the documented config file flow working, and the scope comment says so.

## Validation evidence

Run on `dev` at `75575ce` with the patch applied.

```text
$ PYTHONPATH=src .venv/bin/python -m pytest tests/llm/test_provider_config_headers.py -q
11 passed in 0.61s

$ PYTHONPATH=src .venv/bin/python -m pytest tests/llm tests/base -q
968 passed, 1 failed in 76.46s (0:01:16)

$ .venv/bin/ruff check src tests
All checks passed!

$ .venv/bin/ruff format --check src tests
5039 files already formatted

$ PYTHONPATH=src .venv/bin/python scripts/validate/base_charter.py
[OK] Result
  - base layout, dependency direction, and monotonic budgets match the charter.
{"base_loc": 9572, "base_loc_limit": 9596, "ok": true, ...}

$ PYTHONPATH=src .venv/bin/python scripts/validate/max_file_loc.py
[OK] Result
  - max-file-LOC baseline is clean.

$ PYTHONPATH=src .venv/bin/python -m scripts.validate.pydantic_extra_allow_audit
[OK] Result
  - all extra="allow" declarations match the checked-in allowlist.
```

The one failure in `tests/llm` and `tests/base` is
`tests/llm/providers/behavior/test_pbpgh_05_bounded_extension_proof.py`, which expects a proof
artifact at a path that resolves outside this checkout. It fails the same way without the patch
`[VERIFIED: local run on the same checkout with the patch removed]`.

Two checks are not clean in this environment, and were not clean before the patch either:
`scripts.validate.mypy_error_budget` counts 4286 whole-tree errors against a baseline of 4282
because the optional extras are not installed here, and the patch lowers that count to 4277. The
full `tests` run is reported in the pull request description.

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

- The pull request is open and waiting for the maintainer review and the hosted CI result
  `[VERIFIED: https://github.com/openminion/openminion/pull/975]`.
- The event asks for the fix pull request in a dedicated Hackathon #5 repository. That repository
  address is not published yet, so the pull request cannot be mirrored there yet
  `[UNKNOWN: the Hackathon #5 repository address]`.
- The upstream release on PyPI is 0.1.24 and the patch was written against `dev`
  `[VERIFIED: https://pypi.org/project/openminion/]`.
