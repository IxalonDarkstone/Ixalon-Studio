# Deploy Ixalon Studio on Vast.ai

This guide deploys the same all-in-one Ixalon Studio GPU image on [Vast.ai](https://cloud.vast.ai/), as an alternative when RunPod has no GPUs available. The image contains Studio, ComfyUI with the Studio custom nodes, `llama-server`, `llama-swap`, and `ffmpeg`. **No model weights are baked into the image, and nothing downloads at boot.** Once Studio is open, download only the model packs you want, using **Download models** in each section.

> Deploy link: [Deploy on Vast.ai](https://cloud.vast.ai/?template_id=26e700c0456c58fc049a1b537d67bc8c) (public template **Ixalon Studio**, hash `26e700c0456c58fc049a1b537d67bc8c`).

## One-pass setup

### 1. Sign up for Vast.ai and add credit

[Sign up for Vast.ai](https://cloud.vast.ai/), verify your email, and add a few dollars of credit under **Billing**. Leave automatic billing off if you want to cap spending. Already have an account? Skip to step 2.

### 2. Tokens (have them ready; enter them in Studio after it starts)

Each renter uses their own tokens; none are stored in the template.

1. **Accept the Ideogram license.** Sign in to Hugging Face and accept the terms on [ideogram-ai/Ideogram-4.6-dev-Comfy](https://huggingface.co/ideogram-ai/Ideogram-4.6-dev-Comfy). Image Edit uses these files. Then create a **read** token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
2. **Create a Civitai API key** at [civitai.com/user/account](https://civitai.com/user/account) (API Keys). The Wan 2.2 SnatchKiss models, the Wan motion LoRAs, the DaSiWa MiniMax H3 model, and two Krea LoRAs come from Civitai.
3. **Enter them in Studio.** Once Studio is open, go to **Settings > Connections > Model download tokens**, paste the **Hugging Face token** and the **Civitai token**, and click **Save** for each. The tokens are stored on the instance disk under `/workspace/studio_data`, so they survive a stop and start, and they are only ever shown masked. Downloads that are queued or started afterwards use a newly saved token right away, with no restart.

**Optional:** you can instead add `HF_TOKEN` and `CIVITAI_TOKEN` under **Environment Variables** in your [Vast account settings](https://cloud.vast.ai/account/) before creating the instance. Vast does not always pass account environment variables into new instances, so if Studio reports that a token is not set, enter it in Settings > Connections. A non-empty environment variable takes priority over a token saved in Settings.

If a token is missing, Studio still starts, but downloads that need that token fail and point you to Settings > Connections. Never put tokens into a shared template or into the template's Docker Options.

### 3. Open the deploy link and pick a GPU

Open **[Deploy on Vast.ai](https://cloud.vast.ai/?template_id=26e700c0456c58fc049a1b537d67bc8c)**. The template already applies these search filters (Vast's default also limits results to verified, rentable hosts):

```text
num_gpus=1 gpu_ram>=32 cuda_vers>=13.0 driver_version>=580.0.0 inet_down>=500 reliability>=0.98 disk_space>=150 direct_port_count>=3 cpu_arch=amd64
```

| Filter | Meaning |
| --- | --- |
| `num_gpus=1 gpu_ram>=32` | One GPU with 32 GB of VRAM or more |
| `cuda_vers>=13.0 driver_version>=580.0.0` | CUDA 13 support, NVIDIA driver 580 or newer |
| `inet_down>=500` | Host download speed of at least 500 Mbps |
| `reliability>=0.98` | Host reliability of at least 98% |
| `disk_space>=150` | At least 150 GB of disk; use 300 for every pack |
| `direct_port_count>=3` | Open ports for the web UI |
| `cpu_arch=amd64` | x86-64 host, which the image requires |

The template lists every compatible 32 GB+ GPU so you can see cheaper alternatives. **RTX 5090** is the recommended GPU. To show only RTX 5090s, select it in the GPU filter or add `gpu_name=RTX_5090` to the template's **Extra Filters**. To show only certified datacenters, enable **Secure Cloud** or add `datacenter=True`.

With the Vast CLI, the same search is read-only and costs nothing:

```bash
vastai search offers 'num_gpus=1 gpu_ram>=32 cuda_vers>=13.0 driver_version>=580.0.0 inet_down>=500 reliability>=0.98 disk_space>=150 direct_port_count>=3 cpu_arch=amd64 gpu_name=RTX_5090'
```

When choosing a host:

- **Compare the total cost.** Hover over the price to see GPU, storage, and bandwidth charges. Some hosts charge several cents per GB downloaded. A host with a slightly higher hourly rate and free or cheap bandwidth can cost less overall. For example, 100 GB at $0.05/GB adds $5.
- **Prefer a host near you** with fast downloads. The image itself is about 16 GB uncompressed, and models add tens or hundreds of GB.
- **Check system RAM.** Aim for 32 GB or more of system RAM, especially for the 31B local LLM and video models; 64 GB gives more headroom.
- **Check Max Duration** if you plan to keep the instance for several days.
- **Rent On-demand.** Interruptible instances are cheaper, but they can be paused when another user outbids you.

If nothing is available, start with a different 32 GB+ GPU such as an L40S, RTX 6000 Ada, A40, or RTX A6000. See [choosing a GPU](DEPLOY_RUNPOD.md#reference-choosing-a-gpu). You can also lower `inet_down` before lowering reliability.

### 4. Choose the disk size before renting

On Vast, models, Studio data, and outputs all go into **/workspace on the instance's disk**:

| Path | Contents |
| --- | --- |
| `/workspace/models` | Downloaded model packs |
| `/workspace/studio_data` | Settings, Library, runs, and prompts |
| `/workspace/output` | Generated images and videos |

**The disk size cannot be changed after the instance is created**, so choose it now with the storage slider.

| Pack | Required | Recommended extras |
| --- | ---: | ---: |
| Krea | 28.1 GB | 4.8 GB |
| Anima | 9.8 GB | 2.9 GB |
| Wan 2.2 | 37.9 GB | 0.6 GB |
| MiniMax H3 | 83.9 GB | 0.16 GB |
| Upscale | 18.1 GB | none |
| Image Edit | 38.4 GB | 3.0 GB |
| Local LLM | 19.9 GB | none |

- **150 GB (template default):** a typical set. Krea, Anima, Wan 2.2, and the local LLM, including their recommended extras, come to about 104 GB, leaving room for outputs and upscalers.
- **300 GB:** everything. All packs with recommended extras are about 248 GB. Set the slider to **300 GB**.
- For a smaller session, you can use less: for example, **60 GB** for Anima plus some room, or **100 GB** for Anima and Krea. Add up the packs you need and leave at least 20 to 30 GB for outputs and temporary files.

You pay for the allocated disk for as long as the instance exists, so do not allocate more than you need.

No separate volume is needed. Optional Vast volumes are described under [Optional: Vast volumes](#optional-vast-volumes).

### 5. Rent, open Studio, and download models

1. Check that the rental type is **On-demand** and click **Rent**.
2. Go to **Instances** and open the instance's **logs**. Wait for:
   - `[start] [...] Ixalon Studio container starting`
   - `[start] Model root: /workspace/models`
   - `[start] [...] Studio is ready on port 8790`
3. Click **Open** on the instance card. The template points this button at Studio on port **8790**.
   - If that does not open Studio, click **IP Port Info** on the instance card and find the line ending in `-> 8790/tcp`. Open `http://<public-ip>:<external-port>`, replacing the placeholders with that address. Use **http://**, not https://.
   - Vast maps 8790 to a random external port. The address can change after a stop and restart, so use the **Open** button again from the Instances page.
4. In Studio, click **Download models** in each section you want to use. Start with the required files. Recommended style extras are optional and can be added later.

This image does not include Vast's Instance Portal, which only ships with Vast's own base images, so it does not create a Cloudflare tunnel. The direct Vast port mapping is the simplest and most dependable way to open this image.

**Studio has no login.** Anyone who has the address can use your instance, and the direct connection is not encrypted. Do not share the address, avoid using it on untrusted public networks, and destroy the instance when you are done. A few browser features, such as the copy and clipboard-paste buttons, may be blocked on plain HTTP; select the text and use Ctrl+C or Ctrl+V, or use the file picker, instead.

## After first boot

- [ ] `http://<public-ip>:<external-port>/api/health` returns `{"ok":true}`.
- [ ] Settings → Workflows lists no missing models for the packs you downloaded.
- [ ] Run one Krea 2 or Anima Generate and confirm the image appears in Library.
- [ ] Run one Describe on that image if you downloaded the local LLM.

## Saving money: stop or destroy

| Action | What happens |
| --- | --- |
| **Stop** | GPU charges end. Models and outputs stay on the instance. **Storage charges continue**, and can be higher than while running. |
| **Restart** | Tries to get the GPU back. If another user has rented it, the instance waits in **Scheduling** and may not restart. |
| **Destroy** | Ends all charges for the instance and **permanently deletes** its disk, including models and outputs. |

- Use **Stop** only for a short break. For a break of many hours or days, download what you want and **Destroy** the instance.
- Download your images, videos, and any Library data you want to keep **before** destroying. Use the Library export in Studio.
- Download only the packs you need.
- Choose a host with low bandwidth charges. Recreating an instance means downloading the models again.
- On RunPod, you can download models on a cheap GPU and then attach the same volume to a faster GPU. **On Vast, this only works with a local volume on the same physical machine**, and most machines have only one type of GPU. On Vast, renting your final GPU directly on a host with fast, cheap bandwidth is usually the better choice.
- Destroy any unused Vast volumes separately; they are billed on their own.

### Updating to a new image

An existing Vast instance keeps the image it started with unless it is recreated with the new image. To update, download your outputs, destroy the instance, and rent again from the same template link. The template uses `ghcr.io/ixalondarkstone/ixalon-studio:latest`.

## Optional: Vast volumes

Vast **local volumes** survive when an instance is destroyed, but they are tied to the physical machine where you created them and cannot move to another machine. Attach one at **`/workspace`**; Vast's default mount path is `/data`, which this image does not use unless you change the mount path. If you attach a 150 or 300 GB volume at `/workspace`, you can set the instance disk smaller (for example 40 GB). Check the total price first.

To reuse a volume, destroy the old instance, keep the volume, and create a new instance with that volume on the same machine. In the CLI, `machine_id=<id>` limits a search to that machine.

## Privacy on community hosts

Many Vast hosts are community machines owned by individuals. Vast isolates renters from one another, but the operator of a host may have access to the machine. **Verified** hosts have passed Vast's tests; **Secure Cloud** hosts are certified datacenters.

- Community hosts are usually cheaper. Use **Secure Cloud** for private source images or other sensitive material.
- Use dedicated, read-only or minimally scoped Hugging Face and Civitai tokens, and revoke them if you suspect a leak.
- Account environment variables are passed to every Vast instance you create.
- Do not leave files on an instance longer than needed. Download your outputs and destroy the instance.

## RunPod vs Vast.ai

| | RunPod | Vast.ai |
| --- | --- | --- |
| Hosting | RunPod cloud infrastructure | Marketplace of community hosts and Secure Cloud datacenters |
| Price and availability | Fixed price per GPU type; availability can be limited | Varies by host; often more 5090 supply and lower hourly prices |
| Storage | Separate container disk and network or Global Volume | One fixed-size instance disk; optional volumes tied to one machine |
| Reusing models | Move a volume between pods within the supported region or globally | Keep the same instance, or reuse a volume on the same machine |
| Tokens | Settings > Connections in Studio (or optional RunPod secrets `hf_token` and `civitai_token`) | Settings > Connections in Studio (or optional account environment variables `HF_TOKEN` and `CIVITAI_TOKEN`) |
| Opening Studio | HTTPS address `https://<pod-id>-8790.proxy.runpod.net` | **Open** button or direct `http://<public-ip>:<external-port>` |
| Extra costs | Storage on volumes | Storage and per-host bandwidth charges |

## Manual template setup

To create your own copy, open [Vast Templates](https://cloud.vast.ai/templates/), click **+ New**, and fill in:

| Field | Value |
| --- | --- |
| Template Name | `Ixalon Studio` |
| Image Path:Tag | `ghcr.io/ixalondarkstone/ixalon-studio:latest` |
| Launch Mode | **docker ENTRYPOINT**, with no arguments |
| On-start Script | Empty |
| Disk Space | `150`, or `300` for every pack |
| Extra Filters | See the filters in step 3 |

Docker Options:

```text
-p 8790:8790 -e OPEN_BUTTON_PORT=8790 -e STUDIO_PLATFORM=vast -e MODEL_DOWNLOAD_MODE=ondemand -e MODELS_LOCATION=auto -e STUDIO_AUTH_DISABLED=1 -e STUDIO_PUBLIC_IMAGE=1 -e STUDIO_DISABLE_CHARACTER_SWAP=1 -e STUDIO_DISABLE_REMIX=1 -e DESCRIBE_PROMPT_DIR=/workspace/studio_data/prompts -e DATA_DIRECTORY=/workspace -e COMFY_EXTRA_ARGS='--highvram --cache-lru 20' -e COMFY_PORT=18188 -e COMFY_URL=http://127.0.0.1:18188 -e LLM_PORT=18081 -e LLM_BASE_URL=http://127.0.0.1:18081 -e LLAMA_SWAP_URL=http://127.0.0.1:18081
```

Do not choose the SSH or Jupyter launch mode: those replace the image's entrypoint. The template runs ComfyUI and the local LLM on internal ports that are not published, because Vast automatically publishes ports declared by the image.

The template publisher in the Ixalon pipeline repository publishes or updates this template with `python3 docker/vast_create_template.py` (requires `vastai` and `VAST_API_KEY`). Running it again with no changes keeps the same template.
