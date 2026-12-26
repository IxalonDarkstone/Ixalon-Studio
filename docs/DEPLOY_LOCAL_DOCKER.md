# Deploy Ixalon Studio locally with Docker

Run the all-in-one GPU image on your own NVIDIA workstation with Docker Compose, or run only the Studio web/API container against a ComfyUI and LLM server you already have.

## Requirements

- NVIDIA GPU with a recent driver (CUDA 12.8 capable for RTX 40/50 series). For the full Studio stack, including MiniMax H3, video upscaling, and the local 31B writer/vision model, use **32 GB of VRAM or more** (RTX 5090 32 GB, RTX Pro 4500/6000, L40S 48 GB, or A100 80 GB).
- Docker Engine (Linux) or Docker Desktop with the WSL2 backend (Windows).
- **NVIDIA Container Toolkit** so containers can use the GPU. Verify with:

```bash
docker run --rm --gpus all nvidia/cuda:12.8.0-base-ubuntu24.04 nvidia-smi
```

## Two images

| Image | Dockerfile | Contents |
| --- | --- | --- |
| All-in-one GPU | `Dockerfile` | Studio FastAPI + built PWA, ComfyUI with Studio custom nodes, CUDA `llama-server`, `llama-swap`, `ffmpeg` |
| Studio only (CPU) | `Dockerfile.studio` | Studio FastAPI + PWA and `ffmpeg`; connects to an external ComfyUI and LLM |

## 1. Configure `.env.docker`

```bash
cp .env.docker.example .env.docker
```

Key settings:

```dotenv
# Existing ComfyUI models folder, mounted read-only at /workspace/models
HOST_MODELS_DIR=/path/to/ComfyUI/models
HOST_OUTPUT_DIR=./docker_data/output
HOST_STUDIO_DATA=./docker_data/studio_data
STUDIO_RUNS_DIR=/workspace/studio_data/runs
DESCRIBE_PROMPT_DIR=/workspace/studio_data/prompts

# Host ports (bound to 127.0.0.1 only)
STUDIO_HOST_PORT=8791
COMFY_HOST_PORT=8190

# LLM: 0 = use an LLM server on the host; 1 = run llama-swap inside the container
START_LLAMA_SERVER=0
LLM_BASE_URL=http://host.docker.internal:8081

# Optional extra flags
COMFY_EXTRA_ARGS=--highvram --cache-lru 20
LLAMA_EXTRA_ARGS=

# Auth off for personal localhost use
STUDIO_AUTH_DISABLED=1

# Tailscale sidecar
TS_HOSTNAME=studio
TS_AUTHKEY=
```

## 2. Start the all-in-one GPU container

```bash
docker compose --env-file .env.docker up --build -d
```

- Studio: <http://127.0.0.1:8791>
- ComfyUI (local debugging only): <http://127.0.0.1:8190>
- Health: `curl http://127.0.0.1:8791/api/health` returns `{"ok":true}`.

### Localhost-only ports

Compose publishes host ports as `127.0.0.1:<port>`, so Studio and ComfyUI are reachable only from the machine itself. Remote access goes through the optional Tailscale sidecar (below) or another reverse proxy you control. Do not change the binding to `0.0.0.0` while `STUDIO_AUTH_DISABLED=1`.

## 3. LLM options

- **Reuse a host LLM server** (default): keep `START_LLAMA_SERVER=0` and set `LLM_BASE_URL` to your host `llama-swap`, `llama-server`, Ollama, or LM Studio endpoint. `host.docker.internal` resolves to the host.
- **In-container LLM**: set `START_LLAMA_SERVER=1`, point `HOST_LLM_DIR` at a folder with your GGUF (and vision `mmproj`), and set `LLM_BASE_URL=http://127.0.0.1:8081`. The container generates a `llama-swap` config automatically, or uses `LLAMA_SWAP_CONFIG` if provided. `llama-server` runs with flash attention, q8_0 KV cache, and vision batch settings.

## 4. Studio-only mode (existing local ComfyUI and LLM)

```bash
docker compose --env-file .env.docker --profile studio-only up --build -d studio-only
```

Set `EXTERNAL_COMFY_URL` (for example `http://host.docker.internal:8188`) and `LLM_BASE_URL` to your existing servers. The Studio-only container does not start ComfyUI or an LLM and needs no GPU. Make sure the external ComfyUI has the custom nodes listed in [../workflows/README.md](../workflows/README.md).

## 5. Optional Tailscale HTTPS sidecar

The `studio-tailscale` service joins your tailnet as its own node and serves Studio over tailnet-only HTTPS at `https://studio.<your-tailnet>.ts.net`. Funnel is off, so nothing is exposed to the public internet.

1. In the Tailscale admin console, open **Settings → Keys** and generate an auth key with **Reusable** enabled. Without an auth key the sidecar's interactive login times out after about 60 seconds and the container restarts, which invalidates the login link.
2. Put the key in `.env.docker`:

```dotenv
TS_AUTHKEY=REPLACE_WITH_YOUR_REUSABLE_AUTH_KEY
TS_HOSTNAME=studio
```

3. Make sure **MagicDNS** and **HTTPS Certificates** are enabled for your tailnet.
4. Start the sidecar:

```bash
docker compose --env-file .env.docker up -d studio-tailscale
docker logs ixalon-studio-tailscale
```

The serve configuration (`docker/ts-serve.json`) proxies HTTPS 443 to `http://studio-allinone:8790` on the Compose network:

```json
{
  "TCP": { "443": { "HTTPS": true } },
  "Web": {
    "${TS_CERT_DOMAIN}:443": {
      "Handlers": { "/": { "Proxy": "http://studio-allinone:8790" } }
    }
  },
  "AllowFunnel": { "${TS_CERT_DOMAIN}:443": false }
}
```

Node state is stored in the `studio_ts_state` volume, so the sidecar keeps its identity across restarts. The first HTTPS request can take a few seconds while the certificate is issued.

## 6. Custom nodes

The public image bakes in the public custom node repositories Studio uses, including [comfyui-krea2-style-selector](https://github.com/IxalonDarkstone/comfyui-krea2-style-selector). If you want to add more node packs at runtime, mount a folder at `/workspace/extra_custom_nodes` (`HOST_CUSTOM_NODES_DIR`) and list folder names in `EXTRA_CUSTOM_NODES`; `start.sh` symlinks them into ComfyUI before startup.

## 7. Updating and stopping

```bash
docker compose --env-file .env.docker pull
docker compose --env-file .env.docker up -d
docker compose --env-file .env.docker down
```

Bind-mounted output and `studio_data` folders are kept when containers are removed.
