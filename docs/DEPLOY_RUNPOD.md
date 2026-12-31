# Deploy Ixalon Studio on RunPod

This guide deploys the slim **Ixalon Studio Cloud** GPU image (`ghcr.io/ixalondarkstone/ixalon-studio:latest`) on a RunPod pod. The image bundles Studio, ComfyUI with the Studio custom nodes, and `ffmpeg`. **No model weights are baked into the image.**

Models download **on demand** from inside Studio (only the packs you actually use), and all writing, Image Describe, Variants, and Wan 2.2 timeline generation run through a configurable **OpenAI-compatible Writer Endpoint** (defaulting to **xAI Grok 4.3**). Because no local LLM or MiniMax H3 runs on the pod, the cloud build fits on **24 GB+ VRAM GPUs** and needs at most **82.6 GB** of model storage for every pack combined.

> Deploy link: [Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p) (template **Ixalon Studio**, `uty91nebu1`). New to RunPod? [Sign up for RunPod](https://runpod.io?ref=6hkhj57p).

## What is in the cloud build

- **Included:** Create (Krea 2 & Anima generation, Image Describe with two-pass observation, Prompt Tools, Variants, Bulk Describe), Animate (Wan 2.2 I2V, Avatar Assembler), Write (Spice Up, Threadfold, IdeaForge, Card Forge), Library, Models (on-demand pack downloader & organizer), and Settings.
- **Not included in the cloud build** (desktop-only): Local LLM (GemStrike / `llama-server`), MiniMax H3, Edit (Ideogram 4.6, QuadView, Character Sheet, Convert), Video Upscale (Open-H3, SeedVR2, FlashVSR), Character Swap, and Card Remix. Krea 2's own `4x-ClearReality` image upscaler stays included in the Krea pack.

## One-pass setup

### 1. Sign up for RunPod

New to RunPod? [Sign up for RunPod](https://runpod.io?ref=6hkhj57p) and add a few dollars of credit under **Billing**. Already have an account? Skip to step 2.

### 2. Get a writer key and model download tokens

Have these ready before you open Studio; you will paste them into **Settings > Connections** once Studio is running (they are saved on your volume, survive stop/start, and are only ever shown masked):

1. **Get a writer key (required):** choose an OpenAI-compatible writer before deploying. We recommend Grok 4.3 from xAI for its creativity and leniency with adult fiction writing. Create an API key at [console.x.ai](https://console.x.ai/). Once Studio is running, enter the Base URL `https://api.x.ai/v1`, your API key, and the model `grok-4.3` in **Settings > Connections > Writer**, then save. Alternatives: **OpenRouter** (`https://openrouter.ai/api/v1`) or your own home **LM Studio / Ollama / llama.cpp** GPU server exposed over **Tailscale** or **ngrok**, with that provider's API key and model. Studio needs a configured writer for all text generation, Describe, Variants, and Wan 2.2 timelines.
   - An optional **Vision model** field lets you use a separate vision-capable model for Image Describe and Wan 2.2 timelines (leave blank to reuse the main model).
2. **Hugging Face read token** at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) (for Hugging Face model downloads).
3. **Civitai API key** at [civitai.com/user/account](https://civitai.com/user/account) (API Keys) — required for Wan 2.2 Snatchkiss, Wan LoRAs, and Civitai-hosted Krea/Anima models.
4. **Optional RunPod secrets:** you can also store `hf_token` and `civitai_token` under RunPod **Secrets**; the template reads `HF_TOKEN={{ RUNPOD_SECRET_hf_token }}` and `CIVITAI_TOKEN={{ RUNPOD_SECRET_civitai_token }}` automatically. A non-empty environment variable takes priority over a token saved in Settings.

### 3. Open the deploy link and pick a GPU (24 GB+ VRAM)

Open **[Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p)** and pick a **CUDA 13** GPU with **24 GB of VRAM or more**:

- **24 GB GPUs (minimum):** RTX 4090, RTX 3090, L4, A5000. Studio automatically detects VRAM at boot and runs ComfyUI in normal-VRAM mode (no `--highvram`) below 32 GB so models offload cleanly.
- **32 GB+ GPUs (fastest):** RTX 5090 32 GB (native NVFP4 + `--highvram --cache-lru 20` auto-enabled), L40S 48 GB, RTX Pro 4500/6000, A100 80 GB.

> **Cost-saving tip (cheap GPU for initial downloads):** if you are attaching a persistent Network Volume or Global Volume, do your first-time model pack downloads on the cheapest available 24 GB GPU pod, terminate that pod once the downloads finish, and then deploy your preferred GPU (e.g. RTX 4090 or RTX 5090) attached to the same volume. No need to pay top-tier GPU rates while waiting on downloads.

### 4. Storage (100–120 GB recommended)

Pick one:

- **Global Volume (recommended, works in any datacenter):** create one in **Storage** first, attach it on the deploy page, and set its mount path to **`/workspace-global`** (use the pencil icon next to the path). The first 100 GB are free, then ~$0.09/GB/month. RunPod's *"Nothing mounted at the template's path"* warning is expected when using a Global Volume.
- **Network Volume:** attach a **100–120 GB** Network Volume at **`/workspace`** (fits every cloud pack — 82.6 GB max — plus outputs and Studio data; 80 GB is enough if you only install Krea + Anima or Krea + Wan required).

### 5. Deploy, enter keys, and download packs on demand

1. Click **Deploy** (no environment edits needed).
2. Watch the pod logs until `[start] ... Studio is ready on port 8790` appears (usually 1–2 minutes since nothing pre-downloads at boot).
3. Open port **8790**: `https://<pod-id>-8790.proxy.runpod.net`.
4. Open **Settings > Connections**:
   - **Required:** save the Base URL, API key, and Model for your writer (xAI Grok 4.3, OpenRouter, or your home GPU) in **Settings > Connections**. Set the optional Vision model only if needed.
   - Paste your **Hugging Face** and **Civitai** tokens under **Model download tokens**.
5. Open **Models** (or click the inline **Download models** panel inside Create / Animate) and download only the packs you want.

## Cloud model packs & sizes

| Pack | Required | Optional / Recommended | Total | Notes |
| --- | ---: | ---: | ---: | --- |
| **Krea 2** | 28.1 GB (8 files) | 3.2 GB (10 files) | **31.3 GB** | Includes `4x-ClearReality` image upscaler & penis size slider |
| **Anima** | 5.6 GB (3 files) | 7.1 GB (15 files) | **12.7 GB** | Only DaSiWa Obsidian Archives V2 + text encoder + VAE required; RealDream Turbo 2 & all style LoRAs are optional |
| **Wan 2.2** | 36.7 GB (6 files) | 1.8 GB (6 files) | **38.5 GB** | Snatchkiss High/Low, umt5, Wan VAE & SmoothXXX High/Low required; Deepthroat, Cunn & Finger LoRAs are optional |
| **All cloud packs** | **70.4 GB** | **12.1 GB** | **82.6 GB** | Fits comfortably on a 100–120 GB volume |

## 24 GB GPU notes

- ComfyUI launch flags are chosen automatically by detected VRAM: `--highvram --cache-lru 20` on 32 GB+ GPUs, and normal-VRAM mode (no `--highvram`) on 24 GB GPUs. Setting `COMFY_EXTRA_ARGS` explicitly overrides auto-detection.
- **Wan 2.2 14B on 24 GB:** runs via ComfyUI's automatic High/Low UNET offloading to host RAM; make sure the pod has at least 32 GB system RAM. Expect slower renders than on a 32 GB RTX 5090.
- **Krea 2 NVFP4 on non-Blackwell 24 GB GPUs (RTX 4090 / 3090 / L4 / A5000):** fits in 24 GB with normal-VRAM offloading, though NVFP4 runs fastest natively on RTX 50-series GPUs.
- Studio automatically frees ComfyUI VRAM when switching sections, and the header **Free VRAM** button is always available.

## After first boot

- [ ] `https://<pod-id>-8790.proxy.runpod.net/api/health` returns `{"ok":true,"edition":"cloud","cloud_mode":true,...}`.
- [ ] Writer API key and HF/Civitai tokens saved in **Settings > Connections**.
- [ ] Required pack(s) downloaded in **Models**.
- [ ] Run one Krea 2 or Anima Generate and confirm the image appears in **Library**.
- [ ] Run one **Image Describe** and confirm the Writer Endpoint responds.
- [ ] Run one short **Wan 2.2** animation.
