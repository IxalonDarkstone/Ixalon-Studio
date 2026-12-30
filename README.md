# Ixalon Studio

Repository: [`IxalonDarkstone/Ixalon-Studio`](https://github.com/IxalonDarkstone/Ixalon-Studio)

**Ixalon Studio** is a self-hosted creative studio for image generation, image editing, image-to-video animation, video upscaling, local vision-language describing, and character-card writing. It wraps ComfyUI, a local LLM server (`llama-swap` / `llama-server`), and `ffmpeg` behind one mobile-friendly web app (installable as a PWA) served by FastAPI.

It is built for creators who want one consistent interface over several ComfyUI pipelines, running either on their own GPU workstation in Docker or on a rented RunPod GPU pod, with all models, outputs, and settings kept on a persistent volume.

---

## Deploy on RunPod

[![Deploy on RunPod](https://img.shields.io/badge/Deploy%20on-RunPod-673ab7?style=for-the-badge)](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p)

One deploy gives you the whole Studio: every model pack (about 230 to 240 GB) downloads on first boot, and there are no environment variables to edit afterwards.

1. **Sign up** at [RunPod](https://runpod.io?ref=6hkhj57p) (skip if you have an account) and add a little credit.
2. **Tokens first, before deploying:** accept the license on [ideogram-ai/Ideogram-4.6-dev-Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy), then create a Hugging Face read token and a Civitai API key. After Studio starts, paste them in **Settings > Connections > Model download tokens**. (Optional: RunPod secrets named `hf_token` and `civitai_token` also work; the template reads them automatically.)
3. Open **[Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p)** and pick a GPU with **32 GB of VRAM or more**. **RTX 5090 32 GB** is recommended; see [GPU recommendations and tradeoffs](docs/DEPLOY_RUNPOD.md#reference-choosing-a-gpu).
4. Storage: attach a **Global Volume** mounted at **`/workspace-global`** (plan for about 300 GB of stored models), or a **300 GB Network Volume** at `/workspace`. The "Nothing mounted at the template's path" warning is expected when you use a Global Volume.
5. Click **Deploy** and watch the pod logs until `[start] ... Studio is ready on port 8790` appears (roughly 30 to 90 minutes on the first boot while models download). Then open `https://<pod-id>-8790.proxy.runpod.net`.

Full guide: **[docs/DEPLOY_RUNPOD.md](docs/DEPLOY_RUNPOD.md)** · Local Docker guide: **[docs/DEPLOY_LOCAL_DOCKER.md](docs/DEPLOY_LOCAL_DOCKER.md)**

New to RunPod? [Sign up for RunPod](https://runpod.io?ref=6hkhj57p).

---

## Deploy on Vast.ai

An alternative when RunPod GPUs are unavailable. Open **[Deploy on Vast.ai](https://cloud.vast.ai/?template_id=26e700c0456c58fc049a1b537d67bc8c)**. Choose **150 GB** of disk for a typical set of models or **300 GB** for everything. Once Studio is open, paste your Hugging Face and Civitai tokens in **Settings > Connections > Model download tokens**.

Full guide: **[docs/DEPLOY_VAST.md](docs/DEPLOY_VAST.md)**

## Key features

- **Create**: Krea 2 and Anima Turbo image generation with optional watermark, local VLM image describing (Krea 2 / Anima prompt styles, optional inventory pass), prompt tools, and bulk describing with one-click batch render.
- **Edit**: Restyle with the Krea2 Style Selector, Ideogram 4.6 image editing, Krea 2 character sheets, and two-stage Convert (style conversion plus optional likeness transfer).
- **Animate**: Wan 2.2 image-to-video (8-step Lightspeed, SageAttention), MiniMax H3 image-to-video with optional high-quality upscale, standalone video upscaling, extend and stitch, and an avatar video assembler with two or more image/clip slots, inline transitions (including None), and MP4 plus animated WebP output.
- **Write**: IdeaForge, Card Forge, Spice Up, and Threadfold, all on the local writer model. Spice Up Avatar can request Krea and Anima avatar prompts separately, with optional per-prompt scene guidance.
- **Library and Settings**: searchable, date-grouped Library with multi-select ZIP download; watermark, model override, and settings export/import; live VRAM readout and a header **Free VRAM** button that unloads both ComfyUI and the LLM.

Character Swap is not part of the public image and is not documented here.

---

## System architecture

```mermaid
flowchart LR
    subgraph Clients
        D["Desktop browser"]
        M["Mobile browser / installed PWA"]
    end

    subgraph Access["Access layer"]
        TS["Tailscale HTTPS sidecar<br/>(local Docker, tailnet only)"]
        RP["RunPod HTTPS proxy<br/>https://pod-id-8790.proxy.runpod.net"]
    end

    subgraph Container["Ixalon Studio container"]
        API["Studio FastAPI :8790<br/>+ Preact/Vite PWA"]
        COMFY["ComfyUI :8188<br/>(internal only)"]
        LLM["llama-swap / llama-server :8081<br/>(internal only)"]
        FF["ffmpeg / ffprobe"]
    end

    subgraph Volume["/workspace Network Volume or bind mounts"]
        MOD["/workspace/models"]
        OUT["/workspace/output"]
        DATA["/workspace/studio_data<br/>settings, runs, prompts"]
    end

    D --> TS
    M --> TS
    D --> RP
    M --> RP
    TS --> API
    RP --> API
    API -- "HTTP + WebSocket" --> COMFY
    API -- "OpenAI-compatible API" --> LLM
    API --> FF
    COMFY --> MOD
    LLM --> MOD
    COMFY --> OUT
    API --> OUT
    API --> DATA
```

Only port **8790** (Studio) is published. ComfyUI (`8188`) and the LLM server (`8081`) stay inside the container and are reached only by Studio.

---

## Feature and tech stack matrix

| Area | Feature | What it is for | What it does | Models and technologies |
| --- | --- | --- | --- | --- |
| Create | **Generate** | Make new images from a prompt | Runs the Krea 2 or Anima Turbo graph with a chosen style, LoRA stack, and resolution; optional watermark | Krea 2 (`realDream_krea2V1`), Anima (`dasiwaAnima_obsidianArchivesV2`), Qwen3-VL / Anima text encoders, Qwen Image VAE, RES4LYF ClownsharKSampler (Krea 16 steps, Anima 30 steps), rgthree Power LoRA Loader, DaSiWa watermark |
| Create | **Describe** | Turn an image into a paste-ready prompt | Downscales the upload to 1536 px, optionally runs a visual inventory pass, writes a Krea 2 or Anima prompt, then lints and repairs it against the style rules. Modes: From Image, From Card, From Text; options for comic layout and generic subject | Local VLM: GemStrike (Gemma 4) GGUF + Gemma 4 vision projector via `llama-swap` model `describe` |
| Create | **Prompt Tools** | Prompt utilities | Tag-to-prose conversion (single or ZIP batch), 3-variation prompt writer, MiniMax H3 motion prompt writer, prompt enhance, batch ZIP describe | Local writer / vision LLM, `ffmpeg` keyframe extraction |
| Create | **Bulk** | Describe many images at once | Server-side batch jobs (survive refresh) that describe each image, with stop / resume / retry, then **Render all** queues a Generate render for every finished description | Same two-pass describe pipeline; ComfyUI freed once per batch; Generate graphs |
| Edit | **Restyle** | Re-render an image in another art style | Stage 1 Krea 2 Turbo style conversion driven by the Krea2 Style Selector (style prompt, style LoRA, style reference) | [comfyui-krea2-style-selector](https://github.com/IxalonDarkstone/comfyui-krea2-style-selector), TextEncodeKrea2, Krea 2 Turbo fp8, Wan 2.1 VAE |
| Edit | **Image Edit** | Instruction-based edits | Edits an uploaded image from a text instruction, with optional magic-prompt rewrite and snapback to preserve unchanged regions | Ideogram 4.6 (INT8), Qwen3-VL 8B encoder, Flux2 VAE, ComfyUI core Ideogram 4.6 nodes |
| Edit | **Character Sheet** | Turn a character image into a reference sheet | Produces a sheet with face close-up, front, side, and back views | Krea 2 + Krea2 Edit grounded encode / model patch, QuadView LoRA |
| Edit | **Convert** | Style conversion plus likeness transfer | Stage 1 style convert, face/hair crop of a likeness reference, optional Stage 1B likeness style convert, Stage 2 identity transfer | Krea 2 Turbo, Krea2 Style Selector, Impact Pack face detector, 4x-ClearReality upscaler, Krea 2 identity edit LoRA |
| Animate | **Wan 2.2 I2V** | Animate a still with Wan 2.2 | Two-stage high/low noise sampling over 8 steps, 81 frames at 16 fps, 2x output scale, MP4 | Wan 2.2 I2V 14B Lightspeed high/low (fp8 fast), UMT5-XXL fp8, Wan 2.1 VAE, SageAttention (KJNodes), RES4LYF chain samplers, DaSiWa Enhanced Video Combine |
| Animate | **MiniMax H3 Animate** | Animate a still with MiniMax H3, with audio | 6-step H3 I2V at 768 px, 124 frames at 24 fps, optional inline upscale | MiniMax H3 FL2VA int8, Qwen3-VL 32B encoder, H3 video/audio VAEs, H3 turbo LoRA, SolAttn + SageAttention |
| Animate | **Video Upscale** | Upscale uploaded or Library videos | Open-H3 Regenerate 2K latent upscale + 3-step refine, SeedVR2 7B to 1080p/1440p, or FlashVSR 2x/4x | H3 latent upscaler 3D conv, Open-H3 Regenerate 2K LoRA, Sol-H3-VAE, SeedVR2 7B FP8, FlashVSR v1.1 |
| Animate | **Avatar Video Assembler** | Build a short looping avatar video | Starts with 2 slots and can add more. Any slot accepts an image or a video clip. Each slot has an inline transition selector for the join to the next slot, or the transition out on the last slot, including None | `ffmpeg`, NumPy, OpenCV (ripple, circle out, zoom dissolve, crossfade, dip to black, wipes, slides, none) |
| Write | **IdeaForge / Card Forge** | Brainstorm and build character cards | Generates ideas, queues them, builds cards in SpicyChat import JSON format, validates card rules | Local writer LLM (GemStrike) |
| Write | **Spice Up** | Polish a finished card or lorebook | Rewrites selected greeting, personality, or lorebook entries at a chosen intensity, with per-item regenerate | Local writer LLM |
| Write | **Spice Up Avatar** | Write avatar and scene prompts from a card | Separate selectors for Krea SFW, Krea Explicit 1-4, Anima SFW, and Anima Explicit 1-4. Each selected prompt can take optional scene or action guidance | Local writer LLM |
| Write | **Threadfold** | Continue a long chat in a new session | Folds a chat export into continuation posts | Local writer LLM |
| Library | **Library** | Find and export outputs | Search, filter by feature, group by date, multi-select **ZIP download** | FastAPI, ZIP streaming |
| Settings | **Settings** | Configure Studio | Connections (ComfyUI, LLM provider), workflow model overrides, Krea/Anima Style Editor, watermark image/opacity/position, **settings export/import bundle** | JSON settings in `/workspace/studio_data` |
| Header | **VRAM telemetry and Free VRAM** | See and reclaim GPU memory | Live VRAM used/total and LLM status refreshed every 15 s; **Free VRAM** unloads ComfyUI and `llama-swap` models | ComfyUI `/system_stats` and `/free`, `llama-swap` unload |

---

## Optional bootstrap script

On a pod with the Network Volume mounted at `/workspace`:

```bash
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/setup_runpod_volume.py -o setup_runpod_volume.py
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/models.manifest.json -o models.manifest.json
python3 setup_runpod_volume.py --workspace /workspace --all
```

Not needed for a normal deploy, because the pod downloads every model on first boot. The script is stdlib-only Python 3 and is kept for manual repairs. It creates the volume folders, downloads models that have a verified public URL, lists files you must copy yourself, and writes a transparent placeholder `watermark.png`. Details and the model gating audit are in [docs/DEPLOY_RUNPOD.md](docs/DEPLOY_RUNPOD.md).

## Get the files

```bash
git clone https://github.com/IxalonDarkstone/Ixalon-Studio.git
cd Ixalon-Studio
```

## Documentation

| Document | Contents |
| --- | --- |
| [docs/DEPLOY_RUNPOD.md](docs/DEPLOY_RUNPOD.md) | One-pass RunPod deployment: secrets, 32 GB+ GPU sizing, Global or Network Volume, first-boot downloads, model gating audit, environment variable reference |
| [docs/DEPLOY_VAST.md](docs/DEPLOY_VAST.md) | Vast.ai deployment: account tokens, host filters, disk sizing, opening Studio, cost and privacy |
| [docs/DEPLOY_LOCAL_DOCKER.md](docs/DEPLOY_LOCAL_DOCKER.md) | Local GPU Docker Compose: NVIDIA Container Toolkit, `.env.docker`, localhost-only ports, optional Tailscale HTTPS sidecar, studio-only mode |
| [docs/ARCHITECTURE_AND_FEATURES.md](docs/ARCHITECTURE_AND_FEATURES.md) | Process supervision, VRAM lifecycle and handoff, feature map with the tech stack behind each feature |
| [docs/WORKFLOW_DIAGRAMS.md](docs/WORKFLOW_DIAGRAMS.md) | Flow diagrams for every image, video, describe, and avatar pipeline |
| [workflows/README.md](workflows/README.md) | Standalone ComfyUI workflow examples for manual install, with required nodes and models |

## Standalone workflows

The [`workflows/`](workflows/) folder contains sanitized ComfyUI **API-format** workflow examples for each public Studio pipeline, using only ComfyUI core nodes and public custom node repositories.

## License

See [LICENSE](LICENSE).
