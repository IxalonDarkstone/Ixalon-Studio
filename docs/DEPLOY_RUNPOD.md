# Deploy Ixalon Studio on RunPod

This guide deploys the all-in-one Ixalon Studio GPU image on a RunPod pod. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image.** On first boot the pod downloads **every model pack** (Krea, Anima, Wan 2.2, MiniMax H3, upscalers, Image Edit, and the local LLM), about 245 to 250 GB in total. You deploy once and wait; there is nothing to edit or switch on afterwards.

> Deploy link: [Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p) (template **Ixalon Studio**, `uty91nebu1`). New to RunPod? [Sign up for RunPod](https://runpod.io?ref=6hkhj57p).

> No GPUs available on RunPod? Use the same image on Vast.ai: **[Deploy Ixalon Studio on Vast.ai](DEPLOY_VAST.md)**.

## One-pass setup

### 1. Sign up for RunPod

New to RunPod? [Sign up for RunPod](https://runpod.io?ref=6hkhj57p) and add a few dollars of credit under Billing. Already have an account? Skip to step 2.

### 2. Tokens (have them ready; enter them in Studio after it starts)

Get your tokens right after signing in, before you open the deploy link. The simplest way to give them to Studio is **Settings > Connections > Model download tokens** once Studio is open: paste the **Hugging Face token** and the **Civitai token** and click **Save** for each. They are stored on the pod's volume under the Studio data folder, survive a stop and start, and are only ever shown masked. Queued and later downloads use a newly saved token right away, with no restart.

1. **Accept the Ideogram license.** Sign in to Hugging Face and accept the terms on [ideogram-ai/Ideogram-4.6-dev-Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy). Image Edit uses these files. Then create a **read** token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
2. **Create a Civitai API key** at [civitai.com/user/account](https://civitai.com/user/account) (API Keys). The Wan 2.2 SnatchKiss models, the Wan motion LoRAs, the DaSiWa MiniMax H3 model, and two Krea LoRAs come from Civitai.
3. **Optional: create two RunPod secrets** in the RunPod console (Secrets):
   - `hf_token`: your Hugging Face read token.
   - `civitai_token`: your Civitai API key.

   The template already points `HF_TOKEN` and `CIVITAI_TOKEN` at these secrets with `{{ RUNPOD_SECRET_hf_token }}` and `{{ RUNPOD_SECRET_civitai_token }}`, so you never type a token into the pod settings. Use exactly these two names.

A non-empty environment variable takes priority over a token saved in Settings. If neither is set, Studio still starts. The files that need that token are skipped, and the end-of-download summary in the pod log lists each skipped file and why. Create the secret and restart the pod to fetch them; files already downloaded are kept.

### 3. Open the deploy link and pick a GPU

Open **[Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p)** and pick a GPU with **32 GB of VRAM or more**. The **RTX 5090** is recommended. See [choosing a GPU](#reference-choosing-a-gpu) for the alternatives.

### 4. Storage

Pick one:

- **Global Volume (recommended, works in any datacenter).** Create one in **Storage** first. On the deploy page, under persistent storage, attach it and set its mount path to **`/workspace-global`** (RunPod defaults it to `/workspace`; use the pencil icon next to the path). Plan for about **300 GB** of stored models for the full set. The first 100 GB are free, then about $0.09 per GB per month. RunPod may warn that **"Nothing mounted at the template's path"** and recommend 300 GB at `/workspace`. **That warning is expected when you use a Global Volume**; the models go to `/workspace-global/models`.
- **Network Volume.** Attach a **300 GB** Network Volume at **`/workspace`**. It holds both models and Studio data, and it pins the pod to that volume's region.

With a Global Volume, Studio data (settings, Library, runs, outputs) lives on the pod's 40 GB container disk at `/workspace`, because the new deploy page has no separate pod volume. That disk is wiped when the pod is stopped or restarted, so download outputs you want to keep (Library ZIP) first. Models on the Global Volume are kept.

### 5. Deploy and wait

1. Click **Deploy**. Do not edit environment variables: every model pack is on by default, and `MODELS_LOCATION=auto` picks the right model folder.
2. Open the pod's **logs**. You should see:
   - `[start] [...] Ixalon Studio container starting`
   - `[start] Model root: /workspace-global/models` (Global Volume) or `/workspace/models` (Network Volume)
   - `[models] [...] pack <name> finished` as each pack completes
   - `[models] ===== download summary =====`, which lists anything skipped or failed
   - `[start] [...] Studio is ready on port 8790` and `Total elapsed from container start to Studio ready: ...`
3. The first boot downloads about 245 to 250 GB. Expect roughly **30 to 90 minutes**, depending on download speed; later starts skip files that are already there and take a few minutes.
4. Open the pod's HTTP service on port **8790**: `https://<pod-id>-8790.proxy.runpod.net`.

The RunPod proxy URL is reachable by anyone who knows it unless you restrict access. Treat the pod ID as sensitive, and stop or terminate pods you are not using.

## After first boot

- [ ] `https://<pod-id>-8790.proxy.runpod.net/api/health` returns `{"ok":true}`.
- [ ] The download summary in the log says `All enabled model files are present.`
- [ ] Settings → Workflows lists no missing models.
- [ ] Run one Krea 2 Generate and confirm the image appears in Library.
- [ ] Run one Describe on that image.
- [ ] Run one short Wan 2.2 or MiniMax H3 animation.


This guide deploys the all-in-one Ixalon Studio GPU image on a RunPod pod. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image**; they live on a RunPod Network Volume mounted at `/workspace`.

> Template link: [Deploy on RunPod](https://console.runpod.io/deploy?template=uty91nebu1&ref=6hkhj57p).

## Reference: choosing a GPU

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

## Reference: model checklist by feature

| Pack | Needed for | Files under the model root |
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

The image manifest and this repository's `scripts/models.manifest.json` are the same list, with verified upstream URLs. The startup downloader in the image and the optional bootstrap script both save each download under the Studio filename even when the upstream filename differs. Model paths below are relative to the model root: `/workspace-global/models/` with a Global Volume, or `/workspace/models/` with a Network Volume.

Live checks on December 26, 2026:

- Hugging Face model API `gated` field, plus an unauthenticated `HEAD` of the resolve URL. `302` means the file redirected to the CDN without a token. `401` means the download needs login or accepted terms.
- Civitai model and version API responses confirmed each model id, version id, and upstream filename. Unauthenticated requests to each Civitai download URL returned `401`, so `CIVITAI_TOKEN` is required.

Not in the public manifest: private LoRAs, meaning any LoRA in a folder whose name contains "mine" (for example `AnimaMine2`), any LoRA whose filename starts with "ix", and any LoRA in the `KreaChar` folder; `sec/SeC-4B-fp16.safetensors` and `video_depth_anything/video_depth_anything_vits.pth` (only used by Character Swap, which is not in the public image); and `KreaReal/Krea_Amateur_V4`, a public LoRA with no public download found. Public-image mode hides those LoRAs.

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
| Krea | `loras/KreaNew/NIJI_MAGIC_v1.safetensors` | Civitai download | Civitai model 2875326, version 3249126 (Krea 2), used by the Krea Anime style | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/KreaReal/Verite_realism.safetensors` | Civitai download | Civitai model 2725430, version 3431552 (Krea 2, primary file `Verite_realism.safetensors`), used by the Krea Anime style | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/KreaSlider/penis_size_krea2_v2_loraholic.safetensors` | Civitai download | Civitai penis size slider (model 2687793, version 3154138, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/KreaSlider/wetness_krea2_loraholic.safetensors` | Civitai download | Civitai wetness slider (model 2738333, version 3079282, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/KreaConcept/m99_labiaplasty_pussy_8a_krea2.safetensors` | Civitai download | Civitai labiaplasty (model 112299, version 3168285, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/KreaSlider/penis_girth_krea2_loraholic.safetensors` | Civitai download | Civitai penis girth slider (model 2788500, version 3142123, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/Krea/lezpovlicking_v1.safetensors` | Civitai download | Civitai lez pov licking (model 2789427, version 3143279, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `loras/Krea/snofs_krea_v1_4.safetensors` | Civitai download | Civitai SNOFS Krea v1.4 (model 1972981, version 3290120, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Krea | `vae/Wan2_1_VAE_bf16.safetensors` | Hugging Face download | Hugging Face Kijai/WanVideo_comfy (Wan2_1_VAE_bf16.safetensors, SHA256 matches the local file) | Public Hugging Face |
| Anima | `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors` | Hugging Face download | `darksidewalker/DaSiWa-Anima`, `Non-Distilled/dasiwaAnima_obsidianArchivesV2-bf16.safetensors`, gated=false, HEAD 302; saved under the Studio filename | Public Hugging Face |
| Anima | `text_encoders/anima_baseV10_txt.safetensors` | Hugging Face download | `B0rghese/anima_baseV10_txt`, gated=false, HEAD 302 | Public Hugging Face |
| Anima | `diffusion_models/Anima/real-dream-turbo-2-anima_bf16.safetensors` | Civitai download | Civitai Real Dream, Anima Turbo V2 (model 153568, version 3033370, Anima; SHA256 matches the local file) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/AnimaSlider/MatureFemaleSliderAnima.safetensors` | Civitai download | Civitai Mature Female Slider Anima (model 2118055, version 2979797, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/AnimaHentai/Hentai_Studio_Quality_Anima-step00001300.safetensors` | Civitai download | Civitai Hentai Studio Quality Anima (model 1459030, version 2814440, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/BuAnime_NSFW_Style_Anima_BuAnimeV2.safetensors` | Civitai download | Civitai BuAnime NSFW Style Anima (model 2645819, version 3301514, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/NM_Style_Inker_comics_v2.safetensors` | Civitai download | Civitai NM Style Inker comics (model 2822638, version 3184095, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/NM_Style_Sciamano240.safetensors` | Civitai download | Civitai NM Style Sciamano (model 2840729, version 3206698, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/SmoothPaintMix Anima.safetensors` | Civitai download | Civitai SmoothPaintMix Anima (model 2556842, version 3351520, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/TPG_ANIMA_PrettyStyleLora_02.safetensors` | Civitai download | Civitai TPG Anima Pretty Style (model 2932718, version 3319432, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/dreamy_hentai_v3.safetensors` | Civitai download | Civitai Dreamy Hentai v3 (model 2677763, version 3295957, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Anima/Melkor_Mancin_Style_V6_20_Anima.safetensors` | Hugging Face download | Hugging Face Holynou/Melkor_Mancin_Style_V6_20_Anima (Melkor_Mancin_Style_V6_20_Anima.safetensors, SHA256 matches the local file) | Public Hugging Face |
| Anima | `loras/Animareal/Hyperrealistic_Anima.safetensors` | Civitai download | Civitai Hyperrealistic Anima (model 626603, version 3047431, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Animareal/Realistic_studio_Anima_epoch_9.safetensors` | Civitai download | Civitai Realistic studio Anima (model 1426727, version 3104521, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Animareal/lenovo_ultrareal_anima_base1.safetensors` | Civitai download | Civitai Lenovo UltraReal Anima (model 1662740, version 2973386, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Animareal/realistic-anima-nikastyle-anima-base-epoch-08.safetensors` | Civitai download | Civitai Nika style realistic Anima (model 1426727, version 3416267, Anima) | Civitai, `CIVITAI_TOKEN` required |
| Anima | `loras/Animareal/realistic_dim128_rd_anima_baseV1_0.safetensors` | Civitai download | Civitai realistic dim128 Anima (model 2841972, version 3209483, Anima) | Civitai, `CIVITAI_TOKEN` required |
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
| MiniMax H3 | `loras/minimax_h3_fl2v_turbo_4step_v1.1_768p_comfyui_bf16.safetensors` | Civitai download | Civitai MiniMax H3 turbo 4-step (model 2837571, version 3275758, MiniMax H3) | Civitai, `CIVITAI_TOKEN` required |
| MiniMax H3 | `loras/minimax-h3/MysticXXX_MMH3-V4.safetensors` | Civitai download | Civitai MysticXXX MMH3 V4 (model 2856467, version 3266628, MiniMax H3; primary file MysticXXX_MMH3-V4.safetensors) | Civitai, `CIVITAI_TOKEN` required |
| Upscale | `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors` | Hugging Face download | `LBH-123-AI/Minimax_h3_latent_Upscaler`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors` | Hugging Face download | `father558/H3-Open-Regenerate-2K-ComfyUI-r128`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `vae/sol_h3_vae.safetensors` | Hugging Face download | `Efficient-Large-Model/Sol-H3-VAE`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors` | Hugging Face download | `mekrod/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16`, gated=false, HEAD 302 | Public Hugging Face |
| Upscale | `seedvr2/ema_vae_fp16.safetensors` | Hugging Face download | `numz/SeedVR2_comfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors` | Hugging Face download | `ideogram-ai/Ideogram-4.6-dev-Comfy`, `diffusion_models/ideogram_4.6_int8_convrot.safetensors`, gated=auto, HEAD 401; saved under the Studio filename | Gated Hugging Face (`HF_TOKEN` after accepting terms) |
| Edit | `vae/flux2-vae.safetensors` | Hugging Face download | `ideogram-ai/Ideogram-4.6-dev-Comfy`, `vae/flux2-vae.safetensors`, gated=auto, HEAD 401 | Gated Hugging Face (`HF_TOKEN` after accepting terms) |
| Edit | `text_encoders/qwen3-vl-4b-heretic.safetensors` | Hugging Face download | `DreamFast/Qwen3-VL-4b-Heretic-ComfyUI`, gated=false, HEAD 302 | Public Hugging Face |
| Edit | `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors` | Hugging Face download | `Aragduhl/Huihui-Qwen3-VL-8B-Instruct-abliterated-comfy`, single-file ComfyUI merge of `huihui-ai/Huihui-Qwen3-VL-8B-Instruct-abliterated`, gated=false, HEAD 302; saved under the Studio filename | Public Hugging Face |
| Edit | `loras/qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors` | Civitai download | Civitai Ideogram 4.6 magic prompt LoRA (model 3079137, version 3510147, Ideogram 4.0; fileId 3425440 because the primary file is the INT8 checkpoint) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/ID46dev_NB3_000001400.safetensors` | Hugging Face download | Hugging Face rdg0409/ideogram-4.6-dev-skin-texture-lora (ID46dev_NB3_000001400.safetensors, SHA256 matches the local file) | Public Hugging Face |
| Edit | `loras/ideogram/2step.safetensors` | Hugging Face download | Hugging Face linoyts/Ideogram-4.6-dev-DMD2-2steps (pytorch_lora_weights.safetensors, SHA256 matches the local file) | Public Hugging Face |
| Edit | `loras/ideogram/snofs_ideogram_v1_1.safetensors` | Civitai download | Civitai SNOFS Ideogram v1.1 (model 2781404, version 3132574) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/ideogram/Realism_Engine_Ideogram_4_6_V1.safetensors` | Civitai download | Civitai Realism Engine Ideogram 4.6 (model 2688234, version 3511413) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/Krea/QuadView_krea2_v1.safetensors` | Civitai download | Civitai Krea 2 - 4 Views (model 2764727, version 3184635, Krea 2; primary file krea2_4panel.safetensors, SHA256 matches the local file) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/KreaSlider/snofs_photoSlider_000000200.safetensors` | Civitai download | Civitai SNOFS photo slider (model 2823820, version 3185533, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/KreaReal/Best Skin V1.safetensors` | Civitai download | Civitai Best Skin V1 (model 2841485, version 3207642, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/KreaConcept/kr2_slider_hair-conditioner_b.safetensors` | Civitai download | Civitai hair conditioner slider (model 2993149, version 3394315, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| Edit | `loras/KreaSlider/vellusHairPeachFuzz_v1.safetensors` | Civitai download | Civitai vellus hair peach fuzz (model 3032176, version 3444830, Krea 2) | Civitai, `CIVITAI_TOKEN` required |
| LLM | `llm/gemstrike-gemma4.gguf` | Hugging Face download | `UltimateIntent/GemStrike-31B-GGUF`, `GemStrike-31B-Q4_K_M.gguf`, gated=false, HEAD 302; saved as `llm/gemstrike-gemma4.gguf` | Public Hugging Face |
| LLM | `llm/gemma-4-31B-it-mmproj.gguf` | Hugging Face download | `google/gemma-4-31B-it-qat-q4_0-gguf`, gated=false, HEAD 302 | Public Hugging Face |

**Summary:** All 43 unique model files are downloaded automatically by `scripts/setup_runpod_volume.py` (0 manual downloads). Of those, 2 are gated on Hugging Face and need `HF_TOKEN` after accepting the Ideogram terms, and 13 are Civitai downloads that need `CIVITAI_TOKEN`. Everything else is public Hugging Face.

## Reference: storage layout

```text
<model root>/                # /workspace-global/models (Global Volume) or /workspace/models (Network Volume)
├── diffusion_models/
├── text_encoders/
├── vae/
├── loras/
├── upscale_models/
├── latent_upscale_models/
├── seedvr2/
├── ultralytics/bbox/
└── llm/                     # GGUF writer/vision model + mmproj

/workspace/                  # Studio data (container disk with a Global Volume, or the Network Volume)
├── output/                  # ComfyUI outputs; Studio outputs under output/studio
│   └── studio/
├── studio_data/             # Studio settings, Library index, uploads, jobs
│   ├── prompts/             # optional describe_*.txt system prompts (DESCRIBE_PROMPT_DIR)
│   ├── runs/                # Spice Up runs (STUDIO_RUNS_DIR)
│   └── watermark.png
└── extra_custom_nodes/      # optional: extra custom node folders linked at startup
```

Studio creates the folders it needs on first boot.

## Reference: environment variables

You do not need to change any of these for a normal deploy.

| Variable | Template default | Purpose |
| --- | --- | --- |
| `ENABLE_KREA`, `ENABLE_ANIMA`, `ENABLE_WAN`, `ENABLE_MMH3`, `ENABLE_UPSCALE`, `ENABLE_EDIT`, `ENABLE_LLM` | `1` | Every pack downloads on first boot. Set one to `0` only if you deliberately want to leave that pack out. An unset or empty flag counts as on. |
| `HF_TOKEN` | `{{ RUNPOD_SECRET_hf_token }}` | Hugging Face read token for the gated Ideogram files, read from the RunPod secret `hf_token`. Never logged. |
| `CIVITAI_TOKEN` | `{{ RUNPOD_SECRET_civitai_token }}` | Civitai API key, read from the RunPod secret `civitai_token`. Never logged. |
| `MODELS_LOCATION` | `auto` | `auto` uses `/workspace-global/models` when a Global Volume is attached at `/workspace-global`, otherwise `/workspace/models`. `global` or `workspace` forces one. A `MODELS_DIR` other than `/workspace/models` overrides this. |
| `MODELS_DIR` | `/workspace/models` | Treated as "not set" so `MODELS_LOCATION` decides. |
| `STUDIO_AUTH_DISABLED` | `1` | `1` turns off Studio's built-in login. Keep it `1` only when access to the pod URL is restricted to you. |
| `START_LLAMA_SERVER` | `auto` | `auto` starts the in-container `llama-swap` / `llama-server` when a GGUF exists in the model root's `llm/` folder. |
| `COMFY_EXTRA_ARGS` | `--highvram --cache-lru 20` | Extra ComfyUI flags, tuned for 32 GB+ GPUs. |
| `STUDIO_DATA_DIR`, `STUDIO_RUNS_DIR`, `DESCRIBE_PROMPT_DIR` | `/workspace/studio_data`, `/workspace/studio_data/runs`, `/workspace/studio_data/prompts` | Studio data folders. |
| `COMFY_OUTPUT_DIR` / `STUDIO_OUTPUT_DIR` | `/workspace/output` / `/workspace/output/studio` | Output folders. |
| `STUDIO_DISABLE_CHARACTER_SWAP` | `1` | Character Swap is not included in the public image; leave this at `1`. |
| `ARIA2_CONNECTIONS` | not set (defaults to `16`) | Connections per file for aria2c (`-x` and `-s`). aria2c allows at most 16. |
| `ARIA2_MIN_SPLIT` | not set (defaults to `32M`) | Minimum piece size for splitting a file across connections (aria2c `-k`). |
| `MODEL_DOWNLOAD_PARALLEL` | not set (defaults to `4`) | How many model files download at the same time. |

## Reference: optional bootstrap script

The startup downloader already fetches everything, so you do not need this. It is kept for manual repairs from a shell in the pod:

```bash
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/setup_runpod_volume.py -o setup_runpod_volume.py
curl -fsSL https://raw.githubusercontent.com/IxalonDarkstone/Ixalon-Studio/main/scripts/models.manifest.json -o models.manifest.json
python3 setup_runpod_volume.py --workspace /workspace --models-dir /workspace-global/models --all
```

Use `--models-dir /workspace/models` on a Network Volume. To check what is present without downloading:

```bash
python3 /app/docker/download_models.py --models-dir /workspace-global/models --dry-run
```

## Reference: describe prompts (optional)

The bundled Describe prompts are placeholders. To use your own, put `describe_krea.txt`, `describe_krea-real.txt`, and/or `describe_anima.txt` in `/workspace/studio_data/prompts/`. If none are found, the container log shows a warning and Describe falls back to the placeholders.

## Stopping and data

- **Network Volume at `/workspace`:** outputs, settings, runs, and prompts persist after the pod is stopped or terminated.
- **Global Volume at `/workspace-global`:** models persist. Studio data on the 40 GB container disk is wiped when the pod is stopped or restarted, so download outputs you want to keep first.

Anything written outside the mounted volumes is lost when the pod stops.
