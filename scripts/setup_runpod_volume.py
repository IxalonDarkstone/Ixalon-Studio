#!/usr/bin/env python3
"""Create a RunPod Network Volume layout and download public Studio models.

Stdlib only. Safe to run on a base Pod or inside the Studio container.

Examples:
  python3 setup_runpod_volume.py --workspace /workspace --all
  python3 setup_runpod_volume.py --workspace /workspace --group krea --dry-run
  python3 setup_runpod_volume.py --workspace /tmp/test-runpod-vol --all --dry-run
  HF_TOKEN=hf_xxx CIVITAI_TOKEN=xxx python3 setup_runpod_volume.py --workspace /workspace --all
  python3 setup_runpod_volume.py --workspace /workspace --all --hf-token hf_xxx --civitai-token xxx
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import shutil
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent

MODEL_SUBDIRS = [
    "checkpoints",
    "clip",
    "clip_vision",
    "configs",
    "controlnet",
    "diffusion_models",
    "embeddings",
    "loras",
    "text_encoders",
    "unet",
    "upscale_models",
    "latent_upscale_models",
    "vae",
    "ultralytics/bbox",
    "ultralytics/segm",
    "sams",
    "seedvr2",
    "flashvsr",
    "llm",
]

WORKSPACE_DIRS = [
    "models",
    "output",
    "output/studio",
    "studio_data",
    "studio_data/runs",
    "studio_data/prompts",
    "studio_data/outputs",
    "studio_data/watermark",
    "extra_custom_nodes",
]

GROUP_ALIASES = {
    "core": [],
    "krea": ["krea"],
    "anima": ["anima"],
    "wan": ["wan"],
    "h3": ["mmh3"],
    "mmh3": ["mmh3"],
    "upscale": ["upscale"],
    "edit": ["edit"],
    "llm": ["llm"],
    "all": ["krea", "anima", "wan", "mmh3", "upscale", "edit", "llm"],
}


def log(msg: str) -> None:
    print(msg, flush=True)


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def write_placeholder_watermark(dest: Path) -> None:
    """Write a 256x256 transparent PNG. Uses a sibling watermark.png when present."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for candidate in (
        HERE / "watermark.png",
        HERE.parent / "workflows" / "watermark.png",
    ):
        if candidate.is_file() and candidate.stat().st_size > 0:
            shutil.copyfile(candidate, dest)
            return

    # Fallback: transparent canvas with a simple diagonal band spelling nothing
    # fancy, plus block letters for WATERMARK drawn as rectangles is overkill.
    # Draw a light diagonal stripe pattern that reads as a placeholder mark.
    width = height = 256
    rows = []
    for y in range(height):
        row = bytearray([0])  # filter none
        for x in range(width):
            # diagonal band
            d = (x - y) 
            on_band = 78 <= (x + y) <= 168 and abs((x - y) - 8) < 46
            # letter strokes approximated by diagonal hatch inside the band
            alpha = 0
            if on_band and ((x + y) // 6) % 2 == 0:
                alpha = 120
            elif on_band:
                alpha = 70
            row.extend((235, 235, 235, alpha))
        rows.append(bytes(row))
    raw = b"".join(rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b"")
    dest.write_bytes(png)


def create_tree(workspace: Path, manifest: dict, models_root: Path | None = None) -> list[Path]:
    created = []
    models_root = models_root or (workspace / "models")
    dirs = [workspace / rel for rel in WORKSPACE_DIRS]
    if models_root != workspace / "models":
        # Models live elsewhere (e.g. a Global Volume); do not create /workspace/models.
        dirs = [d for d in dirs if d != workspace / "models"]
    for sub in MODEL_SUBDIRS:
        dirs.append(models_root / sub)
    for pack in (manifest.get("packs") or {}).values():
        for item in pack.get("files") or []:
            target = str(item.get("target") or "").replace("\\", "/").lstrip("/")
            if not target or ".." in Path(target).parts:
                continue
            dirs.append((models_root / target).parent)
    seen = set()
    for d in dirs:
        key = str(d)
        if key in seen:
            continue
        seen.add(key)
        existed = d.is_dir()
        d.mkdir(parents=True, exist_ok=True)
        created.append(d)
        if not existed:
            log(f"[volume] created {d}")
    return created


def host_of(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").lower()


def is_hf(url: str) -> bool:
    host = host_of(url)
    return host == "huggingface.co" or host.endswith(".huggingface.co")


def is_civitai(url: str) -> bool:
    host = host_of(url)
    return host == "civitai.com" or host.endswith(".civitai.com")


def with_civitai_token(url: str, token: str) -> str:
    if not token or not is_civitai(url):
        return url
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    if not any(k == "token" for k, _ in query):
        query.append(("token", token))
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), parts.fragment))


def hf_token() -> str:
    return (os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN") or "").strip()


def civitai_token() -> str:
    return (os.environ.get("CIVITAI_TOKEN") or "").strip()


def auth_headers(url: str) -> dict[str, str]:
    headers = {"User-Agent": "ixalon-studio-volume-setup/1.0"}
    if is_hf(url):
        tok = hf_token()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
    elif is_civitai(url):
        tok = civitai_token()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
    return headers


def terms_url_for(item: dict, url: str) -> str:
    if item.get("terms_url"):
        return str(item["terms_url"])
    if is_hf(url):
        parts = urllib.parse.urlparse(url).path.strip("/").split("/")
        if len(parts) >= 2:
            return f"https://huggingface.co/{parts[0]}/{parts[1]}"
    if is_civitai(url):
        return "https://civitai.com/"
    return url


def explain_auth_failure(item: dict, url: str, code: int) -> None:
    target = item.get("target")
    terms = terms_url_for(item, url)
    log(f"[volume] [auth] HTTP {code} for {target}")
    if is_hf(url):
        log(f"[volume]   Hugging Face refused the download. If this repo is gated, open {terms}")
        log("[volume]   accept the terms while signed in, then export HF_TOKEN with a read token and rerun.")
        log("[volume]   Token page: https://huggingface.co/settings/tokens")
    elif is_civitai(url):
        log(f"[volume]   Civitai refused the download. Open {terms} and confirm the file is available to your account.")
        log("[volume]   Create an API token at https://civitai.com/user/account and export CIVITAI_TOKEN, then rerun.")
    else:
        log(f"[volume]   Download was unauthorized. Check access at {terms}")


class DownloadError(Exception):
    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def download_with_curl(url: str, part: Path, headers: dict[str, str]) -> None:
    curl = shutil.which("curl")
    if not curl:
        raise DownloadError("curl not found")
    cmd = [curl, "-L", "--fail", "--retry", "3", "-C", "-", "--progress-bar", "-o", str(part)]
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.append(url)
    import subprocess
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise DownloadError(f"curl exited {proc.returncode}", code=proc.returncode)


def download_with_urllib(url: str, part: Path, headers: dict[str, str], timeout: int) -> None:
    existing = part.stat().st_size if part.is_file() else 0
    req_headers = dict(headers)
    if existing > 0:
        req_headers["Range"] = f"bytes={existing}-"
    req = urllib.request.Request(url, headers=req_headers)
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        raise DownloadError(f"HTTP {e.code}", code=e.code) from e
    with resp:
        status = getattr(resp, "status", 200)
        mode = "ab" if existing > 0 and status == 206 else "wb"
        if mode == "wb":
            existing = 0
        total = resp.headers.get("Content-Length")
        total_n = int(total) + existing if total and total.isdigit() else None
        done = existing
        last_pct = -1
        with part.open(mode) as fh:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                if total_n:
                    pct = int(done * 100 / total_n)
                    if pct != last_pct and (pct % 5 == 0 or pct == 100):
                        log(f"[volume]   {pct}% ({done}/{total_n} bytes)")
                        last_pct = pct
                elif done == existing + len(chunk) or done % (32 * 1024 * 1024) < 1024 * 1024:
                    log(f"[volume]   {done} bytes")


def is_complete(dest: Path) -> bool:
    """Present when non-empty and no partial marker (<name>.part) sits beside it."""
    part = dest.with_name(dest.name + ".part")
    try:
        return dest.is_file() and dest.stat().st_size > 0 and not part.exists()
    except OSError:
        return False


def download_file(item: dict, url: str, dest: Path, timeout: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    headers = auth_headers(url)
    fetch_url = url
    if is_civitai(url):
        fetch_url = with_civitai_token(url, civitai_token())
    log(f"[volume] downloading {item.get('target')}")
    # Prefer curl -C - when available; fall back to urllib Range requests.
    if shutil.which("curl"):
        try:
            download_with_curl(fetch_url, part, headers)
        except DownloadError:
            # curl --fail hides the status. Probe with urllib so 401/403 can be explained.
            download_with_urllib(fetch_url, part, headers, timeout)
    else:
        download_with_urllib(fetch_url, part, headers, timeout)
    if not part.is_file() or part.stat().st_size == 0:
        raise DownloadError("download produced an empty file")
    if not dest.exists():
        try:
            part.replace(dest)
            return
        except OSError:
            pass
    # Object-backed volumes (RunPod Global Volumes) may not support rename:
    # copy the finished bytes into the final filename, then drop the .part file.
    # If the copy fails midway, .part is kept so the next run re-checks the file.
    with part.open("rb") as src, dest.open("wb") as out:
        shutil.copyfileobj(src, out, 8 * 1024 * 1024)
    try:
        part.unlink()
    except OSError:
        pass


def needs_hf_token(item: dict) -> bool:
    url = item.get("url")
    return bool(url) and bool(item.get("gated")) and is_hf(str(url))


def needs_civitai_token(item: dict) -> bool:
    url = item.get("url")
    return bool(url) and bool(item.get("auth_required")) and is_civitai(str(url))


def selected_entries(manifest: dict, packs: list[str]) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    packs_map = manifest.get("packs") or {}
    for pack in packs:
        for item in (packs_map.get(pack) or {}).get("files") or []:
            rel = str(item.get("target") or "").replace("\\", "/").lstrip("/")
            if rel in seen:
                continue
            seen.add(rel)
            out.append(item)
    return out


def preflight_auth(manifest: dict, packs: list[str], workspace: Path, dry_run: bool, models_root: Path | None = None) -> None:
    """Warn about gated Hugging Face and Civitai entries whose token is missing.

    Prints the terms pages to accept first and how to supply tokens. On an
    interactive terminal (and not during --dry-run) offers a hidden prompt for
    each missing token. Token values are never printed.
    """
    entries = selected_entries(manifest, packs)

    def missing_file(item: dict) -> bool:
        rel = str(item.get("target") or "").replace("\\", "/").lstrip("/")
        dest = (models_root or (workspace / "models")) / rel
        return not is_complete(dest)

    hf_items = [i for i in entries if needs_hf_token(i) and missing_file(i)]
    civ_items = [i for i in entries if needs_civitai_token(i) and missing_file(i)]
    need_hf = bool(hf_items) and not hf_token()
    need_civ = bool(civ_items) and not civitai_token()
    if not need_hf and not need_civ:
        if hf_items:
            log(f"[volume] HF_TOKEN is set; {len(hf_items)} gated Hugging Face file(s) will use it.")
        if civ_items:
            log(f"[volume] CIVITAI_TOKEN is set; {len(civ_items)} Civitai file(s) will use it.")
        return

    log("")
    log("[volume] ===== Pre-flight Gated / Auth Checklist =====")
    if need_hf:
        log("[volume] Gated Hugging Face files need HF_TOKEN, and the terms must be accepted first:")
        for terms in sorted({terms_url_for(i, str(i["url"])) for i in hf_items}):
            log(f"[volume]   1. Sign in and accept the terms at {terms}")
        for i in hf_items:
            log(f"[volume]      - {i['target']}")
        log("[volume]   2. Create a read token at https://huggingface.co/settings/tokens")
    if need_civ:
        log("[volume] Civitai files need CIVITAI_TOKEN (Civitai requires a signed-in download):")
        for terms in sorted({terms_url_for(i, str(i["url"])) for i in civ_items}):
            log(f"[volume]   - {terms}")
        log("[volume]   Create an API key at https://civitai.com/user/account (API Keys section).")
    log("[volume] Pass the keys either way:")
    env_bits = " ".join(x for x, need in (("HF_TOKEN=...", need_hf), ("CIVITAI_TOKEN=...", need_civ)) if need)
    flag_bits = " ".join(x for x, need in (("--hf-token ...", need_hf), ("--civitai-token ...", need_civ)) if need)
    log(f"[volume]   {env_bits} python3 setup_runpod_volume.py --workspace {workspace} --all")
    log(f"[volume]   python3 setup_runpod_volume.py --workspace {workspace} --all {flag_bits}")

    interactive = sys.stdin.isatty() and not dry_run
    if interactive:
        if need_hf:
            try:
                value = getpass.getpass("Hugging Face token (input hidden, Enter to skip): ").strip()
            except (EOFError, KeyboardInterrupt):
                value = ""
            if value:
                os.environ["HF_TOKEN"] = value
                need_hf = False
                log("[volume] HF_TOKEN received.")
        if need_civ:
            try:
                value = getpass.getpass("Civitai API key (input hidden, Enter to skip): ").strip()
            except (EOFError, KeyboardInterrupt):
                value = ""
            if value:
                os.environ["CIVITAI_TOKEN"] = value
                need_civ = False
                log("[volume] CIVITAI_TOKEN received.")
    if need_hf or need_civ:
        missing = " and ".join(x for x, need in (("HF_TOKEN", need_hf), ("CIVITAI_TOKEN", need_civ)) if need)
        log(f"[volume] Continuing without {missing}. Public files still download; files that need the missing key will fail with HTTP 401/403 and can be retried later.")
    log("[volume] ==============================================")
    log("")


def choose_groups(args: argparse.Namespace) -> list[str]:
    if args.all:
        return list(GROUP_ALIASES["all"])
    if args.group:
        chosen: list[str] = []
        for raw in args.group.split(","):
            name = raw.strip().lower()
            if not name:
                continue
            if name not in GROUP_ALIASES:
                raise ValueError(
                    "Unknown group %r. Use core, krea, anima, wan, h3, upscale, edit, llm, or all." % raw
                )
            for pack in GROUP_ALIASES[name]:
                if pack not in chosen:
                    chosen.append(pack)
        return chosen
    if sys.stdin.isatty():
        log("Select model groups to download:")
        log("  1) core    folders only")
        log("  2) krea")
        log("  3) anima")
        log("  4) wan")
        log("  5) h3")
        log("  6) upscale")
        log("  7) edit")
        log("  8) llm")
        log("  9) all")
        answer = input("Groups (comma-separated names or numbers) [all]: ").strip().lower()
        if not answer:
            return list(GROUP_ALIASES["all"])
        numbers = {
            "1": "core",
            "2": "krea",
            "3": "anima",
            "4": "wan",
            "5": "h3",
            "6": "upscale",
            "7": "edit",
            "8": "llm",
            "9": "all",
        }
        names = []
        for part in answer.split(","):
            token = part.strip()
            names.append(numbers.get(token, token))
        ns = argparse.Namespace(all=False, group=",".join(names))
        return choose_groups(ns)
    log("[volume] No --group given and stdin is not interactive; selecting all groups.")
    return list(GROUP_ALIASES["all"])


def run(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).expanduser().resolve()
    if args.models_dir:
        models_root = Path(args.models_dir).expanduser().resolve()
    elif os.environ.get("MODELS_DIR", "").strip() not in ("", "/workspace/models"):
        models_root = Path(os.environ["MODELS_DIR"].strip()).expanduser().resolve()
    else:
        models_root = workspace / "models"
    manifest_path = Path(args.manifest).expanduser()
    if not manifest_path.is_file():
        log(f"[volume] ERROR: manifest not found: {manifest_path}")
        return 2
    manifest = load_manifest(manifest_path)
    try:
        packs = choose_groups(args)
    except ValueError as exc:
        log(f"[volume] ERROR: {exc}")
        return 2

    log(f"[volume] workspace: {workspace}")
    log(f"[volume] models dir: {models_root}")
    log(f"[volume] manifest: {manifest_path}")
    log(f"[volume] groups: {', '.join(packs) if packs else 'core (folders only)'}")
    if args.dry_run:
        log("[volume] dry-run: creating folders only, no model downloads")

    if args.hf_token:
        os.environ["HF_TOKEN"] = args.hf_token.strip()
    if args.civitai_token:
        os.environ["CIVITAI_TOKEN"] = args.civitai_token.strip()

    preflight_auth(manifest, packs, workspace, args.dry_run, models_root)

    create_tree(workspace, manifest, models_root)

    wm = workspace / "studio_data" / "watermark.png"
    if wm.is_file() and wm.stat().st_size > 0:
        log(f"[volume] watermark exists: {wm}")
    elif args.dry_run:
        write_placeholder_watermark(wm)
        log(f"[volume] wrote placeholder watermark: {wm}")
    else:
        write_placeholder_watermark(wm)
        log(f"[volume] wrote placeholder watermark: {wm}")

    prompts = workspace / "studio_data" / "prompts"
    log(f"[volume] Describe prompts: put describe_krea.txt, describe_krea-real.txt, and describe_anima.txt in {prompts}")
    log("[volume] If those files are missing, Studio uses its bundled placeholder Describe prompts.")

    summary = {"skipped": 0, "downloaded": 0, "planned": 0, "manual": 0, "failed": 0}
    seen: set[str] = set()
    packs_map = manifest.get("packs") or {}

    for pack in packs:
        meta = packs_map.get(pack)
        if not meta:
            log(f"[volume] WARN: pack {pack} is not in the manifest")
            continue
        log(f"[volume] === {pack}: {meta.get('description', '')} ===")
        for item in meta.get("files") or []:
            rel = str(item["target"]).replace("\\", "/").lstrip("/")
            if rel in seen:
                continue
            seen.add(rel)
            dest = models_root / rel
            if is_complete(dest):
                log(f"[volume] [skip] exists: {rel}")
                summary["skipped"] += 1
                continue
            url = item.get("url")
            if not url:
                hint = item.get("source_hint") or "copy this file onto the volume"
                log(f"[volume] [manual] {rel} ({hint})")
                summary["manual"] += 1
                continue
            if args.dry_run:
                auth = ""
                if item.get("auth_required") and is_civitai(url):
                    auth = " (Civitai may require CIVITAI_TOKEN)"
                elif item.get("gated"):
                    auth = " (gated; needs HF_TOKEN after accepting terms)"
                log(f"[volume] [dry-run] would download {rel} <- {url}{auth}")
                summary["planned"] += 1
                continue
            try:
                download_file(item, url, dest, timeout=args.timeout)
                log(f"[volume] [ok] {rel}")
                summary["downloaded"] += 1
            except DownloadError as exc:
                summary["failed"] += 1
                if exc.code in (401, 403):
                    explain_auth_failure(item, url, exc.code)
                else:
                    log(f"[volume] [fail] {rel}: {exc}")
            except Exception as exc:
                summary["failed"] += 1
                log(f"[volume] [fail] {rel}: {exc}")

    log(
        "[volume] done: downloaded={downloaded} planned={planned} skipped={skipped} manual={manual} failed={failed}".format(
            **summary
        )
    )
    return 1 if summary["failed"] else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Populate a RunPod Network Volume for Ixalon Studio")
    ap.add_argument("--workspace", default=os.environ.get("WORKSPACE", "/workspace"), help="Volume root (default: /workspace)")
    ap.add_argument("--models-dir", default=None, help="Model root (default: MODELS_DIR env if set to a non-default path, else <workspace>/models). Use /workspace-global/models for a RunPod Global Volume.")
    ap.add_argument("--manifest", default=str(HERE / "models.manifest.json"), help="Path to models.manifest.json")
    ap.add_argument("--group", default=None, help="Comma-separated groups: core, krea, anima, wan, h3, upscale, edit, llm, all")
    ap.add_argument("--all", action="store_true", help="Download every pack")
    ap.add_argument("--dry-run", action="store_true", help="Create folders and list actions without downloading")
    ap.add_argument("--timeout", type=int, default=300, help="HTTP timeout in seconds")
    ap.add_argument("--hf-token", default=None, help="Hugging Face read token for gated repos (default: HF_TOKEN env var)")
    ap.add_argument("--civitai-token", default=None, help="Civitai API key for Civitai downloads (default: CIVITAI_TOKEN env var)")
    args = ap.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
