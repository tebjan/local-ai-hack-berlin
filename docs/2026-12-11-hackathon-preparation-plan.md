# Local AI Hack Berlin preparation

- [x] Inspect the official Lemonade and GAIA setup, configuration and UIs. Select a pinned release of each that can run locally.
- [x] Set up a local text model in Lemonade and check its OpenAI-compatible API and official UI.
- [x] Point GAIA at the same Lemonade service. Verify a response through GAIA and check its official UI.
- [x] Document which local inference features work on the laptop, what changes on AMD hardware and how to reproduce the setup in the [verification report](2026-12-11-lemonade-gaia-verification.md).
- [x] Check [AMD ROSS](2026-12-11-amd-ross.md) public availability, features, and its relationship to Lemonade and GAIA. Add official setup material or document access limits.
- [x] Review the workspace before it becomes a submission repository. Keep one root README, the Git ignore rules and the folders below.
- [x] Create and verify a private GitHub repository under the maintainer's account.

## Reuse and libraries

| Need | Existing component | Choice |
| --- | --- | --- |
| Local model serving | Lemonade server, model catalog and UI | Use the official server, CLI and application. |
| Local agent | AMD GAIA's OpenAI-compatible provider and UI | Use its built-in connection to Lemonade. |
| AMD ROSS | AMD's official ROSS material and release assets | Use the official components wherever they are available. |
| Supporting files | Existing launch conventions and standard package tools | Put setup and launch files in `setup/` and documentation in `docs/`. Keep downloaded dependencies, local models and generated logs in a machine-local cache. |
