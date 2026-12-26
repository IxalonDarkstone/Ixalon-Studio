# Architecture and Features

This document explains how Ixalon Studio is put together, how GPU memory is shared between ComfyUI and the local LLM, and what each feature does and which technologies power it.

## 1. Components and process supervision

The container entrypoint is `docker/start.sh`. It prepares the `/workspace` folders, links any optional extra custom nodes, optionally runs the model manifest check, then starts each service under its own supervisor loop. If a service exits unexpectedly, only that service is restarted, with exponential backoff from 2 s up to 30 s. On `SIGTERM`/`SIGINT` all services are stopped cleanly.

```mermaid
flowchart TB
    ENTRY["docker/start.sh (entrypoint)"]
    PREP["Prepare /workspace folders<br/>models, output, studio_data,<br/>studio_data/runs, studio_data/prompts"]
    EXTRA["Link optional extra custom nodes<br/>from /workspace/extra_custom_nodes"]
    CHECK["Optional model manifest check<br/>(ENABLE_* flags)"]
    WARN{"describe_*.txt present in<br/>DESCRIBE_PROMPT_DIR?"}

    ENTRY --> PREP --> EXTRA --> CHECK --> WARN
    WARN -- "no" --> W["Log warning: placeholder<br/>Describe prompts in use"]
    WARN -- "yes" --> SUP
    W --> SUP["Start supervised services"]

    subgraph Supervisors["Supervisor loops (auto-restart with backoff)"]
        C["ComfyUI :8188<br/>START_COMFYUI=1<br/>+ COMFY_EXTRA_ARGS"]
        L["llama-swap :8081 -> llama-server<br/>START_LLAMA_SERVER=1 or auto<br/>flash attention, q8_0 KV cache<br/>+ LLAMA_EXTRA_ARGS"]
        S["Studio FastAPI :8790<br/>uvicorn main:app"]
    end

    SUP --> C
    SUP --> L
    SUP --> S

    UI["Preact + Vite PWA<br/>(built into studio/static/dist)"]
    S -- "serves" --> UI
    S -- "HTTP + WebSocket relay" --> C
    S -- "OpenAI-compatible API" --> L
```

The frontend is a Preact + Vite single-page app with Tailwind CSS, a web manifest, and a service worker so it can be installed as a PWA on desktop or mobile. Live job progress is pushed to the browser over `/ws`.

In the Studio-only image, `START_COMFYUI=0` and ComfyUI is not installed; Studio connects to `COMFY_URL` and `LLM_BASE_URL` on other hosts.

## 2. VRAM lifecycle and handoff

A single GPU is shared by diffusion/video models in ComfyUI and the local LLM. Studio coordinates the handoff:

- **Before LLM work** (Describe, Bulk Describe, Wan timeline writing), Studio asks ComfyUI to unload its models if its queue is empty, so the LLM fits.
- **Before renders**, Studio unloads the writer model from `llama-swap` when needed.
- **Idle auto-free**: a background loop checks every 30 s and unloads ComfyUI models after `STUDIO_FREE_AFTER_IDLE_SEC` seconds of inactivity (default 300; `0` disables it), unless a render is queued.
- **Bulk Describe** frees ComfyUI once at the start of a batch, and again only if a render ran in between.
- **Header Free VRAM** (`POST /api/vram/free`) unloads both ComfyUI and `llama-swap` models on demand and returns updated VRAM and LLM status.
- **Header telemetry**: `GET /api/status` reports VRAM used/total (from ComfyUI `/system_stats`), LLM online state, and loaded models, refreshed every 15 s.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> ComfyBusy: Generate / Edit / Animate job
    ComfyBusy --> ComfyLoaded: render finished, models stay cached
    ComfyLoaded --> LLMBusy: Describe or Write request<br/>(ComfyUI /free if queue empty)
    Idle --> LLMBusy: Describe or Write request
    LLMBusy --> LLMLoaded: LLM stays loaded (llama-swap ttl)
    LLMLoaded --> ComfyBusy: next render<br/>(writer unloaded if needed)
    ComfyLoaded --> Idle: idle for STUDIO_FREE_AFTER_IDLE_SEC<br/>then ComfyUI /free
    LLMLoaded --> Idle: llama-swap ttl unloads model
    ComfyLoaded --> Idle: header Free VRAM
    LLMLoaded --> Idle: header Free VRAM
    ComfyBusy --> ComfyBusy: queued jobs run in order
```

```mermaid
sequenceDiagram
    participant U as Browser
    participant S as Studio FastAPI
    participant C as ComfyUI
    participant L as llama-swap
    U->>S: Describe image
    S->>C: GET /queue
    alt queue empty
        S->>C: POST /free (unload models)
    end
    S->>L: chat completion (vision, inventory pass)
    S->>L: chat completion (writer pass)
    S-->>U: prompt + lint result
    U->>S: Generate image
    S->>L: unload writer model (if loaded)
    S->>C: POST /prompt
    C-->>S: progress via WebSocket
    S-->>U: progress + result
    U->>S: Click Free VRAM
    S->>C: POST /free
    S->>L: unload models
    S-->>U: updated VRAM + LLM status
```

## 3. Feature map

```mermaid
flowchart LR
    ST["Ixalon Studio"]

    ST --> CR["Create"]
    ST --> ED["Edit"]
    ST --> AN["Animate"]
    ST --> WR["Write"]
    ST --> LI["Library"]
    ST --> SE["Settings"]

    CR --> G["Generate<br/>Krea 2 / Anima Turbo<br/>RES4LYF sampler, LoRA stacks,<br/>DaSiWa watermark"]
    CR --> DE["Describe<br/>GemStrike Gemma 4 VLM + mmproj<br/>inventory pass, writer pass, lint"]
    CR --> PT["Prompt Tools<br/>local LLM, ffmpeg keyframes"]
    CR --> BU["Bulk<br/>batch Describe + Render all<br/>server-side jobs"]

    ED --> RS["Restyle<br/>Krea2 Style Selector<br/>Krea 2 Turbo"]
    ED --> IE["Image Edit<br/>Ideogram 4.6, magic prompt,<br/>snapback"]
    ED --> CS["Character Sheet<br/>Krea 2 Edit grounded encode,<br/>QuadView LoRA"]
    ED --> CV["Convert<br/>Stage 1 style + Stage 2 likeness<br/>face crop, identity edit LoRA"]

    AN --> WAN["Wan 2.2 I2V<br/>Lightspeed 8-step, SageAttention,<br/>fp8 fast, timeline writer"]
    AN --> H3["MiniMax H3 Animate<br/>SolAttn + SageAttention,<br/>audio, optional upscale"]
    AN --> UP["Video Upscale<br/>Open-H3 Regenerate 2K,<br/>SeedVR2 7B, FlashVSR"]
    AN --> AV["Avatar Video Assembler<br/>2+ image or clip slots,<br/>inline transitions incl. None,<br/>MP4 + animated WebP"]

    WR --> IF["IdeaForge / Card Forge<br/>local writer LLM"]
    WR --> SP["Spice Up<br/>targeted card / lorebook rewrite"]
    WR --> SA["Spice Up Avatar<br/>Krea and Anima SFW / Explicit 1-4<br/>optional per-prompt guidance"]
    WR --> TF["Threadfold<br/>chat export to continuation posts"]

    LI --> LZ["Search, feature filters,<br/>date grouping, multi-select ZIP"]
    SE --> SS["Connections, model overrides,<br/>Style Editor, watermark,<br/>settings export / import"]
    ST --> HD["Header<br/>live VRAM + LLM status,<br/>Free VRAM"]
```

## 4. Feature details

### Create

**Generate.** Text-to-image with two engines. Krea 2 uses the Krea 2 diffusion model with a Qwen3-VL 4B text encoder, the Qwen Image VAE, AuraFlow sampling shift, and the RES4LYF ClownsharKSampler at 16 steps. Anima uses the Anima diffusion model and Anima text encoder at 30 steps. Styles come from the Style Editor (prompt prefix, LoRA stack, optional Krea guidance image) or from the Krea2 Style Selector list. Output is upscaled 2x for Krea and passed through the optional DaSiWa watermark. Jobs can be cancelled and retried with the same settings.

**Describe.** Sends an image to the local vision model. Uploads are downscaled to at most 1536 px JPEG before encoding. With the **Inventory pass** on (default), the VLM first writes plain visual notes, then writes the final prompt using those notes. The result is checked by a deterministic lint for the selected style (Krea 2, Krea 2 realistic, or Anima) and repaired once if needed. Options include comic-page layout and generic subject.

**Prompt Tools.** Local LLM utilities: tag-to-prose (single text or ZIP of up to 40 files), a 3-variation prompt writer, a MiniMax H3 motion prompt writer (using `ffmpeg` keyframes for video sources), prompt enhancement, and batch ZIP describe.

**Bulk.** Server-side batch Describe jobs that survive page refreshes. Images are downscaled in the browser and uploaded in chunks. Items run one at a time; stop, resume, and per-item retry are supported. **Render all** queues a Generate render for every finished description.

### Edit

**Restyle.** Stage 1 of the Convert graph: the Krea2 Style Selector picks a style and supplies its style prompt, style LoRA, and style reference to TextEncodeKrea2; Krea 2 Turbo re-renders the source image in that style. Studio styles from the Style Editor can replace the selector.

**Image Edit.** Ideogram 4.6 instruction editing with an optional magic-prompt rewrite of the instruction, reference latent conditioning, and snapback that restores unchanged areas from the source.

**Character Sheet.** Krea 2 Edit turns a character image into a sheet with a face close-up and front, side, and back full-body views, with optional extra instructions.

**Convert.** Two-stage pipeline: Stage 1 style conversion, likeness face/hair detection and crop, optional Stage 1B style conversion of the likeness, and Stage 2 identity transfer onto the styled scene. Likeness swap is optional.

### Animate

**Wan 2.2 I2V.** Wan 2.2 14B Lightspeed high/low noise experts in fp8 fast mode, patched with SageAttention, sampled in 8 steps total (first step high noise, 3 steps high-noise chain, remainder low-noise chain), 81 frames, 16 fps, 2x scale, MP4 output. If no timeline prompt is given, the local vision model writes one from the image.

**MiniMax H3 Animate.** MiniMax H3 FL2VA with turbo LoRA, SolAttn and SageAttention patches, 6 steps, 768 px, 124 frames at 24 fps, with generated audio. Optional inline upscale with Open-H3, SeedVR2, or FlashVSR. Extend takes the last frame of a clip as a new source; Stitch concatenates clips.

**Video Upscale.** Upscales uploaded or Library videos with Open-H3 Regenerate 2K (latent upscale + 3-step refine + Sol-H3-VAE decode), SeedVR2 7B FP8 (1080p or 1440p), or FlashVSR v1.1 (2x or 4x).

**Avatar Video Assembler.** Starts with two slots and has **Add slot** below them, so you can add as many slots as you want. Any slot accepts either an image or a video clip. The transition selector sits inline with the slot: it is the transition between that slot and the next one, or the transition out on the last slot. **None** is a transition option. Outputs an MP4 and a looping animated WebP.

### Write

All Write tools use the local writer model.

- **IdeaForge / Card Forge**: generate and queue bot ideas, build cards in SpicyChat import JSON format, validate card rules.
- **Spice Up**: rewrite selected parts of a finished card or lorebook at a chosen intensity, with per-item regenerate and cancel.
- **Spice Up Avatar**: write avatar prompts from a card with separate selectors for **Krea SFW**, **Krea Explicit 1-4**, **Anima SFW**, and **Anima Explicit 1-4**. Each selected prompt has an optional guidance field for the scene or action you want.
- **Threadfold**: inspect a chat export and fold it into continuation posts.

### Library and Settings

- **Library**: all outputs across features, with search, feature filters, date grouping, and multi-select ZIP download.
- **Settings**: server connections and LLM provider, per-workflow model overrides, Krea and Anima Style Editor, watermark image/opacity/position, and a settings export/import bundle for moving configuration between installs or fresh pods.
- **Header**: live VRAM and LLM status, and the Free VRAM button.

## 5. Storage

| Path | Purpose |
| --- | --- |
| `/workspace/models` | Model weights (mounted read-only in local Compose) |
| `/workspace/output` | ComfyUI output root |
| `/workspace/output/studio` | Studio outputs |
| `/workspace/studio_data` | Settings, Library state, uploads, jobs, bulk batches |
| `/workspace/studio_data/runs` | Spice Up runs |
| `/workspace/studio_data/prompts` | Describe system prompts |
| `/workspace/studio_data/watermark.png` | Placeholder or custom watermark image |
