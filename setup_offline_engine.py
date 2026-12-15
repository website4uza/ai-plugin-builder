"""One-click setup helper for the local KoboldCpp engine and GGUF coding model.

Uses only Python standard library modules to:
1. Create a `models/` directory in the workspace.
2. Fetch the latest official LostRuins/koboldcpp release and download
   `koboldcpp-oldpc.exe` (with fallback to `koboldcpp-nocuda.exe`).
3. Download `Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf` from
   `Qwen/Qwen2.5-Coder-3B-Instruct-GGUF` on Hugging Face into `models/`.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

GITHUB_LATEST_RELEASE_API = (
    "https://api.github.com/repos/LostRuins/koboldcpp/releases/latest"
)
HF_REPO_ID = "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF"
HF_API_URL = f"https://huggingface.co/api/models/{HF_REPO_ID}"
TARGET_MODEL_FILENAME = "Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf"
USER_AGENT = "AI-Plugin-Builder-Setup/1.0"


def format_size(num_bytes: float) -> str:
    """Format byte counts into human-readable MB/GB units."""
    if num_bytes >= 1024**3:
        return f"{num_bytes / (1024**3):.2f} GB"
    return f"{num_bytes / (1024**2):.1f} MB"


def download_file(url: str, dest_path: str, label: str) -> None:
    """Download a file with streaming progress and atomic rename."""
    tmp_path = f"{dest_path}.part"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT},
        method="GET",
    )
    print(f"\nDownloading {label}...")
    print(f"  Source: {url}")
    print(f"  Target: {dest_path}")

    with urllib.request.urlopen(req, timeout=60) as resp:
        total_header = resp.headers.get("Content-Length")
        total_bytes = int(total_header) if total_header and total_header.isdigit() else 0
        downloaded = 0
        chunk_size = 1024 * 1024  # 1 MB

        with open(tmp_path, "wb") as out_fh:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out_fh.write(chunk)
                downloaded += len(chunk)
                if total_bytes > 0:
                    pct = min(100.0, (downloaded / total_bytes) * 100.0)
                    filled = int(pct // 4)
                    bar = "#" * filled + "-" * (25 - filled)
                    sys.stdout.write(
                        f"\r  [{bar}] {pct:5.1f}% ({format_size(downloaded)} / {format_size(total_bytes)})"
                    )
                else:
                    sys.stdout.write(f"\r  Downloaded {format_size(downloaded)}...")
                sys.stdout.flush()

    print()
    os.replace(tmp_path, dest_path)
    print(f"  Completed: {dest_path}")


def ensure_koboldcpp(workspace_dir: str) -> str:
    """Download koboldcpp-oldpc.exe (or koboldcpp-nocuda.exe fallback) if missing."""
    preferred = os.path.join(workspace_dir, "koboldcpp-oldpc.exe")
    fallback = os.path.join(workspace_dir, "koboldcpp-nocuda.exe")

    for existing in (preferred, fallback):
        if os.path.isfile(existing) and os.path.getsize(existing) > 0:
            print(f"KoboldCpp executable already present: {existing}")
            return existing

    print("Fetching latest LostRuins/koboldcpp release metadata from GitHub...")
    req = urllib.request.Request(
        GITHUB_LATEST_RELEASE_API,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    assets = release.get("assets") or []
    asset_map = {
        str(asset.get("name", "")).lower(): asset for asset in assets if isinstance(asset, dict)
    }

    chosen = asset_map.get("koboldcpp-oldpc.exe") or asset_map.get("koboldcpp-nocuda.exe")
    if not chosen:
        available_exes = [
            name for name in sorted(asset_map.keys()) if name.endswith(".exe")
        ]
        raise RuntimeError(
            "Could not find koboldcpp-oldpc.exe or koboldcpp-nocuda.exe in the latest release. "
            f"Available .exe assets: {', '.join(available_exes) or 'none'}"
        )

    asset_name = str(chosen["name"])
    download_url = str(chosen["browser_download_url"])
    dest_path = os.path.join(workspace_dir, asset_name)
    download_file(download_url, dest_path, asset_name)
    return dest_path


def resolve_hf_gguf_url() -> str:
    """Resolve the exact Q4_K_M GGUF file URL from Hugging Face API."""
    try:
        req = urllib.request.Request(
            HF_API_URL,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            meta = json.loads(resp.read().decode("utf-8"))
        siblings = meta.get("siblings") or []
        for item in siblings:
            rfilename = str(item.get("rfilename", ""))
            if rfilename.lower() == TARGET_MODEL_FILENAME.lower():
                return (
                    f"https://huggingface.co/{HF_REPO_ID}/resolve/main/"
                    f"{rfilename}?download=true"
                )
        for item in siblings:
            rfilename = str(item.get("rfilename", ""))
            if "q4_k_m" in rfilename.lower() and rfilename.lower().endswith(".gguf"):
                return (
                    f"https://huggingface.co/{HF_REPO_ID}/resolve/main/"
                    f"{rfilename}?download=true"
                )
    except Exception as exc:
        print(f"Warning: Could not query Hugging Face API ({exc}); trying default path.")

    return (
        f"https://huggingface.co/{HF_REPO_ID}/resolve/main/"
        f"{TARGET_MODEL_FILENAME.lower()}?download=true"
    )


def ensure_gguf_model(models_dir: str) -> str:
    """Ensure the compact Qwen2.5-Coder-3B-Instruct Q4_K_M GGUF model is present."""
    os.makedirs(models_dir, exist_ok=True)
    target_path = os.path.join(models_dir, TARGET_MODEL_FILENAME)

    # Check exact or case-insensitive match already on disk.
    for fname in os.listdir(models_dir):
        full = os.path.join(models_dir, fname)
        if (
            os.path.isfile(full)
            and fname.lower().endswith(".gguf")
            and "q4_k_m" in fname.lower()
            and os.path.getsize(full) > 0
        ):
            print(f"GGUF coding model already present: {full}")
            return full

    candidate_urls = [resolve_hf_gguf_url()]
    fallback_urls = [
        f"https://huggingface.co/{HF_REPO_ID}/resolve/main/{TARGET_MODEL_FILENAME}?download=true",
        f"https://huggingface.co/{HF_REPO_ID}/resolve/main/{TARGET_MODEL_FILENAME.lower()}?download=true",
    ]
    for u in fallback_urls:
        if u not in candidate_urls:
            candidate_urls.append(u)

    last_error: Exception | None = None
    for url in candidate_urls:
        try:
            download_file(url, target_path, TARGET_MODEL_FILENAME)
            return target_path
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code == 404:
                continue
            raise

    raise RuntimeError(
        f"Failed to download {TARGET_MODEL_FILENAME} from Hugging Face: {last_error}"
    )


def main() -> int:
    workspace_dir = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.join(workspace_dir, "models")
    os.makedirs(models_dir, exist_ok=True)

    print("=== Offline AI Engine Setup (KoboldCpp + Qwen2.5-Coder-3B) ===")
    print(f"Workspace: {workspace_dir}")
    print(f"Models dir: {models_dir}")

    try:
        exe_path = ensure_koboldcpp(workspace_dir)
        model_path = ensure_gguf_model(models_dir)
    except Exception as exc:
        print(f"\nERROR: Setup failed: {exc}", file=sys.stderr)
        return 1

    print("\n=== Setup Complete ===")
    print(f"KoboldCpp: {exe_path}")
    print(f"Model:     {model_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
