# Standalone ComfyUI Workflow Examples

These are sanitized copies of the ComfyUI graphs that Ixalon Studio runs, exported so you can run each public Studio pipeline directly in a local ComfyUI install. They use **ComfyUI core nodes and public custom node repositories only**.

- All files are in **ComfyUI API format** (the format sent to `/prompt`), not the UI "Save" format.
- Prompts are clean, generic placeholders such as `A cinematic studio portrait of a traveler in warm evening light`.
- Prompt inputs use ComfyUI's built-in `PrimitiveStringMultiline` node.
- Model paths use forward slashes. Pick your own files in each loader if your folder names differ.
- Some LoRA slots that referenced private or optional LoRAs are kept as disabled slots named `optional_style_lora.safetensors` (or `optional_anima_slider_lora.safetensors`). Leave them off, or point them at a LoRA you own.
- The Wan 2.2 diffusion model filenames are shortened to `WAN2.2/DasiwaWAN22I2V14BLightspeed_High.safetensors` and `..._Low.safetensors`. Select your actual Wan 2.2 I2V Lightspeed high and low files in the two `UNETLoader` nodes.

## Importing into ComfyUI

1. Install the custom nodes listed for the workflow (below) with ComfyUI-Manager or `git clone` into `ComfyUI/custom_nodes/`, then restart ComfyUI.
2. Put the required models in the matching `ComfyUI/models/` subfolders.
3. Load the workflow:
   - **Drag and drop** the `.api.json` file onto the ComfyUI canvas. Recent ComfyUI frontend versions can open API-format workflows and lay the nodes out automatically.
   - Or enable **Dev mode** in ComfyUI settings and use the **Load (API Format)** option if your frontend version shows it.
   - Or submit the file directly to the API: `curl -X POST http://127.0.0.1:8188/prompt -H "Content-Type: application/json" -d "{\"prompt\": $(cat krea2_generate.api.json)}"`.
4. Load your source image in the `LoadImage` node (`source.png` / `likeness.png` are placeholders), edit the prompt node, and queue.

If a node shows as missing, install the repository listed for that node type and restart ComfyUI.

## Workflow files

| File | Studio feature | Diagram |
| --- | --- | --- |
| [`krea2_generate.api.json`](krea2_generate.api.json) | Create → Generate (Krea 2) | [Krea 2 Generate](../docs/WORKFLOW_DIAGRAMS.md#krea-2-generate) |
| [`anima_generate.api.json`](anima_generate.api.json) | Create → Generate (Anima) | [Anima Generate](../docs/WORKFLOW_DIAGRAMS.md#anima-turbo-generate) |
| [`krea2_restyle.api.json`](krea2_restyle.api.json) | Edit → Restyle | [Restyle](../docs/WORKFLOW_DIAGRAMS.md#restyle-krea2-style-selector) |
| [`krea2_image_edit.api.json`](krea2_image_edit.api.json) | Edit → Image Edit | [Image Edit](../docs/WORKFLOW_DIAGRAMS.md#image-edit-ideogram-46) |
| [`krea2_character_sheet.api.json`](krea2_character_sheet.api.json) | Edit → Character Sheet | [Character Sheet](../docs/WORKFLOW_DIAGRAMS.md#character-sheet-krea-2-edit) |
| [`krea2_convert.api.json`](krea2_convert.api.json) | Edit → Convert (style + likeness) | [Convert](../docs/WORKFLOW_DIAGRAMS.md#convert-stage-1--stage-2) |
| [`wan22_i2v.api.json`](wan22_i2v.api.json) | Animate → Wan 2.2 I2V | [Wan 2.2 I2V](../docs/WORKFLOW_DIAGRAMS.md#wan-22-i2v) |
| [`minimax_h3_i2v.api.json`](minimax_h3_i2v.api.json) | Animate → MiniMax H3 | [MiniMax H3](../docs/WORKFLOW_DIAGRAMS.md#minimax-h3-animate) |
| [`minimax_h3_i2v_open_h3_upscale.api.json`](minimax_h3_i2v_open_h3_upscale.api.json) | Animate → MiniMax H3 with inline Open-H3 upscale | [H3 + upscale](../docs/WORKFLOW_DIAGRAMS.md#minimax-h3-with-inline-open-h3-upscale) |
| [`video_upscale_open_h3.api.json`](video_upscale_open_h3.api.json) | Animate → Video Upscale (Open-H3 Regenerate 2K) | [Video Upscale](../docs/WORKFLOW_DIAGRAMS.md#video-upscale) |
| [`video_upscale_seedvr2.api.json`](video_upscale_seedvr2.api.json) | Animate → Video Upscale (SeedVR2 7B) | [Video Upscale](../docs/WORKFLOW_DIAGRAMS.md#video-upscale) |
| [`video_upscale_flashvsr.api.json`](video_upscale_flashvsr.api.json) | Animate → Video Upscale (FlashVSR) | [Video Upscale](../docs/WORKFLOW_DIAGRAMS.md#video-upscale) |

Describe and the Avatar Video Assembler are not ComfyUI graphs (they run in Studio on the local VLM and on `ffmpeg`/OpenCV), so they have diagrams but no workflow file. Character Swap is not included in the public image.

## Custom node repositories

| Repository | Nodes used |
| --- | --- |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) (core) | Loaders, encoders, samplers, `PrimitiveStringMultiline`, `PrimitiveBoolean`, `ComfySwitchNode`, `LoadImage`, `LoadVideo`, `GetVideoComponents`, `CreateVideo`, `SaveVideo`, `SaveImage`, Ideogram 4 / 4.6 nodes (`Ideogram4Scheduler`, `Ideogram46MagicPrompt`, `Ideogram46Snapback`), `ReferenceMultiLatent`, `ResizeImageMaskNode` |
| [rgthree/rgthree-comfy](https://github.com/rgthree/rgthree-comfy) | `Power Lora Loader (rgthree)`, `SDXL Empty Latent Image (rgthree)` |
| [ClownsharkBatwing/RES4LYF](https://github.com/ClownsharkBatwing/RES4LYF) | `ClownsharKSampler_Beta`, `ClownsharkChainsampler_Beta` |
| [kijai/ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) | `ImageResizeKJv2`, `LazySwitchKJ`, `PathchSageAttentionKJ` |
| [darksidewalker/ComfyUI-DaSiWa-Nodes](https://github.com/darksidewalker/ComfyUI-DaSiWa-Nodes) | `DaSiWa_Watermark`, `DaSiWa_EnhancedVideoCombine` |
| [audioscavenger/save-image-extended-comfyui](https://github.com/audioscavenger/save-image-extended-comfyui) | `SaveImageExtended` (swap for core `SaveImage` if you prefer) |
| [justUmen/Bjornulf_custom_nodes](https://github.com/justUmen/Bjornulf_custom_nodes) | `Bjornulf_LatentResolutionSelector` |
| [IxalonDarkstone/comfyui-krea2-style-selector](https://github.com/IxalonDarkstone/comfyui-krea2-style-selector) | `Krea2StyleSelector` |
| [ethanfel/ComfyUI-Krea2TextEncoder](https://github.com/ethanfel/ComfyUI-Krea2TextEncoder) | `TextEncodeKrea2` |
| [lbouaraba/comfyui-krea2edit](https://github.com/lbouaraba/comfyui-krea2edit) | `Krea2EditGroundedEncode`, `Krea2EditModelPatch` |
| [crystian/ComfyUI-Crystools](https://github.com/crystian/ComfyUI-Crystools) | `Switch image [Crystools]` |
| [Suzie1/ComfyUI_Comfyroll_CustomNodes](https://github.com/Suzie1/ComfyUI_Comfyroll_CustomNodes) | `CR Text Input Switch` |
| [sickollie/SickOllie](https://github.com/sickollie/SickOllie) | `Text Multiline` |
| [cubiq/ComfyUI_essentials](https://github.com/cubiq/ComfyUI_essentials) | `Bounded Image Crop with Mask`, `FloatConstant` |
| [ltdrdata/ComfyUI-Impact-Pack](https://github.com/ltdrdata/ComfyUI-Impact-Pack) | `BboxDetectorSEGS`, `ImpactSEGSOrderedFilter`, `SegsToCombinedMask` |
| [ltdrdata/ComfyUI-Impact-Subpack](https://github.com/ltdrdata/ComfyUI-Impact-Subpack) | `UltralyticsDetectorProvider` |
| [pixaroma/ComfyUI-Pixaroma](https://github.com/pixaroma/ComfyUI-Pixaroma) | `PixaromaFreeVram` |
| [ostris/ComfyUI-AIToolkit-MiniMaxH3](https://github.com/ostris/ComfyUI-AIToolkit-MiniMaxH3) | `MiniMaxH3ImageToVideo`, `MiniMaxH3SigmaShift`, `EmptyMiniMaxH3LatentAV` |
| [xm6018924/BSAI-ComfyUI-Sol-H3](https://github.com/xm6018924/BSAI-ComfyUI-Sol-H3) | `SolAttnPatch` |
| [xmarre/Comfyui_Minimax_h3_latent_Upscaler-Plus](https://github.com/xmarre/Comfyui_Minimax_h3_latent_Upscaler-Plus) | `MiniMaxH3LatentUpscaleWithModel`, `LatentUpscaleModelLoader` |
| [aitrepreneur/ComfyUI-MiniMaxH3-T1-Latent](https://github.com/aitrepreneur/ComfyUI-MiniMaxH3-T1-Latent) | `MiniMaxH3AVLatentSeparateT8`, `MiniMaxH3AVLatentBuilderT8Advanced` |
| [numz/ComfyUI-SeedVR2_VideoUpscaler](https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler) | `SeedVR2LoadDiTModel`, `SeedVR2LoadVAEModel`, `SeedVR2VideoUpscaler` |
| [lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast](https://github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast) | `FlashVSRNode` |

SageAttention must be installed in the ComfyUI Python environment for `PathchSageAttentionKJ` to have an effect.

## Requirements per workflow

Model folders are relative to `ComfyUI/models/`.

### `krea2_generate.api.json`
- **Nodes:** rgthree-comfy, RES4LYF, Bjornulf_custom_nodes, ComfyUI-DaSiWa-Nodes, save-image-extended-comfyui
- **Models:** `diffusion_models/Krea/realDream_krea2V1_nvfp4.safetensors`, `text_encoders/qwen3vl_4b_fp8_scaled.safetensors`, `vae/qwen_image_vae.safetensors`, `loras/KreaReal/ultra_real_krea2_v3.safetensors` (enabled), other LoRA slots disabled
- **Watermark:** `DaSiWa_Watermark` expects `watermark.png` in ComfyUI's input folder. A small transparent placeholder is included at [`watermark.png`](watermark.png). Replace it with your own transparent logo, keeping the filename `watermark.png`, or bypass the watermark node.

### `anima_generate.api.json`
- **Nodes:** rgthree-comfy, RES4LYF, kijai/ComfyUI-KJNodes, ComfyUI-DaSiWa-Nodes, save-image-extended-comfyui
- **Models:** `diffusion_models/Anima/dasiwaAnima_obsidianArchivesV2_full_bf16.safetensors`, `text_encoders/anima_baseV10_txt.safetensors`, `vae/qwen_image_vae.safetensors`; optional Anima LoRA slot disabled
- **Watermark:** same `watermark.png` note as above

### `krea2_restyle.api.json`
- **Nodes:** comfyui-krea2-style-selector, ComfyUI-Krea2TextEncoder, rgthree-comfy, kijai/ComfyUI-KJNodes, ComfyUI-DaSiWa-Nodes, save-image-extended-comfyui
- **Models:** `diffusion_models/Krea/krea2_turbo_fp8_scaled.safetensors`, `text_encoders/qwen3vl_4b_fp8_scaled.safetensors`, `vae/Wan2_1_VAE_bf16.safetensors`, plus any style LoRAs and reference images configured in the style selector's `styles.json`
- **Input:** `source.png`

### `krea2_image_edit.api.json`
- **Nodes:** ComfyUI core (Ideogram 4.6 nodes need a recent ComfyUI), rgthree-comfy, kijai/ComfyUI-KJNodes, ComfyUI-Crystools
- **Models:** `diffusion_models/ideogram-4.6-dev-INT8-ConvRot.safetensors`, `text_encoders/qwen3-vl-8b-instruct-abliterated.safetensors`, `vae/flux2-vae.safetensors`, `qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors`, `ID46dev_NB3_000001400.safetensors`, `loras/ideogram/Realism_Engine_Ideogram_4_6_V1.safetensors`
- **Input:** `source.png` and an edit instruction

### `krea2_character_sheet.api.json`
- **Nodes:** comfyui-krea2edit, kijai/ComfyUI-KJNodes, ComfyUI_Comfyroll_CustomNodes
- **Models:** `diffusion_models/Krea/realDream_krea2V1_nvfp4.safetensors`, `text_encoders/qwen3-vl-4b-heretic.safetensors`, `vae/qwen_image_vae.safetensors`, `loras/KreaReal/ultra_real_krea2_v3.safetensors`, `loras/Krea/QuadView_krea2_v1.safetensors`, detail LoRAs (`Best Skin V1`, hair conditioner slider, peach fuzz); one optional slot disabled
- **Input:** `source.png`

### `krea2_convert.api.json`
- **Nodes:** comfyui-krea2-style-selector, ComfyUI-Krea2TextEncoder, comfyui-krea2edit, rgthree-comfy, kijai/ComfyUI-KJNodes, ComfyUI_essentials, ComfyUI-Impact-Pack, ComfyUI-Impact-Subpack, sick-ollie-node-pack, ComfyUI-DaSiWa-Nodes, save-image-extended-comfyui
- **Models:** `diffusion_models/Krea/krea2_turbo_fp8_scaled.safetensors`, `text_encoders/qwen3vl_4b_fp8_scaled.safetensors`, `vae/Wan2_1_VAE_bf16.safetensors`, `vae/qwen_image_vae.safetensors`, `upscale_models/4x-ClearRealityV1.pth`, `ultralytics/bbox/face_yolov8m.pt`, `loras/Krea/krea2_identity_edit_v1_2.safetensors`
- **Inputs:** `source.png` and `likeness.png`
- **Switches:** `LazySwitchKJ` node 220 (Stage 1B likeness style convert, default off), node 331 (use Stage 2 likeness result, set on in this example), node 333 (watermark, default on)

### `wan22_i2v.api.json`
- **Nodes:** rgthree-comfy, RES4LYF, kijai/ComfyUI-KJNodes (SageAttention), ComfyUI-Pixaroma, ComfyUI-DaSiWa-Nodes
- **Models:** Wan 2.2 I2V 14B Lightspeed high and low in `diffusion_models/WAN2.2/`, `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `vae/wan_2.1_vae.safetensors`; optional motion LoRA slots disabled
- **Input:** `source.png` and a motion prompt in `CLIPTextEncode` node 100

### `minimax_h3_i2v.api.json`
- **Nodes:** ComfyUI-AIToolkit-MiniMaxH3, BSAI-ComfyUI-Sol-H3, kijai/ComfyUI-KJNodes, rgthree-comfy
- **Models:** `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors`, `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`, `vae/minimax_h3_video_vae_fp16.safetensors`, `vae/minimax_h3_audio_vae_fp32.safetensors`, `minimax_h3_fl2v_turbo_4step_v1.1_768p_comfyui_bf16.safetensors`; optional style LoRA slot disabled
- **Input:** `source.png` and a motion prompt

### `minimax_h3_i2v_open_h3_upscale.api.json`
- **Nodes:** everything for `minimax_h3_i2v.api.json`, plus comfyui-minimax-h3-latent-upscaler and ComfyUI-MiniMaxH3-T1-Latent
- **Models:** everything for `minimax_h3_i2v.api.json`, plus `latent_upscale_models/minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors`, `loras/minimax-h3/minimax_h3_open_regenerate_2k_r128_comfyui_bf16.safetensors`, `vae/sol_h3_vae.safetensors`
- The latent upscale target in this example is 1088x1920 (portrait). Change `width`/`height` on the latent upscale node for other aspect ratios.

### `video_upscale_open_h3.api.json`
- **Nodes:** ComfyUI core video nodes, ComfyUI-AIToolkit-MiniMaxH3, comfyui-minimax-h3-latent-upscaler, ComfyUI-MiniMaxH3-T1-Latent, BSAI-ComfyUI-Sol-H3, kijai/ComfyUI-KJNodes
- **Models:** same as the H3 upscale list above, including the MiniMax H3 UNET and Qwen3-VL 32B encoder
- **Input:** `source.mp4`. The empty audio timeline length (node 21, default 124) should match the source frame count. The latent upscale target is 1920x1088 in this example.

### `video_upscale_seedvr2.api.json`
- **Nodes:** ComfyUI core video nodes, ComfyUI-SeedVR2_VideoUpscaler
- **Models:** `seedvr2/seedvr2_ema_7b_fp8_e4m3fn_mixed_block35_fp16.safetensors`, `seedvr2/ema_vae_fp16.safetensors`
- **Input:** `source.mp4`. `resolution` is the target short edge (1080 or 1440). For 1440, Studio enables tiled VAE encode/decode and uses batch size 21.

### `video_upscale_flashvsr.api.json`
- **Nodes:** ComfyUI core video nodes, ComfyUI-FlashVSR_Ultra_Fast
- **Models:** FlashVSR v1.1 weights, downloaded by the node pack
- **Input:** `source.mp4`. `scale` is 2 or 4; at 4x Studio enables tiled VAE/DiT.

## Notes

- These examples were exported from the Studio templates and checked to parse as JSON with no dangling node links. They have not been re-run in a standalone ComfyUI install as part of preparing this repository, so check loader selections on first use.
- Follow each model and custom node license.
