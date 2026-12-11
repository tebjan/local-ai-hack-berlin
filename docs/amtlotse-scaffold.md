# AmtLotse scaffold

The browser workflow accepts a local document, keeps its original and SHA-256 in a private case directory, and lets the user confirm facts. Each revision recomputes the five-question summary, dates, independent invoice checks, and any eligible German draft. Closing the server normally or using **Delete case** removes the corresponding app-managed files.

## Run and verify

Use Python 3.11 or later on Linux. Images use Pillow in the selected Python environment. PDF preflight uses `pdfinfo` and `prlimit` on PATH and applies page budgets to Poppler-enumerated pages at the declared 150 DPI MediaBox profile. Document completeness remains an extraction qualification gate. Original JPEG and PNG files can be viewed in the browser. Review PDFs in an installed local viewer.

```bash
python3 -m amtlotse serve --profile config/target.json
python3 -m amtlotse qualify-and-serve \
  --profile config/target.json \
  --fixtures fixtures/acceptance.json \
  --receipt artifacts/qualification.json
```

The second command writes a receipt and exits with status 1 while the requested stack is blocked. The receipt records the host that ran it, installed software, artifact and code identifiers where observed, and separate counts for cataloged and executed fixtures. Target inference timings, hardware memory peaks, and OS-level network enforcement remain unmeasured.

Run the local tests with the same interpreter used for the application.

```bash
uv run --python /usr/bin/python3 --no-project --offline python -m unittest discover -s tests -v
```

## Review boundaries

- The interface runs at `127.0.0.1` with a browser-session token and exact Host and Origin checks. Browser resources, uploads, review, and deletion use the loopback application. Originals are stored outside the static directory.
- The date profiles use civil dates and a versioned Berlin calendar. Confirm the filing jurisdiction and delivery evidence before reading a conditional calculation. Source references are attached to each implemented profile. German drafts require a selected template and explicitly confirmed slots. [AO §108 guidance](https://ao.bundesfinanzministerium.de/ao/2025/Abgabenordnung/Dritter-Teil/Erster-Abschnitt/Vierter-Unterabschnitt/Paragraf-108/inhalt.html), [Berlin holidays](https://www.berlin.de/sen/inneres/buerger-und-staat/verfassungs-und-verwaltungsrecht/artikel.1435639.php), [ZPO §692](https://www.gesetze-im-internet.de/zpo/__692.html), [ZPO §694](https://www.gesetze-im-internet.de/zpo/__694.html)
- The invoice check compares user-confirmed printed details with a versioned EPC QR parser and keeps issuer verification, debt status, and procedural urgency independent. The checked-in app uses an empty trusted-payee catalog.
- The second-opinion preview contains the exact enum-only JSON and fixed instructions. Both external modes are `DISABLED`. The response validator and one-use consent primitive are available for a separately isolated broker.
- The English interface handles manual facts. The language catalog reports qualification status for the other locales. Automatic extraction, grounded explanations, curated retrieval, and PII screening are represented in the target profile and remain blocked.

## Target inventory

The read-only inventory on 2026-12-11 found Ubuntu 26.04.1 LTS, system Python 3.14.4, Pillow 12.1.1, SQLite, Poppler 26.01.0 with `pdfinfo` and `pdftoppm`, `prlimit`, and 31,479,248 KiB reported in `/proc/meminfo`. GAIA and Lemonade executables and processes were present. Git and `gh` were absent from the remote shell's PATH.

Lemonade 2026.50.10 reported healthy status on port 13305 and `Qwen3-0.6B-GGUF` as its loaded model. Its catalog showed the downloaded local-path model `embeddinggemma-2-BF16-offline` with the `embeddings` label, the llama.cpp recipe, and a reported 8,192-token context. The profile keeps the requested 1,024-token input ceiling. The artifact's upstream revision, dtype, digest, and live vector behavior remain unverified.

Nanbeige and Nemotron were absent from the checked catalog and standard caches. Docling, GLiNER2, PyTorch, and Transformers were absent from the checked Python environments, and the detector artifact was absent from the checked caches. Custom installations remain unverified. The manual workflow has the required Python, imaging, and PDF tools on the target.

## Source validation

AmtLotse is a new application in this checkout. Baseline `418fe654db543b2b0e00a5f04aabc6ae20aa69cb` contains the separate workshop setup and the assessment. Its Windows bundle pins a Qwen demo, so the scaffold has its own requested model profile.

Twelve DeepWiki questions across GAIA, Lemonade, Docling, and GLiNER2 supplied candidate integration details. The source checks below constrain the scaffold. Installed build behavior, exact model artifacts, accelerator recipes, and acceptance on the target still need direct evidence for a complete specification to be promoted.

| Dependency | Pinned evidence and implication |
| --- | --- |
| GAIA | The CLI reference documents `local_ai_only` as a cloud-model policy. The Python agent has a separate readiness path. OS egress isolation and explicit six-tool registration are independent integration requirements. [CLI reference](https://github.com/amd/gaia/blob/a8186e4c47ec59bad6c6ca158f732f1e4f1701db/docs/reference/cli.mdx#local-only), [agent source](https://github.com/amd/gaia/blob/a8186e4c47ec59bad6c6ca158f732f1e4f1701db/src/gaia/agents/base/agent.py) |
| Lemonade | OpenAI-compatible routes exist and the chat route may download artifacts when it loads a model. An installed model's recipe and embedding capability need separate confirmation before a real request. [API contract](https://github.com/lemonade-sdk/lemonade/blob/25e9884683b17591bf9c3c55cecde5b3dab16adc/docs/api/openai.md), [chat route](https://github.com/lemonade-sdk/lemonade/blob/25e9884683b17591bf9c3c55cecde5b3dab16adc/src/cpp/server/routes/openai/text/chat_completions.cpp), [embedding route](https://github.com/lemonade-sdk/lemonade/blob/25e9884683b17591bf9c3c55cecde5b3dab16adc/src/cpp/server/routes/openai/text/embeddings.cpp) |
| Docling | The pipeline options expose a local artifact directory, a remote services gate, and page image generation. Nemotron-backed extraction and visible-versus-embedded comparisons remain version-conditional. [Pipeline options](https://github.com/docling-project/docling/blob/0f18deff0c952840a599b8718a646b95865d2171/docling/datamodel/pipeline_options.py) |
| GLiNER2 | The loader distinguishes local checkpoint and model-hub paths. Offset and long-document tests apply to the code at this pin. The target CPU checkpoint, language slices, and complete source coverage still require direct testing. [Checkpoint loader](https://github.com/fastino-ai/GLiNER2/blob/fdca38dc5e0256cc34edf728cb021c13661bd7bb/gliner2/models/loading.py), [chunk offset tests](https://github.com/fastino-ai/GLiNER2/blob/fdca38dc5e0256cc34edf728cb021c13661bd7bb/tests/inference/test_chunking_whitespace.py) |
