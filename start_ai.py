"""Start the opt-in self-hosted CPU service with a verified adapter."""
import hashlib
import io
import os
from pathlib import Path
import urllib.request
from zipfile import ZipFile

URL = "https://huggingface.co/Naineeshthummar/finance-assistant-adapters/resolve/455b021c7b2fbfe541df8d71c60f182ab7a7d782/finance-evidence-v2.zip"
DIGEST = "bd6a15ca162ac289756eef79ec1622aab32bffe22c0c64ea52bebf2e657a51d4"


def prepare(cache):
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / "finance-evidence-v2.zip"
    if archive.exists():
        data = archive.read_bytes()
    else:
        print("Downloading Finance Assistant v2 adapter", flush=True)
        with urllib.request.urlopen(URL, timeout=90) as response:
            data = response.read(3_000_000)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise RuntimeError("Adapter checksum mismatch. See README for manual installation.")
    if not archive.exists():
        archive.write_bytes(data)
    folder = cache / "v2"
    folder.mkdir(exist_ok=True)
    with ZipFile(io.BytesIO(data)) as z:
        for name in ("adapter_model.safetensors", "adapter_config.json"):
            (folder / name).write_bytes(z.read(name))
    print("Verified adapter SHA-256", flush=True)
    return folder


ANNUAL_DIGEST = "77977a21d7302cc848e32e469a185e8219b62704f2ba7b29272e275e598e1b9d"


def prepare_annual(archive, cache):
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != ANNUAL_DIGEST:
        raise RuntimeError("Unexpected v3 archive. Use the original finance-v3.zip.")
    folder = cache / "annual-v3"
    folder.mkdir(parents=True, exist_ok=True)
    with ZipFile(io.BytesIO(data)) as z:
        for name in ("adapter_model.safetensors", "adapter_config.json"):
            (folder / name).write_bytes(z.read(name))
    return folder


if __name__ == "__main__":
    if os.getenv("ANNUAL_ZIP"):
        os.environ["ANNUAL_ADAPTER"] = str(prepare_annual(
            Path(os.environ["ANNUAL_ZIP"]), Path.home() / "cache"))
    os.environ["ADAPTER"] = str(prepare(Path.home() / "cache"))
    os.execvp("uvicorn", ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"])
