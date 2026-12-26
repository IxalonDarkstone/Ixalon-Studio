# Deploy Ixalon Studio on RunPod

This guide deploys the all-in-one Ixalon Studio GPU image on a RunPod pod. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image**; they live on a RunPod Network Volume mounted at `/workspace`.

> Template link: [Deploy on RunPod](RUNPOD_TEMPLATE_URL_HERE) (placeholder, replaced before publishing).

## 1. Choose a GPU

Use a GPU with **32 GB of VRAM or more**. Studio's default model stack leans heavily on **NVFP4**, **FP8**, and **INT8** weights plus **SageAttention 2.2** and a 31B Q4 local LLM, so GPU architecture matters almost as much as raw VRAM.

| GPU | Arch | VRAM | Expected Speed vs. RTX 5090* | Best For / Tradeoffs |
| --- | --- | --- | --- | --- |
| **RTX 5090** | Blackwell (`sm_120`) | 32 GB | **Baseline (1×) — Recommended** | **Best overall speed and price/performance.** Native **NVFP4** and **FP8** Tensor Cores plus ~1,792 GB/s memory bandwidth keep both ComfyUI (Krea, Wan 2.2, MiniMax H3) and the 31B local LLM fast. |
| **RTX Pro 4500 / 6000 (Blackwell)** | Blackwell (`sm_120`) | 32–96 GB | Similar to faster | Same Blackwell NVFP4/FP8 advantage as the 5090, with extra VRAM headroom on the 6000 for keeping large models resident. |
| **L40S / RTX 6000 Ada** | Ada (`sm_89`) | 48 GB | **~1.5–2× slower** | **Best 48 GB step-up.** Native FP8 Tensor Cores and 48 GB VRAM give extra headroom for 2K video upscaling and less model offloading. No native NVFP4 hardware acceleration (use FP8/BF16 checkpoints instead of NVFP4). |
| **A100** | Ampere (`sm_80`) | 80 GB | **~1.5–2.5× slower** | **Maximum VRAM headroom** (80 GB) and strong memory bandwidth for the local LLM, but Ampere lacks native FP8 and NVFP4 Tensor Cores. |
| **RTX A6000** | Ampere (`sm_86`) | 48 GB | **~2.5–3.5× slower** | **Budget 48 GB fallback** when 5090/L40S pods are scarce. Usable local LLM speed (~2.3× slower at 768 GB/s bandwidth), but FP8/NVFP4 workflows lose hardware acceleration. |
| **A40** | Ampere (`sm_86`) | 48 GB | **~3–4× slower** | **Lowest-cost 48 GB fallback.** Lower clocks and bandwidth (696 GB/s) than the A6000; fine if you prioritize cheap 48 GB VRAM over render speed. |

*Speed comparisons are architecture-level estimates (bandwidth, Tensor Core precision support, and clocks), not formal benchmarks.

### Why RTX 5090 is recommended (and the Ampere caveat)

- **Native NVFP4 + FP8 + bandwidth:** Studio's Krea (`realDream_krea2V1_nvfp4`, `krea2_turbo_fp8_scaled`) and MiniMax H3 (`qwen3vl_32b_minimax_h3_nvfp4_awq`) models are quantized to take advantage of Blackwell's native FP4/FP8 Tensor Cores, and the 31B local LLM (`llama-server`) is memory-bandwidth bound (~1,792 GB/s on the 5090 vs. 696–768 GB/s on A40/A6000).
- **Avoid NVFP4 checkpoints on Ampere (A40 / A6000 / A100) and Ada (L40S / 6000 Ada):** NVFP4 hardware kernels are Blackwell-only (`sm_120`). On older architectures, NVFP4 weights either fail or fall back to slow software dequantization — use **BF16** or **FP8** equivalents instead, which fit comfortably in 48–80 GB of VRAM.
- **24 GB GPUs are not recommended:** 24 GB cards (such as RTX 4090 / 3090) require heavy offloading and frequently hit OOM on MiniMax H3, 2K video upscaling, or running the 31B vision/writer LLM alongside ComfyUI.

`COMFY_EXTRA_ARGS` defaults to `--highvram --cache-lru 20` for 32 GB+ GPUs (set it to empty if you ever want to disable `--highvram`). Pick at least 32 GB of system RAM where possible.

## 2. Create a Network Volume

1. In the RunPod console open **Storage** and create a **Network Volume**.
2. Size: **150 GB or more** if you install all model packs (Krea, Anima, Wan, MiniMax H3, upscalers, edit models, and the LLM). Smaller is fine if you only use some features.
3. Note the region: pods must be launched in the same region as the volume.

## 3. Volume folder layout

```text
/workspace/
├── models/                  # all ComfyUI model files (see checklist below)
│   ├── diffusion_models/
│   ├── text_encoders/
│   ├── vae/
│   ├── loras/
│   ├── upscale_models/
│   ├── latent_upscale_models/
│   ├── seedvr2/
│   ├── ultralytics/bbox/
│   └── llm/                 # GGUF writer/vision model + mmproj
├── output/                  # ComfyUI outputs; Studio outputs under output/studio
│   └── studio/
├── studio_data/             # Studio settings, Library index, uploads, jobs
│   ├── prompts/             # your describe_*.txt system prompts (DESCRIBE_PROMPT_DIR)
│   ├── runs/                # Spice Up runs (STUDIO_RUNS_DIR)
│   └── watermark.png        # placeholder watermark; replace with your own transparent PNG
└── extra_custom_nodes/      # optional: extra custom node folders linked at startup
```

Studio creates `models`, `output`, `output/studio`, `studio_data`, `studio_data/runs`, and `studio_data/prompts` on first boot if they are missing.

## 4. Populate the Network Volume

Run the bootstrap script on a pod that has the Network Volume mounted at `/workspace`. It uses only the Python 3 standard library.

```bash
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/setup_runpod_volume.py -o setup_runpod_volume.py
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/models.manifest.json -o models.manifest.json
python3 setup_runpod_volume.py --workspace /workspace --all
```

Or clone this repository and use the wrapper:

```bash
git clone https://github.com/IxalonDarkstone/Ixalon-Studio.git
cd Ixalon-Studio
bash scripts/setup_runpod_volume.sh --workspace /workspace --all
```

What it does:

- Creates the `/workspace` tree used by `start.sh`: `models/` (including `checkpoints`, `diffusion_models`, `text_encoders`, `vae`, `loras`, `upscale_models`, `clip_vision`, `llm`, and the other ComfyUI model folders), `output/`, `output/studio/`, `studio_data/runs/`, `studio_data/prompts/`, `studio_data/outputs/`, and `extra_custom_nodes/`.
- Downloads manifest entries that have a URL. Downloads resume with `curl -C -` when curl is installed, otherwise with HTTP Range requests. Existing non-empty files are skipped. Progress is printed.
- Sends `HF_TOKEN` as a Bearer token for Hugging Face URLs, and `CIVITAI_TOKEN` as a Bearer token and `token` query parameter for Civitai URLs.
- If a download returns HTTP 401 or 403, prints the model page where you accept terms or sign in, and tells you which token to set.
- Writes `/workspace/studio_data/watermark.png` if it is missing: a small transparent placeholder with diagonal `WATERMARK` text. Replace it with your own transparent PNG.
- Tells you to put `describe_krea.txt`, `describe_krea-real.txt`, and `describe_anima.txt` in `/workspace/studio_data/prompts/`.

Useful flags:

| Flag | Meaning |
| --- | --- |
| `--workspace /workspace` | Volume root. Default `/workspace`. |
| `--all` | Every model pack. |
| `--group` with `core`, `krea`, `anima`, `wan`, `h3`, `upscale`, `edit`, `llm`, or `all` | Limit downloads to one or more packs. `core` creates folders only. Comma-separated values are allowed. |
| `--dry-run` | Create the folder tree and list downloads without fetching model files. |
| `--manifest PATH` | Use a different manifest. Default is `models.manifest.json` next to the script. |

With no `--group` and no `--all`, an interactive terminal asks which groups to download. If stdin is not a terminal, the script selects all groups.

Preview first:

```bash
python3 setup_runpod_volume.py --workspace /workspace --all --dry-run
```

Files marked `[manual]` have no download URL. Copy those from your own model store into the printed path under `/workspace/models/`.

## 5. Copy any remaining models

Upload the model files you need into `/workspace/models/`, keeping the subfolders. You can use `runpodctl`, an S3-compatible client for Network Volumes, or a temporary pod with the volume attached.

The image ships a manifest checker. From a shell in the pod:

```bash
python3 /app/docker/download_models.py --models-dir /workspace/models --dry-run
```

It reports which files are present and which are missing. Files without a download URL are listed as `[manual]` with a source hint. You can also set pack flags (`ENABLE_KREA=1`, `ENABLE_ANIMA=1`, `ENABLE_WAN=1`, `ENABLE_MMH3=1`, `ENABLE_UPSCALE=1`, `ENABLE_EDIT=1`, `ENABLE_LLM=1`) so the check runs at startup.

### Model checklist by feature

| Pack | Needed for | Files under `/workspace/models/` |
| --- | --- | --- |
| Krea | Generate (Krea 2), Restyle, Convert, Character Sheet | `diffusion_models/Krea/realDream_krea2V1_nvfp4.safetensors`, `diffusion_models/Krea/krea2_turbo_fp8_scaled.safetensors`, `text_encoders/qwen3vl_4b_fp8_scaled.safetensors`, `vae/qwen_image_vae.safetensors`, `upscale_models/4x-ClearRealityV1.pth`, `ultralytics/bbox/face_yolov8m.pt`, Krea LoRAs such as `loras/KreaReal/ultra_real_krea2_v3.safetensors` and `loras/Krea/krea2_identity_edit_v1_2.safetensors` |
| Anima | Generate (Anima Turbo) | `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors`, `diffusion_models/Anima/real-dream-turbo-2-anima_bf16.safetensors`, `text_encoders/anima_baseV10_txt.safetensors`, `vae/qwen_image_vae.safetensors` |
| Wan | Wan 2.2 I2V | Wan 2.2 I2V 14B Lightspeed high and low models in `diffusion_models/WAN2.2/`, `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `vae/wan_2.1_vae.safetensors`, optional Wan motion LoRAs in `loras/Wan2.2/` |
| MiniMax H3 | MiniMax H3 Animate | `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors`, `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`, `vae/minimax_h3_video_vae_fp16.safetensors`, `vae/minimax_h3_audio_vae_fp32.safetensors`, H3 turbo LoRA |
| Upscale | Video Upscale, H3 inline upscale | `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors`, `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors`, `vae/sol_h3_vae.safetensors`, `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors`, `seedvr2/ema_vae_fp16.safetensors` |
| Edit | Image Edit | `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors`, `vae/flux2-vae.safetensors`, `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors`, `text_encoders/qwen3-vl-4b-heretic.safetensors`, Ideogram LoRAs |
| LLM | Describe, Prompt Tools, Write, Wan timeline writer | `llm/gemstrike-gemma4.gguf` (or your chosen GGUF) and `llm/gemma-4-31B-it-mmproj.gguf` (vision projector for Describe) |

Respect each model author's license when downloading and using weights.

### Model gating audit

The Studio image manifest (`docker/models.manifest.json`) sets `url` to `null` for **every** entry. The image therefore does not download models by itself; those files are manual until a URL is supplied.

The public script manifest adds verified upstream URLs only when the remote filename matches the Studio filename. Live checks on December 26, 2026:

- Hugging Face model API `gated` field, plus an unauthenticated `HEAD` of the resolve URL. `302` means the file redirected to the CDN without a token. `401` means the download needs login or accepted terms.
- Civitai download URLs checked with an unauthenticated `HEAD`.

| Pack | File | Shipped manifest | Upstream check | Result |
| --- | --- | --- | --- | --- |
| Krea | `diffusion_models/Krea/realDream_krea2V1_nvfp4.safetensors` | `url: null` | No exact public filename found. A similarly named ungated file exists on `sinatra-rd/real-dream-krea-2` (`krea2-v1-real-dream-nvfp4.safetensors`). | Manual |
| Krea | `diffusion_models/Krea/krea2_turbo_fp8_scaled.safetensors` | `url: null` | `Comfy-Org/Krea-2`, gated=false, HEAD 302. Official `krea/Krea-2-Turbo` is gated=auto and HEAD 401, but the Comfy-Org repack is public. | Public Hugging Face |
| Krea | `text_encoders/qwen3vl_4b_fp8_scaled.safetensors` | `url: null` | `Comfy-Org/Krea-2`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `vae/qwen_image_vae.safetensors` | `url: null` | `Comfy-Org/Krea-2`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `upscale_models/4x-ClearRealityV1.pth` | `url: null` | `Kim2091/ClearRealityV1`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `ultralytics/bbox/face_yolov8m.pt` | `url: null` | `Bingsu/adetailer`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/KreaReal/ultra_real_krea2_v3.safetensors` | `url: null` | Civitai model 2462105, version 3490007, unauthenticated HEAD 401 | Civitai, token or login required |
| Krea | `loras/KreaReal/Krea_Amateur_V4.safetensors` | `url: null` | No exact public filename found | Manual |
| Krea | `loras/Krea/snofs_krea_v1_6.safetensors` | `url: null` | `Ashen3/SNOFS`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/Krea/ixkrea_v3.safetensors` | `url: null` | Custom LoRA, no public URL | Manual |
| Krea | `loras/Krea/krea2_identity_edit_v1_2.safetensors` | `url: null` | `conradlocke/krea2-identity-edit`, gated=false, HEAD 302. Civitai copy also returned 307 without a token. | Public Hugging Face |
| Krea | `loras/KreaSlider/krea2filterbypass3.safetensors` | `url: null` | `uzumix/krea2filterbypass3.safetensors`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/KreaSlider/age_krea2_loraholic.safetensors` | `url: null` | Civitai model 2533032, version 3067659, unauthenticated HEAD 401 | Civitai, token or login required |
| Anima | `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors` | `url: null` | Civitai and `darksidewalker/DaSiWa-Anima` publish related files under different names (`...obsidianArchivesV2-bf16`). No exact filename match. | Manual |
| Anima | `diffusion_models/Anima/real-dream-turbo-2-anima_bf16.safetensors` | `url: null` | No exact public filename found | Manual |
| Anima | `text_encoders/anima_baseV10_txt.safetensors` | `url: null` | `B0rghese/anima_baseV10_txt`, gated=false, HEAD 302 | Public Hugging Face |
| Anima | `vae/qwen_image_vae.safetensors` | `url: null` | Same public file as the Krea pack | Public Hugging Face |
| Anima | `loras/AnimaMine/ix_anima_v2.safetensors` | `url: null` | Custom LoRA, no public URL | Manual |
| Wan | `diffusion_models/WAN2.2/DasiwaWAN22I2V14BLightspeed_snatchkissHighV11.safetensors` | `url: null` | Civitai lists a related TrueVision fp8 filename, not this exact file | Manual |
| Wan | `diffusion_models/WAN2.2/DasiwaWAN22I2V14BLightspeed_snatchkissLowV11.safetensors` | `url: null` | Same as the high-noise file | Manual |
| Wan | `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` | `url: null` | `Comfy-Org/Wan-2.1`, gated=false, HEAD 302 | Public Hugging Face |
| Wan | `vae/wan_2.1_vae.safetensors` | `url: null` | `Comfy-Org/Wan-2.1`, gated=false, HEAD 302 | Public Hugging Face |
| Wan | optional Wan motion LoRAs in `loras/Wan2.2/` | `url: null` | No exact public download confirmed | Manual |
| MiniMax H3 | `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors` | `url: null` | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | DaSiWa MiniMax H3 Ref2VA file | `url: null` | Civitai model 2877206, version 3457966, unauthenticated HEAD 401 | Civitai, token or login required |
| MiniMax H3 | `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | `url: null` | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `text_encoders/qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors` | `url: null` | `Momoking/Qwen3-VL-32B-Heretic-MiniMax-H3-NVFP4`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_video_vae_fp16.safetensors` | `url: null` | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_video_vae_int8_convrot.safetensors` | `url: null` | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_audio_vae_fp32.safetensors` | `url: null` | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `sec/SeC-4B-fp16.safetensors` | `url: null` | `OpenIXCLab/SeC-4B` is gated=false, but it stores sharded weights, not this single filename | Manual |
| MiniMax H3 | `video_depth_anything/video_depth_anything_vits.pth` | `url: null` | `depth-anything/Video-Depth-Anything-Small`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors` | `url: null` | `LBH-123-AI/Minimax_h3_latent_Upscaler`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors` | `url: null` | `father558/H3-Open-Regenerate-2K-ComfyUI-r128`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `vae/sol_h3_vae.safetensors` | `url: null` | `Efficient-Large-Model/Sol-H3-VAE`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors` | `url: null` | `mekrod/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/ema_vae_fp16.safetensors` | `url: null` | `numz/SeedVR2_comfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors` | `url: null` | Official `ideogram-ai/Ideogram-4.6-dev-Comfy` is gated=auto and HEAD 401. Its file is named `ideogram_4.6_int8_convrot.safetensors`. | Gated upstream; place manually or download after accepting terms and renaming |
| Edit | `vae/flux2-vae.safetensors` | `url: null` | Present in gated `ideogram-ai/Ideogram-4.6-dev-Comfy` (HEAD 401). `black-forest-labs/FLUX.2-dev` is gated=auto. No ungated exact `flux2-vae.safetensors` download succeeded. | Gated upstream; manual |
| Edit | `text_encoders/qwen3-vl-4b-heretic.safetensors` | `url: null` | `DreamFast/Qwen3-VL-4b-Heretic-ComfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors` | `url: null` | Related ungated Comfy file is named `Huihui-Qwen3-VL-8B-Instruct-abliterated.safetensors` | Manual unless you rename a matching download |
| LLM | `llm/gemstrike-gemma4.gguf` | `url: null` | `UltimateIntent/GemStrike-31B-GGUF` is gated=false, but files use names such as `GemStrike-31B-Q4_K_M.gguf` | Manual; place your GemStrike GGUF under this name or set `LLAMA_MODEL_PATH` |
| LLM | `llm/gemma-4-31B-it-mmproj.gguf` | `url: null` | `google/gemma-4-31B-it-qat-q4_0-gguf`, gated=false, HEAD 302 | Public Hugging Face |

**Summary:** none of the shipped manifest entries has a download URL, so none is gated *by the manifest*. Upstream, the Ideogram 4.6 Comfy repo and the Flux2 VAE published with it are gated (`gated: auto`, HTTP 401 without a token). The official Krea 2 Turbo repo is also gated, but the Comfy-Org repack used for `krea2_turbo_fp8_scaled.safetensors` is public. Three exact Civitai files returned HTTP 401 without `CIVITAI_TOKEN`. Custom LoRAs and files with no exact public filename stay manual.


## 6. Describe prompts (optional)

The bundled Describe prompts are placeholders. To use your own, put `describe_krea.txt`, `describe_krea-real.txt`, and/or `describe_anima.txt` in `/workspace/studio_data/prompts/`. If none are found, the container log shows a warning and Describe falls back to the placeholders.

## 7. Environment variables

| Variable | Template default | Purpose |
| --- | --- | --- |
| `STUDIO_AUTH_DISABLED` | `1` | `1` turns off Studio's built-in login. Keep it `1` only when access to the pod URL is restricted to you; set `0` together with `STUDIO_REQUIRE_EMAIL` when Studio sits behind an authenticating reverse proxy. |
| `START_LLAMA_SERVER` | `auto` | `auto` starts the in-container `llama-swap` / `llama-server` when a GGUF exists under `/workspace/models/llm`. `1` forces it on, `0` disables it (use an external LLM via `LLM_BASE_URL`). |
| `DESCRIBE_PROMPT_DIR` | `/workspace/studio_data/prompts` | Folder holding your Describe system prompts. |
| `STUDIO_RUNS_DIR` | `/workspace/studio_data/runs` | Folder for Spice Up runs, kept on the volume across restarts. |
| `COMFY_EXTRA_ARGS` | `--highvram --cache-lru 20` | Extra ComfyUI flags (default tuned for 32 GB+ GPUs; set empty to disable). |
| `LLAMA_EXTRA_ARGS` | empty | Extra `llama-server` flags. |
| `STUDIO_DATA_DIR` | `/workspace/studio_data` | Studio settings and data. |
| `MODELS_DIR` | `/workspace/models` | Model root. |
| `COMFY_OUTPUT_DIR` / `STUDIO_OUTPUT_DIR` | `/workspace/output` / `/workspace/output/studio` | Output folders. |
| `STUDIO_DISABLE_CHARACTER_SWAP` | `1` | Character Swap is not included in the public image; leave this at `1`. |
| `ENABLE_*` | `0` | Optional startup model manifest checks per pack. |
| `HF_TOKEN` / `CIVITAI_TOKEN` | empty | Optional tokens for the volume bootstrap script. `HF_TOKEN` is sent as a Bearer token for Hugging Face. `CIVITAI_TOKEN` is sent for Civitai downloads. Never logged. |

## 8. Launch from the template

1. Open **[Deploy on RunPod](RUNPOD_TEMPLATE_URL_HERE)**, or create a template manually with:
   - **Container Image:** `ghcr.io/ixalondarkstone/ixalon-studio:latest`
   - **Container Disk:** 40 GB
   - **Volume:** your Network Volume, **mount path `/workspace`**
   - **Expose HTTP Ports:** `8790`
   - **Environment variables:** as in the table above
2. Select a GPU from section 1 and deploy.
3. Wait for the image to pull and the services to start. Check the pod logs for `[start] Launching` lines for ComfyUI, `llama-swap`, and Studio.

Each service is supervised: if ComfyUI or `llama-swap` exits unexpectedly it is restarted with a short backoff instead of stopping the whole container.

## 9. Open Studio

Open the pod's HTTP service for port 8790:

```text
https://<pod-id>-8790.proxy.runpod.net
```

The RunPod proxy URL is reachable by anyone who knows it unless you restrict access. Treat the pod ID as sensitive, and stop or terminate pods you are not using.

## 10. Post-boot verification checklist

- [ ] `https://<pod-id>-8790.proxy.runpod.net/api/health` returns `{"ok":true}`.
- [ ] `/api/status` shows ComfyUI up, and VRAM totals match the GPU.
- [ ] The header shows live VRAM and LLM status; **Free VRAM** returns successfully.
- [ ] Settings → Workflows lists no missing models for the features you installed.
- [ ] If you use Describe or Write: `/api/status` shows the LLM online, and the log has no placeholder-prompt warning (unless you intend to use placeholders).
- [ ] Run one Krea 2 Generate and confirm the image appears in Library.
- [ ] Run one Describe on that image.
- [ ] Run one short Wan 2.2 or MiniMax H3 animation.
- [ ] Download a Library selection as ZIP before stopping the pod if you want a local copy.

## Stopping and data

Outputs, settings, runs, and prompts on the Network Volume persist after the pod is stopped or terminated. Anything written outside `/workspace` is lost when the pod is terminated.
