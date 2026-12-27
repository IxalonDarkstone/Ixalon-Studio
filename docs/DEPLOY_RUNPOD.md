# Deploy Ixalon Studio on RunPod

This guide deploys the all-in-one Ixalon Studio GPU image on a RunPod pod. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image**; they live on a RunPod Network Volume mounted at `/workspace`.

> Template link: [Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p).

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
2. Size: **300 GB or more** if you install all model packs (the full set is about 240 GB) (Krea, Anima, Wan, MiniMax H3, upscalers, edit models, and the LLM). Smaller is fine if you only use some features.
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

### Before running: accept gated model terms and set API keys

Most files download without any key. Two groups need one:

1. **Gated Hugging Face (Image Edit only).** Sign in to Hugging Face and accept the terms on [ideogram-ai/Ideogram-4.6-dev-Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy). This covers both `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors` and `vae/flux2-vae.safetensors`. Then create a **read** token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) and pass it as `HF_TOKEN`.
2. **Civitai.** Civitai downloads need a signed-in account. Create an API key at [civitai.com/user/account](https://civitai.com/user/account) (API Keys) and pass it as `CIVITAI_TOKEN`. This covers the Wan 2.2 SnatchKiss v11 models, the Wan motion LoRAs, the DaSiWa MiniMax H3 Ref2VA model, `ultra_real_krea2_v3`, and `age_krea2_loraholic`.

Pass the keys as environment variables or flags (the values are never printed):

```bash
HF_TOKEN=hf_xxx CIVITAI_TOKEN=xxx python3 setup_runpod_volume.py --workspace /workspace --all
python3 setup_runpod_volume.py --workspace /workspace --all --hf-token hf_xxx --civitai-token xxx
```

If a selected pack needs a key that is missing, the script prints a **Pre-flight Gated / Auth Checklist** with the exact terms pages to accept first, where to create each key, and how to pass it. On an interactive terminal (not with `--dry-run`) it then offers a hidden prompt for each missing key; press Enter to skip. Public files still download when a key is skipped, and the files that need it fail with HTTP 401/403 so you can rerun after setting the key. Already-downloaded files are skipped, so reruns only fetch what is missing.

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
| `--hf-token TOKEN` | Hugging Face read token for gated repos. Default is the `HF_TOKEN` environment variable. |
| `--civitai-token KEY` | Civitai API key for Civitai downloads. Default is the `CIVITAI_TOKEN` environment variable. |

With no `--group` and no `--all`, an interactive terminal asks which groups to download. If stdin is not a terminal, the script selects all groups.

Preview first:

```bash
python3 setup_runpod_volume.py --workspace /workspace --all --dry-run
```

Files marked `[manual]` have no download URL. Copy those from your own model store into the printed path under `/workspace/models/`. When the upstream filename differs from the Studio filename, the script saves the download under the Studio filename.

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
| Anima | Generate (Anima Turbo) | `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors`, `text_encoders/anima_baseV10_txt.safetensors`, `vae/qwen_image_vae.safetensors` |
| Wan | Wan 2.2 I2V | `diffusion_models/WAN2.2/DasiwaWAN22I2V14BLightspeed_snatchkissHighV11.safetensors` and `...snatchkissLowV11.safetensors`, `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `vae/wan_2.1_vae.safetensors`, and high/low LoRA pairs in `loras/Wan2.2/`: `SmoothXXXAnimation_*`, `DaSiWa_Wan22_*_Deepthroat_v11`, `cun1l1ngus-I2V-106epoc-*`, and `Sensual_fingering_v1_*` |
| MiniMax H3 | MiniMax H3 Animate | `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors`, `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`, `vae/minimax_h3_video_vae_fp16.safetensors`, `vae/minimax_h3_audio_vae_fp32.safetensors`, H3 turbo LoRA |
| Upscale | Video Upscale, H3 inline upscale | `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors`, `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors`, `vae/sol_h3_vae.safetensors`, `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors`, `seedvr2/ema_vae_fp16.safetensors` |
| Edit | Image Edit | `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors`, `vae/flux2-vae.safetensors`, `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors`, `text_encoders/qwen3-vl-4b-heretic.safetensors`, Ideogram LoRAs |
| LLM | Describe, Prompt Tools, Write, Wan timeline writer | `llm/gemstrike-gemma4.gguf` (GemStrike 31B Q4_K_M, or your chosen GGUF via `LLAMA_MODEL_PATH`) and `llm/gemma-4-31B-it-mmproj.gguf` (vision projector for Describe) |

Respect each model author's license when downloading and using weights.

### Model gating audit

The Studio image manifest (`docker/models.manifest.json`) sets `url` to `null` for **every** entry. The image therefore does not download models by itself. The bootstrap manifest in this repository, `scripts/models.manifest.json`, adds verified upstream URLs, and the bootstrap script saves each download under the Studio filename even when the upstream filename differs.

Live checks on December 26, 2026:

- Hugging Face model API `gated` field, plus an unauthenticated `HEAD` of the resolve URL. `302` means the file redirected to the CDN without a token. `401` means the download needs login or accepted terms.
- Civitai model and version API responses confirmed each model id, version id, and upstream filename. Unauthenticated requests to each Civitai download URL returned `401`, so `CIVITAI_TOKEN` is required.

Dropped from the public manifest: the custom Ixalon LoRAs, `sec/SeC-4B-fp16.safetensors` and `video_depth_anything/video_depth_anything_vits.pth` (only used by Character Swap, which is not in the public image), and `diffusion_models/Anima/real-dream-turbo-2-anima_bf16.safetensors`.

| Pack | File | Bootstrap manifest | Upstream check | Result |
| --- | --- | --- | --- | --- |
| Krea | `diffusion_models/Krea/realDream_krea2V1_nvfp4.safetensors` | Hugging Face download | `sinatra-rd/real-dream-krea-2`, `krea2-v1-real-dream-nvfp4.safetensors`, gated=false, HEAD 302; saved under the Studio filename | Public Hugging Face |
| Krea | `diffusion_models/Krea/krea2_turbo_fp8_scaled.safetensors` | Hugging Face download | `Comfy-Org/Krea-2`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `text_encoders/qwen3vl_4b_fp8_scaled.safetensors` | Hugging Face download | `Comfy-Org/Krea-2`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `vae/qwen_image_vae.safetensors` | Hugging Face download | `Comfy-Org/Krea-2`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `upscale_models/4x-ClearRealityV1.pth` | Hugging Face download | `Kim2091/ClearRealityV1`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `ultralytics/bbox/face_yolov8m.pt` | Hugging Face download | `Bingsu/adetailer`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/KreaReal/ultra_real_krea2_v3.safetensors` | Civitai download | Civitai model 2462105, version 3490007, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/Krea/snofs_krea_v1_6.safetensors` | Hugging Face download | `Ashen3/SNOFS`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/Krea/krea2_identity_edit_v1_2.safetensors` | Hugging Face download | `conradlocke/krea2-identity-edit`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/KreaSlider/krea2filterbypass3.safetensors` | Hugging Face download | `uzumix/krea2filterbypass3.safetensors`, gated=false, HEAD 302 | Public Hugging Face |
| Krea | `loras/KreaSlider/age_krea2_loraholic.safetensors` | Civitai download | Civitai model 2533032, version 3067659, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Anima | `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors` | Hugging Face download | `darksidewalker/DaSiWa-Anima`, `Non-Distilled/dasiwaAnima_obsidianArchivesV2-bf16.safetensors`, gated=false, HEAD 302; saved under the Studio filename | Public Hugging Face |
| Anima | `text_encoders/anima_baseV10_txt.safetensors` | Hugging Face download | `B0rghese/anima_baseV10_txt`, gated=false, HEAD 302 | Public Hugging Face |
| Wan | `diffusion_models/WAN2.2/DasiwaWAN22I2V14BLightspeed_snatchkissHighV11.safetensors` | Civitai download | Civitai model 1981116 (DaSiWa WAN 2.2 I2V 14B Lightspeed), version 2953474 SnatchKiss High v11, primary fp8 file, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `diffusion_models/WAN2.2/DasiwaWAN22I2V14BLightspeed_snatchkissLowV11.safetensors` | Civitai download | Civitai model 1981116 (DaSiWa WAN 2.2 I2V 14B Lightspeed), version 2953485 SnatchKiss Low v11, primary fp8 file, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` | Hugging Face download | `Comfy-Org/Wan-2.1`, gated=false, HEAD 302 | Public Hugging Face |
| Wan | `vae/wan_2.1_vae.safetensors` | Hugging Face download | `Comfy-Org/Wan-2.1`, gated=false, HEAD 302 | Public Hugging Face |
| Wan | `loras/Wan2.2/DaSiWa_Wan22_High_Deepthroat_v11.safetensors` | Civitai download | Civitai model 2168276 (DaSiWa Deepthroat blowjob WAN 2.2), version 2441730 High v1.1, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/DaSiWa_Wan22_Low_Deepthroat_v11.safetensors` | Civitai download | Civitai model 2168276 (DaSiWa Deepthroat blowjob WAN 2.2), version 2445044 Low v1.1, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/SmoothXXXAnimation_High.safetensors` | Civitai download | Civitai model 2040641 (SmoothMix Animations WAN 2.2), version 2376136 XXX Animations High, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/SmoothXXXAnimation_Low.safetensors` | Civitai download | Civitai model 2040641 (SmoothMix Animations WAN 2.2), version 2376143 XXX Animations Low, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/cun1l1ngus-I2V-106epoc-high.safetensors` | Civitai download | Civitai model 1954774 (K3NK Cunnilingus Wan2.2 I2V), version 2212384 High Noise v1.0, upstream file `wan22-cunilingus-I2V-106epoc-high.safetensors`, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/cun1l1ngus-I2V-106epoc--low.safetensors` | Civitai download | Civitai model 1954774 (K3NK Cunnilingus Wan2.2 I2V), version 2212394 Low Noise v1.0, upstream file `wan22-cunilingus-I2V-72epoc-low.safetensors`, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/Sensual_fingering_v1_high_noise.safetensors` | Civitai download | Civitai model 1952032 (Perfect Fingering Wan 2.2 I2V), version 2209275 HIGH v1.0, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| Wan | `loras/Wan2.2/Sensual_fingering_v1_low_noise.safetensors` | Civitai download | Civitai model 1952032 (Perfect Fingering Wan 2.2 I2V), version 2209481 LOW v1.0, exact filename, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| MiniMax H3 | `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors` | Hugging Face download | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `diffusion_models/MinimaxH3/dasiwa_minimax_h3_ref2va_v5xs_pruned_graviton_int8_row-wise_convrot_runtime_mixed.safetensors` | Civitai download | Civitai model 2877206, version 3457966, unauthenticated request 401 | Civitai, `CIVITAI_TOKEN` required |
| MiniMax H3 | `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | Hugging Face download | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `text_encoders/qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors` | Hugging Face download | `Momoking/Qwen3-VL-32B-Heretic-MiniMax-H3-NVFP4`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_video_vae_fp16.safetensors` | Hugging Face download | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_video_vae_int8_convrot.safetensors` | Hugging Face download | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| MiniMax H3 | `vae/minimax_h3_audio_vae_fp32.safetensors` | Hugging Face download | `Comfy-Org/MiniMax-H3`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors` | Hugging Face download | `LBH-123-AI/Minimax_h3_latent_Upscaler`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors` | Hugging Face download | `father558/H3-Open-Regenerate-2K-ComfyUI-r128`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `vae/sol_h3_vae.safetensors` | Hugging Face download | `Efficient-Large-Model/Sol-H3-VAE`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors` | Hugging Face download | `mekrod/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/ema_vae_fp16.safetensors` | Hugging Face download | `numz/SeedVR2_comfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors` | Hugging Face download | `ideogram-ai/Ideogram-4.6-dev-Comfy`, `diffusion_models/ideogram_4.6_int8_convrot.safetensors`, gated=auto, HEAD 401; saved under the Studio filename | Gated Hugging Face (`HF_TOKEN` after accepting terms) |
| Edit | `vae/flux2-vae.safetensors` | Hugging Face download | `ideogram-ai/Ideogram-4.6-dev-Comfy`, `vae/flux2-vae.safetensors`, gated=auto, HEAD 401 | Gated Hugging Face (`HF_TOKEN` after accepting terms) |
| Edit | `text_encoders/qwen3-vl-4b-heretic.safetensors` | Hugging Face download | `DreamFast/Qwen3-VL-4b-Heretic-ComfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors` | Hugging Face download | `Aragduhl/Huihui-Qwen3-VL-8B-Instruct-abliterated-comfy`, single-file ComfyUI merge of `huihui-ai/Huihui-Qwen3-VL-8B-Instruct-abliterated`, gated=false, HEAD 302; saved under the Studio filename | Public Hugging Face |
| LLM | `llm/gemstrike-gemma4.gguf` | Hugging Face download | `UltimateIntent/GemStrike-31B-GGUF`, `GemStrike-31B-Q4_K_M.gguf`, gated=false, HEAD 302; saved as `llm/gemstrike-gemma4.gguf` | Public Hugging Face |
| LLM | `llm/gemma-4-31B-it-mmproj.gguf` | Hugging Face download | `google/gemma-4-31B-it-qat-q4_0-gguf`, gated=false, HEAD 302 | Public Hugging Face |

**Summary:** All 43 unique model files are downloaded automatically by `scripts/setup_runpod_volume.py` (0 manual downloads). Of those, 2 are gated on Hugging Face and need `HF_TOKEN` after accepting the Ideogram terms, and 13 are Civitai downloads that need `CIVITAI_TOKEN`. Everything else is public Hugging Face.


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
| `MODELS_LOCATION` | `auto` | `auto` uses `/workspace-global/models` when a Global Volume is attached at `/workspace-global`, otherwise `/workspace/models`. `global` or `workspace` forces one. A `MODELS_DIR` other than `/workspace/models` overrides this. |
| `COMFY_OUTPUT_DIR` / `STUDIO_OUTPUT_DIR` | `/workspace/output` / `/workspace/output/studio` | Output folders. |
| `STUDIO_DISABLE_CHARACTER_SWAP` | `1` | Character Swap is not included in the public image; leave this at `1`. |
| `ENABLE_*` | `0` | Optional startup model manifest checks per pack. |
| `HF_TOKEN` / `CIVITAI_TOKEN` | empty | Optional tokens for the volume bootstrap script. `HF_TOKEN` is sent as a Bearer token for Hugging Face. `CIVITAI_TOKEN` is sent for Civitai downloads. Never logged. |

## 8. Launch from the template

1. Open **[Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p)**, or create a template manually with:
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

## Global Volume (deploy anywhere)

A regional Network Volume ties your pods to one datacenter. A RunPod **Global Volume** is region-independent: it mounts at `/workspace-global` in any datacenter, so you can launch wherever a 32 GB+ GPU (for example an RTX 5090) is free. Global Volumes are object-backed and tuned for reads, which suits model weights.

- **Models go on the Global Volume** under `/workspace-global/models/`. With the default `MODELS_LOCATION=auto`, the container uses `/workspace-global/models` whenever `/workspace-global` is attached, and `/workspace/models` otherwise. The pod log prints `[start] Model root: ...` with the choice. ComfyUI, `llama-swap` / `llama-server` (`llm/`), and the `ENABLE_*` pack downloader all use that folder.
- **Studio data stays on `/workspace`**: settings, the Library index, SQLite data, runs, Describe prompts, outputs, and ComfyUI temp/user folders. Global Volumes have no file locking or atomic renames, so they are not used for data that is written constantly. Keep a pod volume disk or a small Network Volume at `/workspace` for this.
- **Cost:** the first 100 GB of a Global Volume are free, then about $0.09 per GB per month, plus small request fees. The full model set is about 240 GB.
- **Speed:** the first load of each model is slower than from a regional Network Volume, because the file is read over the network from object storage. Later loads in the same session benefit from caching.

Setup:

1. Create a Global Volume in **Storage**. It has no fixed size; it grows with what you store (the full model set is about 240 GB).
2. Deploy the template and, under **Persistent storage**, click **Add volume** and pick the Global Volume.
3. **Change its mount path to `/workspace-global`.** RunPod defaults it to `/workspace`; click the pencil icon next to the path and edit it. If the Global Volume is left on `/workspace`, Studio's database and run history land on object storage and will misbehave.
4. Set the pod's own volume disk (mounted at `/workspace`) to about **50 GB** for settings, runs, and outputs. Skip the regional Network Volume, since it would pin the pod to one datacenter. The pod volume survives stopping the pod but is deleted with it, so download outputs you want to keep first.
5. Leave `MODELS_LOCATION=auto`. Set `MODELS_LOCATION=global` or `MODELS_LOCATION=workspace` to force a location, or set `MODELS_DIR` to a custom path (any value other than `/workspace/models` wins over `MODELS_LOCATION`).
6. Populate the models from a pod that has the Global Volume attached, either by enabling the `ENABLE_*` packs (the startup downloader writes to the resolved model root) or with the bootstrap script:

```bash
python3 setup_runpod_volume.py --workspace /workspace --models-dir /workspace-global/models --all
```

The downloaders are safe on object storage: they write to the final filename or copy a finished `.part` file into place instead of relying on rename, and they skip files that already exist and have no partial-download marker, so restarts do not download again.

**When to choose a regional Network Volume instead:** you always launch in the same region and that region usually has your GPU available, you want the fastest model loads, or you want one volume that holds both models and Studio data. Use a Global Volume when GPU availability across regions matters more than first-load speed.

## Stopping and data

Outputs, settings, runs, and prompts on the Network Volume persist after the pod is stopped or terminated. Anything written outside `/workspace` is lost when the pod is terminated.
