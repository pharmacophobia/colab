#!/usr/bin/env python3
"""OpenAI-compatible Python client for the Colab Qwen3.8-27B Abliterated endpoint.

Usage:
    # 1. Quick test with CLI flags (or set QWEN_BASE_URL and QWEN_API_KEY env vars):
    python3 client_test.py --base-url "https://YOUR-TUNNEL.trycloudflare.com/v1" --api-key "YOUR_API_KEY"

    # 2. Optional: Also auto-register the endpoint + encrypted API key in NexusFlow AI Studio:
    python3 client_test.py --base-url "https://YOUR-TUNNEL.trycloudflare.com/v1" --api-key "YOUR_API_KEY" --register-nexusflow
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from openai import AuthenticationError, OpenAI
except ModuleNotFoundError:
    _venv_py = Path(__file__).resolve().parent / ".venv" / "bin" / "python"
    if (
        __name__ == "__main__"
        and sys.argv
        and sys.argv[0] not in ("", "-c")
        and _venv_py.exists()
        and Path(sys.prefix).resolve() != _venv_py.parent.parent.resolve()
    ):
        os.execv(str(_venv_py), [str(_venv_py), *sys.argv])
    OpenAI = None  # type: ignore[assignment,misc]
    AuthenticationError = Exception  # type: ignore[assignment,misc]

DEFAULT_MODEL = "qwen3.8:27b"


def test_endpoint(base_url: str, api_key: str, model: str, prompt: str) -> None:
    base_url = base_url.rstrip("/")
    if not base_url.endswith("/v1"):
        base_url = f"{base_url}/v1"

    # 1. Verify unauthorized requests are rejected with 401
    print(f"[1/3] Verifying 401 auth guard on {base_url} ...")
    bad_client = OpenAI(base_url=base_url, api_key="invalid-test-token")
    try:
        bad_client.models.list()
        print("WARNING: Endpoint accepted an invalid API key (expected 401)!", file=sys.stderr)
    except AuthenticationError:
        print("      OK -> Invalid API key rejected with HTTP 401 Unauthorized.")

    # 2. List models with valid key
    print("[2/3] Authenticating and listing models ...")
    client = OpenAI(base_url=base_url, api_key=api_key)
    models = [m.id for m in client.models.list().data]
    print(f"      OK -> Available models: {models}")

    # 3. Stream a chat completion
    print(f"[3/3] Streaming completion from '{model}':\n" + "-" * 60)
    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a concise technical assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print("\n" + "-" * 60 + "\nDone!")


def register_in_nexusflow(base_url: str, api_key: str, model: str, name: str = "ColabQwen") -> None:
    """Register the Colab endpoint and encrypted Bearer key in local NexusFlow AI Studio."""
    nf_root = Path("/home/k/NexusFlow")
    if not nf_root.is_dir():
        print(f"NexusFlow directory not found at {nf_root}; skipping registration.")
        return

    base_url = base_url.rstrip("/")
    if not base_url.endswith("/v1"):
        base_url = f"{base_url}/v1"

    nf_py = nf_root / ".venv" / "bin" / "python"
    python_bin = str(nf_py) if nf_py.is_file() else sys.executable
    helper = (
        "import json, sys; "
        f"sys.path.insert(0, {str(nf_root)!r}); "
        "from nexusflow.config import CustomEndpointConfig, get_config; "
        "p = json.loads(sys.stdin.read()); "
        "cfg = get_config(); "
        "cfg.settings.custom_endpoints = [ep for ep in cfg.settings.custom_endpoints if ep.name != p['name']]; "
        "cfg.settings.custom_endpoints.append(CustomEndpointConfig(name=p['name'], base_url=p['base_url'], default_model=p['model'])); "
        "cfg.settings.default_model = f\"[Custom:{p['name']}] {p['model']}\"; "
        "cfg.save_settings(); "
        "cfg.vault.set_secret('custom:' + p['name'], p['api_key'])"
    )
    payload = json.dumps({"name": name, "base_url": base_url, "api_key": api_key, "model": model})
    subprocess.run([python_bin, "-c", helper], input=payload, text=True, check=True)
    print(
        f"\nRegistered in NexusFlow AI Studio:\n"
        f"  Selector : [Custom:{name}] {model}\n"
        f"  Base URL : {base_url}\n"
        f"  Vault Key: custom:{name} (Fernet-encrypted)"
    )
    register_in_alphaforge(base_url, api_key, model)


def register_in_alphaforge(base_url: str, api_key: str, model: str) -> None:
    """Register the Colab GPU endpoint & Bearer key as a selectable option in AlphaForge Studio & DevTeam Alpha."""
    base_url = base_url.rstrip("/")
    if not base_url.endswith("/v1"):
        base_url = f"{base_url}/v1"

    cfg_dir = Path.home() / ".config" / "alphaforge"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = cfg_dir / "settings.json"
    data: dict = {}
    if cfg_path.is_file():
        try:
            loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            pass

    data["colab_qwen_base_url"] = base_url
    data["colab_qwen_api_key"] = api_key
    data["colab_qwen_models"] = {
        "discovery_model": model,
        "architect_model": model,
        "coder_model": model,
        "reviewer_model": model,
    }
    if data.get("provider") == "colab_qwen":
        data["base_url"] = base_url
        data["api_key"] = api_key
        data.update(data["colab_qwen_models"])

    cfg_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(cfg_path, 0o600)
    except OSError:
        pass
    print(
        f"\nRegistered in AlphaForge Studio & DevTeam Alpha:\n"
        f"  AlphaForge Provider: Colab GPU (Qwen3.8-27B) -> {model}\n"
        f"  DevTeam Alpha Model: [Colab GPU] {model}\n"
        f"  Config File        : {cfg_path} (0600)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Test & connect Colab Qwen3.8-27B OpenAI endpoint")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("QWEN_BASE_URL", ""),
        help="Colab tunnel BASE_URL ending in /v1 (or set QWEN_BASE_URL)",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("QWEN_API_KEY", ""),
        help="Bearer API_KEY printed by Colab Step 4 (or set QWEN_API_KEY)",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Model ID (default: {DEFAULT_MODEL})")
    parser.add_argument(
        "--prompt",
        default="Confirm your model architecture and respond in two crisp sentences.",
        help="Test prompt to stream",
    )
    parser.add_argument(
        "--register-nexusflow",
        action="store_true",
        help="Also save BASE_URL + encrypted API_KEY into local NexusFlow AI Studio",
    )
    args = parser.parse_args()

    if not args.base_url or not args.api_key:
        parser.error("Provide --base-url and --api-key (or set QWEN_BASE_URL and QWEN_API_KEY).")

    test_endpoint(args.base_url, args.api_key, args.model, args.prompt)
    if args.register_nexusflow:
        register_in_nexusflow(args.base_url, args.api_key, args.model)


if __name__ == "__main__":
    main()
