# Deploy Ixalon Studio on RunPod

This guide deploys the all-in-one Ixalon Studio GPU image on a RunPod pod. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image**; they live on a RunPod Network Volume mounted at `/workspace`.

> Template link: [Deploy on RunPod](RUNPOD_TEMPLATE_URL_HERE) (placeholder, replaced before publishing).

## 1. Choose a GPU

| GPU VRAM | Recommendation |
| --- | --- |
| **24 GB** (for example RTX 4090, L4 is too small for video) | Works for Krea 2 / Anima generation, Restyle, Image Edit, and Wan 2.2 I2V with ComfyUI's normal offloading. Run the local LLM only when needed; a 31B vision GGUF plus its projector competes with diffusion models for VRAM, so expect more model swapping. MiniMax H3 and SeedVR2 upscaling are tight. |
| **32 GB and up** (RTX 5090, RTX 6000 Ada, L40S, A100 80 GB) | Recommended. Comfortable for MiniMax H3, Open-H3 / SeedVR2 upscaling, and the local 31B writer/vision model. On 32 GB+ pods you can optionally add `--highvram --cache-lru 20` to `COMFY_EXTRA_ARGS`. |

These are general sizing guidelines, not benchmark results. Pick at least 32 GB of system RAM where possible.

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
│   └── runs/                # Card Fill and Spice Up runs (STUDIO_RUNS_DIR)
└── extra_custom_nodes/      # optional: extra custom node folders linked at startup
```

Studio creates `models`, `output`, `output/studio`, `studio_data`, `studio_data/runs`, and `studio_data/prompts` on first boot if they are missing.

## 4. Copy models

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

## 5. Describe prompts (optional)

The bundled Describe prompts are placeholders. To use your own, put `describe_krea.txt`, `describe_krea-real.txt`, and/or `describe_anima.txt` in `/workspace/studio_data/prompts/`. If none are found, the container log shows a warning and Describe falls back to the placeholders.

## 6. Environment variables

| Variable | Template default | Purpose |
| --- | --- | --- |
| `STUDIO_AUTH_DISABLED` | `1` | `1` turns off Studio's built-in login. Keep it `1` only when access to the pod URL is restricted to you; set `0` together with `STUDIO_REQUIRE_EMAIL` when Studio sits behind an authenticating reverse proxy. |
| `START_LLAMA_SERVER` | `auto` | `auto` starts the in-container `llama-swap` / `llama-server` when a GGUF exists under `/workspace/models/llm`. `1` forces it on, `0` disables it (use an external LLM via `LLM_BASE_URL`). |
| `DESCRIBE_PROMPT_DIR` | `/workspace/studio_data/prompts` | Folder holding your Describe system prompts. |
| `STUDIO_RUNS_DIR` | `/workspace/studio_data/runs` | Folder for Card Fill and Spice Up runs, kept on the volume across restarts. |
| `COMFY_EXTRA_ARGS` | empty | Extra ComfyUI flags, for example `--highvram --cache-lru 20` on 32 GB+ pods. |
| `LLAMA_EXTRA_ARGS` | empty | Extra `llama-server` flags. |
| `STUDIO_DATA_DIR` | `/workspace/studio_data` | Studio settings and data. |
| `MODELS_DIR` | `/workspace/models` | Model root. |
| `COMFY_OUTPUT_DIR` / `STUDIO_OUTPUT_DIR` | `/workspace/output` / `/workspace/output/studio` | Output folders. |
| `STUDIO_DISABLE_CHARACTER_SWAP` | `1` | Character Swap is not included in the public image; leave this at `1`. |
| `ENABLE_*` | `0` | Optional startup model manifest checks per pack. |
| `HF_TOKEN` / `CIVITAI_TOKEN` | empty | Optional tokens used only if you add download URLs to the manifest. Never logged. |

## 7. Launch from the template

1. Open **[Deploy on RunPod](RUNPOD_TEMPLATE_URL_HERE)**, or create a template manually with:
   - **Container Image:** `ghcr.io/ixalondarkstone/ixalon-studio:latest`
   - **Container Disk:** 40 GB
   - **Volume:** your Network Volume, **mount path `/workspace`**
   - **Expose HTTP Ports:** `8790`
   - **Environment variables:** as in the table above
2. Select a GPU from section 1 and deploy.
3. Wait for the image to pull and the services to start. Check the pod logs for `[start] Launching` lines for ComfyUI, `llama-swap`, and Studio.

Each service is supervised: if ComfyUI or `llama-swap` exits unexpectedly it is restarted with a short backoff instead of stopping the whole container.

## 8. Open Studio

Open the pod's HTTP service for port 8790:

```text
https://<pod-id>-8790.proxy.runpod.net
```

The RunPod proxy URL is reachable by anyone who knows it unless you restrict access. Treat the pod ID as sensitive, and stop or terminate pods you are not using.

## 9. Post-boot verification checklist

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
