# Open Creator Toolkit

An early-stage, free, offline toolkit for independent audiovisual creators. The first module checks structured production plans for character continuity and planned runtime before expensive generation or filming. It requires Python 3.9+ and no third-party packages, API keys, or network access.

## Quick start

From the repository directory:

```sh
python3 continuity.py examples/episode.json
python3 continuity.py examples/episode.json --json --strict
python3 -m unittest discover -s tests -v
```

A successful validation reports zero errors. Exit codes: `0` for success (warnings allowed unless `--strict`), `1` for failed checks, `2` for unreadable or malformed JSON or command-line usage errors. `--json` emits a diagnostic array with severity, code, path and message, suitable for integration with other tools.

## Data format (version 1)

See `examples/episode.json` for a complete synthetic example. Each plan contains:

- `schema_version`: integer `1`.
- `characters`: object mapping unique character IDs to records with `locked_traits` (string-to-string dictionary). Record only traits that must remain constant in this plan.
- `scenes`: ordered list of scenes. Each has a unique `id`, positive numeric `duration_seconds`, and `cast` list (empty for scenes without characters). Each cast entry specifies `character_id` and `observed_traits`, a dictionary of manually recorded or externally supplied observations.
- `runtime_seconds` (optional): object with positive `min` and `max` for total planned duration.

Matching uses exact strings. Use a consistent vocabulary in both the registry and observations. Unobserved locked traits trigger warnings rather than being assumed correct. Mutable costume or story-state details should not be listed as locked traits. This version does not automatically inspect footage, generate storyboards, synthesize voices, or verify semantic equivalence. Human creative review remains necessary.

## Why this exists

Iterating on character details and runtime can waste limited production resources. A deterministic, locally runnable checker provides an inexpensive preflight step for small teams, including creators with limited connectivity or budgets. The command-line interface also supports keyboard-based and screen-reader workflows; formal accessibility testing is still needed.

## Project status

Initial prototype (v0.1.0). External adoption, savings, and impact have not yet been measured. Future work may include structured storyboard export, configurable continuity rules and optional voice workflow adapters. Contributions and issue reports are welcome after publication. Only share synthetic or authorized production data when reporting issues.

## License

MIT. See `LICENSE`.
