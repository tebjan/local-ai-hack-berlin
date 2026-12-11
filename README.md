# Local AI Hack Berlin

Run the official Lemonade and AMD GAIA interfaces against one local text model. Lemonade serves the model and GAIA connects to that same server.

## AmtLotse scaffold

On the prepared Linux host, run the manual document review workflow with the system Python.

```bash
python3 -m amtlotse serve --profile config/target.json
```

Open the loopback address printed in the terminal. Upload a PDF, PNG, or JPEG, confirm facts against the original, and review the resulting dates, invoice checks, German draft, and optional external packet preview. The target model profile reports `REQUESTED_STACK_BLOCKED` until the runtime adapters are qualified.

[AmtLotse workflow, target inventory, and verification](docs/amtlotse-scaffold.md)

### Sync the working tree to AMD Linux

From this checkout, preview the changes and then sync with the existing `amd` SSH alias.

```bash
./setup/scpfast-amd.sh --dry-run
./setup/scpfast-amd.sh
```

The destination is `~/local-ai-hack-berlin` on AMD Linux. The command copies current tracked files and nonignored untracked files, skips Git metadata, and leaves remote-only files in place. It needs Git on the source, rsync on both machines, and SSH access without prompts. To override the defaults, pass the SSH host and then a remote directory such as `'~/AmtLotse test'`. You can point a shell alias at the script's absolute path.

## Run on Windows

Use PowerShell 7, GitHub CLI and 7-Zip. From this folder, run the commands below. The first run downloads the official packages, inference backend and model. The same cache works on later launches.

```powershell
./setup/Install-LocalAi.ps1
./setup/Start-LocalAi.ps1
```

Open the one-time GAIA link printed in the terminal. The startup output shows the Lemonade browser and API addresses. On a new GAIA profile choose **Customize**, retain the downloaded chat model and skip optional models for a text-only demo. Leave PowerShell open while using GAIA. Use `-CacheRoot` on both commands to reuse another cache. Use `-LemonadeOnly` to start the model server without GAIA.

On the prepared laptop, reuse the staged applications and GAIA profile with the command below. The public model is already in the standard Hugging Face hub cache. GAIA may select a GPU backend during setup or chat, so use the laptop's GPU lock for the full stack. For CPU-only inference, launch with `-LemonadeOnly`.

```powershell
$cache = Join-Path $env:USERPROFILE '.halbach/local-ai-hack-berlin'
./setup/Start-LocalAi.ps1 -CacheRoot $cache
```

- [Features, verification and AMD hardware notes](docs/2026-12-11-lemonade-gaia-verification.md)
- [AMD ROSS](docs/2026-12-11-amd-ross.md)
- [Preparation plan](docs/2026-12-11-hackathon-preparation-plan.md)

`setup/` contains the official package pins and their launchers. `docs/` contains the evidence and setup notes. The launchers keep packages, models, application state and logs in the configured machine cache.
