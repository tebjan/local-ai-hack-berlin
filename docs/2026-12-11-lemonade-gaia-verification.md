# Lemonade and GAIA on one laptop

Checked 11 December 2026 on Windows. The direct Lemonade API and GAIA's official `llm` command both answered a synthetic prompt through the same CPU `llama.cpp` backend. The official Lemonade browser chat generated an answer with that model. GAIA's browser chat replied **BERLIN READY.** through the same Lemonade instance after GAIA selected its Vulkan backend.

## Features

| Component | What the interface exposes | Checked here |
| --- | --- | --- |
| Lemonade | Chat, model catalog and loading, backend management, apps, monitoring and settings. The chat composer also offers files, tools and dictation when suitable models are available. | Connected browser UI, loaded model and CPU indicator, real model response, health endpoint and OpenAI-compatible chat completion. |
| AMD GAIA | Agent UI, local or cloud model selection, model server configuration, agent selection, optional files and memory, vision, voice and image setup. | Local-only policy, hardware and model checks, shared Lemonade server, official CLI completion and a private browser chat with its web switch off. |

The public demo model and official package pins are in [LocalAiKit.psd1](../setup/LocalAiKit.psd1). Lemonade pulled the model from its catalog and verified the payload in the standard Hugging Face hub cache. The shorter trial context fit the direct API request and rejected the longer browser prompts. The configured context accepted both browser requests after relaunch. GAIA's onboarding warning marked this small model untested for tools and other agent tasks. [Public GGUF repository](https://huggingface.co/unsloth/Qwen3-0.6B-GGUF) · [Qwen model and Apache 2.0 licence](https://huggingface.co/Qwen/Qwen3-0.6B)

The GAIA wizard and full agent can reconfigure Lemonade's active backend even when the initial model load is CPU. The observed browser chat ran on Vulkan. GAIA also provisioned its default embedding helper during agent initialization after the optional model was deselected in the wizard. The text chat itself used the public model in the manifest. Use the laptop's GPU lock for the full GAIA setup and chat route. `-LemonadeOnly` starts the verified CPU route independently.

## Packages and reuse

- **Lemonade** uses the official portable Windows server and the unchanged `/app` assets from the matching full Windows MSI. The launcher extracts the application files without installing a shared Windows service. Lemonade is Apache 2.0. [Release](https://github.com/lemonade-sdk/lemonade/releases/tag/v2026.50.10) · [Embeddable SDK](https://github.com/lemonade-sdk/lemonade/tree/v2026.50.10/docs/embeddable)
- **GAIA** uses the official core command and the unchanged Agent UI from the matching Windows desktop release. The wrapper calls the built-in `--ui` entry point and uses an isolated state directory. GAIA is MIT licensed. [Release](https://github.com/amd/gaia/releases/tag/v0.28.0) · [Use an existing Lemonade server](https://github.com/amd/gaia/blob/v0.28.0/docs/guides/install.mdx#use-a-lemonade-you-already-run)
- **CPU backend** is the `llama.cpp` release selected by Lemonade's pinned backend list. The installer uses the release SHA-256 values in the manifest for the main packages, and Lemonade manages backend download. [llama.cpp b12973](https://github.com/ggml-org/llama.cpp/releases/tag/b12973)

## What changes on AMD hardware

The local API and GAIA model-server setup stay the same. In Lemonade, check **Backends** for the accelerator paths available for the machine, then select a compatible backend and model. Start with the workshop's confirmed GPU, NPU, OS and driver. ROCm or Vulkan compatibility depends on those details. NPU recipes also need their own supported model formats. The on-device checks used this laptop's Windows runtime. [Lemonade backend reference](https://github.com/lemonade-sdk/lemonade/blob/v2026.50.10/docs/dev/backends-reference.md)
