# Workflow Diagrams

Flow diagrams for each public Ixalon Studio pipeline. Node names match the ComfyUI `class_type` values in the standalone examples under [`../workflows/`](../workflows/). Settings shown (steps, sizes, frame counts) are the Studio defaults and can be changed in the UI or in the workflow.

## Krea 2 Generate

Standalone example: [`krea2_generate.api.json`](../workflows/krea2_generate.api.json)

```mermaid
flowchart LR
    P["Prompt<br/>PrimitiveStringMultiline"] --> POS["CLIPTextEncode<br/>(positive)"]
    TE["CLIPLoader<br/>Qwen3-VL 4B fp8 (krea2)"] --> LORA
    U["UNETLoader<br/>Krea 2 (nvfp4)"] --> LORA["Power Lora Loader (rgthree)<br/>style / character LoRA stack"]
    LORA --> AF["ModelSamplingAuraFlow<br/>shift 3"]
    LORA --> POS
    POS --> NEG["ConditioningZeroOut<br/>(negative)"]
    LAT["Bjornulf_LatentResolutionSelector<br/>1024x1024 default"] --> S
    AF --> S["ClownsharKSampler_Beta<br/>linear/euler, simple, 16 steps, cfg 1"]
    POS --> S
    NEG --> S
    S --> D["VAEDecode"]
    VAE["VAELoader<br/>Qwen Image VAE"] --> D
    D --> UP["ImageScaleBy 2x"]
    UP --> WM{"Watermark enabled?"}
    WM -- yes --> W["DaSiWa_Watermark"]
    WM -- no --> SAVE
    W --> SAVE["SaveImageExtended<br/>Krea/date/"]
```

## Anima Turbo Generate

Standalone example: [`anima_generate.api.json`](../workflows/anima_generate.api.json)

```mermaid
flowchart LR
    P["Prompt<br/>PrimitiveStringMultiline"] --> POS["CLIPTextEncode<br/>(positive)"]
    TE["CLIPLoader<br/>Anima text encoder"] --> LORA
    U["UNETLoader<br/>Anima (bf16)"] --> LORA["LoraLoader<br/>optional Anima style LoRA"]
    LORA --> POS
    NEG["CLIPTextEncode<br/>(negative, empty)"]
    TE --> NEG
    LAT["SDXL Empty Latent Image (rgthree)<br/>1024x1024"] --> S
    LORA --> S["ClownsharKSampler_Beta<br/>linear/euler, simple, 30 steps, cfg 4"]
    POS --> S
    NEG --> S
    S --> D["VAEDecode"]
    VAE["VAELoader<br/>Qwen Image VAE"] --> D
    D --> SC["ImageScaleBy 1x"]
    SC --> WM{"Watermark enabled?"}
    WM -- yes --> W["DaSiWa_Watermark"]
    WM -- no --> RS
    W --> RS["ImageResizeKJv2<br/>2048x2048"]
    RS --> SAVE["SaveImageExtended<br/>Anima/date/"]
```

## Restyle (Krea2 Style Selector)

Standalone example: [`krea2_restyle.api.json`](../workflows/krea2_restyle.api.json)

```mermaid
flowchart LR
    SRC["LoadImage<br/>source image"] --> RSZ["ImageResizeKJv2<br/>~1024"]
    U["UNETLoader<br/>Krea 2 Turbo fp8"] --> SEL["Krea2StyleSelector<br/>style, style LoRA,<br/>style reference, extra prompt"]
    SEL -- "styled model" --> LORA["Power Lora Loader (rgthree)<br/>Stage 1 LoRA stack"]
    SEL -- "style prompt" --> ENC["TextEncodeKrea2<br/>image1 = source"]
    RSZ --> ENC
    CLIP["CLIPLoader<br/>Qwen3-VL 4B (krea2)"] --> ENC
    ENC --> NEG["ConditioningZeroOut"]
    RSZ --> LAT["EmptyLatentImage<br/>source size"]
    LORA --> S["KSampler<br/>euler, beta, 9 steps, cfg 1"]
    ENC --> S
    NEG --> S
    LAT --> S
    S --> D["VAEDecode"]
    VAE["VAELoader<br/>Wan 2.1 VAE bf16"] --> D
    D --> UP["ImageScaleBy 2x"]
    UP --> WS{"Watermark switch"}
    UP --> WMN["DaSiWa_Watermark"]
    WMN --> WS
    WS --> SAVE["SaveImageExtended"]
```

## Image Edit (Ideogram 4.6)

Standalone example: [`krea2_image_edit.api.json`](../workflows/krea2_image_edit.api.json)

```mermaid
flowchart LR
    SRC["LoadImage<br/>source image"] --> RSZ["ImageResizeKJv2<br/>up to 2048"]
    EP["Edit instruction<br/>PrimitiveStringMultiline"] --> MP["Ideogram46MagicPrompt<br/>optional rewrite"]
    RSZ --> MP
    EP --> SW{"Magic prompt on?"}
    MP --> SW
    SW --> ENC["CLIPTextEncode"]
    CLIP["CLIPLoader<br/>Qwen3-VL 8B (ideogram4)<br/>+ magic prompt LoRA"] --> ENC
    RSZ --> R2["Resize to multiple of 32"]
    R2 --> REF["ReferenceMultiLatent<br/>reference conditioning"]
    ENC --> REF
    U["UNETLoader<br/>Ideogram 4.6 INT8"] --> LL["LoRA stack<br/>(rgthree Power LoRA Loader)"]
    LL --> G["BasicGuider"]
    REF --> G
    REF --> S["SamplerCustomAdvanced<br/>euler"]
    G --> S
    SCH["Ideogram4Scheduler<br/>12 steps"] --> S
    N["RandomNoise"] --> S
    S --> D["VAEDecode"]
    VAE["VAELoader<br/>Flux2 VAE"] --> D
    D --> SNAP["Ideogram46Snapback<br/>restore unchanged regions"]
    RSZ --> SNAP
    SNAP --> UP["ImageScaleBy 2x"]
    UP --> SAVE["SaveImage"]
```

## Character Sheet (Krea 2 Edit)

Standalone example: [`krea2_character_sheet.api.json`](../workflows/krea2_character_sheet.api.json)

```mermaid
flowchart LR
    SRC["LoadImage<br/>character image"] --> RSZ["ImageResizeKJv2<br/>~1024"]
    BASE["Character sheet instruction<br/>PrimitiveStringMultiline"] --> CAT["Combine with optional<br/>extra instructions"]
    EXTRA["Extra instructions<br/>PrimitiveStringMultiline"] --> CAT
    CAT --> POS["Krea2EditGroundedEncode<br/>(positive)"]
    RSZ --> POS
    RSZ --> NEG["Krea2EditGroundedEncode<br/>(negative, empty)"]
    CLIP["CLIPLoader<br/>Qwen3-VL 4B (krea2)"] --> POS
    CLIP --> NEG
    U["UNETLoader<br/>Krea 2"] --> LORA["LoRA chain<br/>Ultra Real, QuadView,<br/>detail LoRAs"]
    LORA --> PATCH["Krea2EditModelPatch<br/>source reference"]
    RSZ --> VE["VAEEncode"]
    VE --> PATCH
    LAT["EmptySD3LatentImage<br/>1536x1024"] --> S
    PATCH --> S["KSampler<br/>euler, simple, 12 steps, cfg 1"]
    POS --> S
    NEG --> S
    S --> D["VAEDecode"]
    VAE["VAELoader<br/>Qwen Image VAE"] --> D
    D --> SAVE["SaveImage<br/>character sheet"]
```

## Convert (Stage 1 + Stage 2)

Standalone example: [`krea2_convert.api.json`](../workflows/krea2_convert.api.json)

```mermaid
flowchart TB
    subgraph S1["Stage 1: style conversion"]
        SRC["LoadImage<br/>source image"] --> R1["ImageResizeKJv2 ~1024"]
        U1["UNETLoader<br/>Krea 2 Turbo fp8"] --> SEL["Krea2StyleSelector"]
        SEL --> L1["Stage 1 LoRA stack"]
        SEL -- "style prompt" --> E1["TextEncodeKrea2"]
        R1 --> E1
        E1 --> K1["KSampler 9 steps, euler, beta"]
        L1 --> K1
        K1 --> D1["VAEDecode"]
        D1 --> UP1["ImageScaleBy 2x"]
    end

    subgraph LK["Likeness reference prep"]
        LIK["LoadImage<br/>likeness image"] --> DET["Face detector<br/>Ultralytics face_yolov8m<br/>+ keep largest face"]
        DET --> CROP["Bounded crop<br/>face + hair"]
        CROP --> U4["4x-ClearReality upscale"]
        U4 --> R2["Fit to ~1024"]
        R2 --> S1B{"Stage 1B:<br/>style-convert likeness?"}
        S1B -- yes --> K1B["KSampler with Stage 1<br/>model and style prompt"]
        S1B -- no --> REF2["Likeness reference"]
        K1B --> REF2
    end

    subgraph S2["Stage 2: likeness transfer"]
        UP1 --> RA["Resize image1"]
        REF2 --> RB["Resize image2"]
        U2["UNETLoader<br/>Krea 2 Turbo fp8"] --> L2["Stage 2 LoRA stack<br/>+ identity edit LoRA"]
        L2 --> P2["Krea2EditModelPatch<br/>two references"]
        RA --> P2
        RB --> P2
        PR["Identity transfer instruction"] --> PE["Krea2EditGroundedEncode<br/>image + image_b"]
        RA --> PE
        RB --> PE
        P2 --> K2["KSampler 10 steps, euler, simple"]
        PE --> K2
        K2 --> D2["VAEDecode"]
        D2 --> O2["Resize to 2048"]
    end

    UP1 --> FS{"Likeness swap on?"}
    O2 --> FS
    FS --> WS{"Watermark switch"}
    WS --> SAVE["SaveImageExtended"]
```

When likeness swap is off, Studio prunes the likeness and Stage 2 nodes and saves the Stage 1 result.

## Wan 2.2 I2V

Standalone example: [`wan22_i2v.api.json`](../workflows/wan22_i2v.api.json)

```mermaid
flowchart LR
    IMG["LoadImage<br/>source still"] --> RSZ["ImageResizeKJv2<br/>~1024"]
    TL["Motion timeline prompt<br/>(written by local VLM if empty)"] --> POS["CLIPTextEncode positive"]
    CLIP["CLIPLoader<br/>UMT5-XXL fp8 (wan)"] --> LH & LL & POS & NEG
    NEG["CLIPTextEncode negative"]

    UH["UNETLoader<br/>Wan 2.2 I2V 14B Lightspeed High<br/>fp8_e4m3fn_fast"] --> SH["ModelSamplingSD3 shift 8"]
    UL["UNETLoader<br/>Wan 2.2 I2V 14B Lightspeed Low<br/>fp8_e4m3fn_fast"] --> SL["ModelSamplingSD3 shift 8"]
    SH --> LH["Power Lora Loader<br/>high-noise motion LoRAs"]
    SL --> LL["Power Lora Loader<br/>low-noise motion LoRAs"]
    LH --> SAH["PathchSageAttentionKJ auto"]
    LL --> SAL["PathchSageAttentionKJ auto"]

    RSZ --> W["WanFirstLastFrameToVideo<br/>81 frames"]
    VAE["VAELoader<br/>Wan 2.1 VAE"] --> W
    POS --> W
    NEG --> W
    SAH --> S1["ClownsharKSampler_Beta<br/>8 steps, first step"]
    W --> S1
    S1 --> S2["ClownsharkChainsampler_Beta<br/>high noise, 3 steps"]
    SAH --> S2
    S2 --> S3["ClownsharkChainsampler_Beta<br/>low noise, remaining steps"]
    SAL --> S3
    S3 --> FV["PixaromaFreeVram<br/>(everyRun off)"]
    S3 --> D["VAEDecode"]
    VAE --> D
    D --> UP["ImageScaleBy 2x"]
    UP --> OUT["DaSiWa_EnhancedVideoCombine<br/>H.264 MP4, 16 fps"]
```

## MiniMax H3 Animate

Standalone example: [`minimax_h3_i2v.api.json`](../workflows/minimax_h3_i2v.api.json)

```mermaid
flowchart LR
    IMG["LoadImage<br/>source still"] --> RSZ["Resize longer side to 768"]
    U["UNETLoader<br/>MiniMax H3 FL2VA int8"] --> T["H3 turbo LoRA"]
    T --> ST["H3 style LoRA<br/>(rgthree Power LoRA Loader)"]
    ST --> SOL["SolAttnPatch"]
    SOL --> SAGE["PathchSageAttentionKJ auto"]
    SAGE --> SIG["MiniMaxH3SigmaShift<br/>video 12, audio 3"]
    CLIP["CLIPLoader<br/>Qwen3-VL 32B (minimax)"] --> I2V
    PR["Motion prompt"] --> I2V["MiniMaxH3ImageToVideo<br/>768 px, 124 frames"]
    RSZ --> I2V
    VV["VAELoader<br/>H3 video VAE fp16"] --> I2V
    SIG --> G["BasicGuider"]
    I2V --> G
    SIG --> SCH["BasicScheduler<br/>beta, 6 steps"]
    G --> S["SamplerCustomAdvanced<br/>euler"]
    SCH --> S
    I2V --> S
    S --> DV["VAEDecode video"]
    S --> DA["VAEDecodeAudio"]
    AV["VAELoader<br/>H3 audio VAE"] --> DA
    DV --> CV["CreateVideo 24 fps"]
    DA --> CV
    CV --> SAVE["SaveVideo MP4"]
```

### MiniMax H3 with inline Open-H3 upscale

Standalone example: [`minimax_h3_i2v_open_h3_upscale.api.json`](../workflows/minimax_h3_i2v_open_h3_upscale.api.json)

```mermaid
flowchart LR
    S["H3 pass 1 latent<br/>SamplerCustomAdvanced"] --> LU["MiniMaxH3LatentUpscaleWithModel<br/>3D conv latent upscaler"]
    LU --> R["Open-H3 refine pass<br/>SamplerCustomAdvanced<br/>ManualSigmas 3 steps"]
    U["MiniMax H3 UNET"] --> RL["Open-H3 Regenerate 2K LoRA"]
    RL --> SOL["SolAttnPatch"] --> SAGE["PathchSageAttentionKJ"] --> SIG["MiniMaxH3SigmaShift"] --> R
    R --> SEP["MiniMaxH3AVLatentSeparateT8"]
    SEP --> D["VAEDecode<br/>Sol-H3-VAE"]
    S --> DA["VAEDecodeAudio<br/>pass 1 audio"]
    D --> CV["CreateVideo 24 fps"]
    DA --> CV
    CV --> SAVE["SaveVideo MP4"]
```

## Video Upscale

Standalone examples: [`video_upscale_open_h3.api.json`](../workflows/video_upscale_open_h3.api.json), [`video_upscale_seedvr2.api.json`](../workflows/video_upscale_seedvr2.api.json), [`video_upscale_flashvsr.api.json`](../workflows/video_upscale_flashvsr.api.json)

```mermaid
flowchart TB
    V["LoadVideo<br/>uploaded or Library video"] --> C["GetVideoComponents<br/>frames, audio, fps"]

    C --> M{"Method"}

    subgraph OH["Open-H3 Regenerate 2K"]
        E["VAEEncode<br/>H3 video VAE"] --> L["MiniMaxH3LatentUpscaleWithModel<br/>target short edge 1080 / 1440"]
        L --> PK["Pack AV latent<br/>EmptyMiniMaxH3LatentAV +<br/>Separate + Builder (T8)"]
        PK --> RF["3-step refine<br/>Open-H3 Regenerate 2K LoRA,<br/>SolAttn + SageAttention"]
        RF --> SP["Separate video latent"]
        SP --> SD["VAEDecode<br/>Sol-H3-VAE"]
    end

    subgraph SV["SeedVR2 7B"]
        SVU["SeedVR2VideoUpscaler<br/>FP8 DiT, 1080 / 1440 short edge,<br/>LAB color correction"]
    end

    subgraph FV["FlashVSR"]
        FVN["FlashVSRNode v1.1<br/>2x / 4x, tiled at 4x"]
    end

    M -- open-h3 --> E
    M -- seedvr2 --> SVU
    M -- flashvsr --> FVN
    SD --> CV["CreateVideo<br/>original fps + audio"]
    SVU --> CV
    FVN --> CV
    C -- "fps, audio" --> CV
    CV --> SAVE["SaveVideo<br/>studio_upscale/"]
```

## Local VLM Describe

Describe runs on the local vision model through Studio, not as a ComfyUI graph, so there is no standalone workflow file.

```mermaid
flowchart LR
    IN["Image upload<br/>(up to 20 MB)"] --> RS["Downscale to 1536 px JPEG<br/>for the VLM only"]
    RS --> FREE["Free ComfyUI VRAM<br/>if queue empty"]
    FREE --> INV{"Inventory pass on?"}
    INV -- yes --> I1["Pass 1: visual inventory notes<br/>VLM, low temperature"]
    INV -- no --> W
    I1 --> W["Pass 2: write prompt<br/>style system prompt<br/>(Krea 2 / Krea 2 realistic / Anima)<br/>+ options: comic layout, generic subject"]
    RS --> W
    W --> L{"Lint against<br/>style rules"}
    L -- issues --> RP["One repair pass"]
    L -- ok --> OUT["Prompt text<br/>saved to Describe history"]
    RP --> OUT
    OUT --> SEND["Optional: Send to Generate<br/>or Bulk Render all"]
```

## Avatar Video Assembler

Built with `ffmpeg`, NumPy, and OpenCV inside Studio, not as a ComfyUI graph.

The assembler starts with two slots. **Add slot** below the list adds more slots, with no fixed upper limit of three. Each slot accepts either an image or a video clip. The transition control is inline with the slot: it is the transition from that slot to the next slot, or the transition out when the slot is last. **None** is available.

```mermaid
flowchart TB
    START["Start with 2 slots"] --> SLOTS
    ADD["Add slot<br/>repeat as needed"] --> SLOTS

    subgraph SLOTS["Ordered slots"]
        S1["Slot 1<br/>image or video clip"]
        T1["Inline transition<br/>to the next slot<br/>or None"]
        S2["Slot 2<br/>image or video clip"]
        T2["Inline transition<br/>to the next slot,<br/>or transition out if last<br/>or None"]
        SN["Optional later slots<br/>image or video clip"]
        TN["Inline transition out<br/>or None"]
        S1 --> T1 --> S2 --> T2 --> SN --> TN
    end

    TN --> ENC["ffmpeg encode"]
    ENC --> MP4["MP4"]
    ENC --> WEBP["Looping animated WebP"]
```

Available transitions include ripple, circle out, zoom dissolve, crossfade, dip to black, wipe left, wipe right, slide left, hard cut, and None.

## Spice Up Avatar

Spice Up Avatar writes avatar prompts from a card. Krea and Anima are selected separately.

```mermaid
flowchart LR
    CARD["SpicyChat card"] --> SEL{"Prompt selectors"}
    SEL --> KS["Krea SFW"]
    SEL --> KE["Krea Explicit 1-4"]
    SEL --> AS["Anima SFW"]
    SEL --> AE["Anima Explicit 1-4"]
    KS --> G["Optional per-prompt<br/>scene or action guidance"]
    KE --> G
    AS --> G
    AE --> G
    G --> W["Local writer LLM"]
    W --> OUT["Selected avatar prompts"]
```
