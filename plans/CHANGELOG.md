# Changelog

## 2026-12-11 UTC

- Added the AmtLotse local document review scaffold to the hackathon repository. It includes a loopback browser workflow, private case revisions, invoice checks, conditional Berlin date profiles, German drafts, and an enum-only external preview.
- Recorded the AMD Linux software inventory and the observed Lemonade endpoint and embedding alias. The manual workflow's Python and document preflight tools are installed. The requested model stack requires target qualification.
- Verified the local application with Python 3.14.4, Pillow 12.1.1, Poppler, and the invoice and court Chromium workflows. The qualification CLI wrote a blocked receipt with all 24 fixture definitions and zero live trials.
- Application deployment and model-backed qualification are pending. The next target check is to verify the exact local artifacts, adapters, and OS-level network policy before running the live fixture matrix.

- Added `setup/scpfast-amd.sh` and README usage to stage the current AmtLotse working tree on AMD Linux via rsync over the `amd` SSH alias. The command supports a dry run, sends deltas, keeps partial transfers for retry, and preserves remote-only files. Git on the source selects files and excludes ignored local assets.
- Verified Bash syntax and ran rsync against disposable local destinations through a mock SSH command. Checked dry runs, tracked edits and deletions, untracked source, ignored assets, safe links, spaced paths, repeat syncs, and transfer failure reporting. AMD deployment is pending an SSH connectivity and target rsync check, followed by `./setup/scpfast-amd.sh --dry-run` and `./setup/scpfast-amd.sh` from the checkout.
- Confirmed rsync 3.4.1 on AMD Linux and synced 35 files to `~/local-ai-hack-berlin` after reviewing the live preview. All 46 tests passed on AMD. The manual server started on loopback and returned the UI and an `OFFLINE_LOCAL` session. The model stack continues to report `REQUESTED_STACK_BLOCKED`.
- Started the `sync-amd` window in the `amd-hack` tmux session to keep the AMD checkout current during testing. The loop waits 15 seconds after each attempt and retries failed transfers. Press Ctrl+C in that window to stop it.
