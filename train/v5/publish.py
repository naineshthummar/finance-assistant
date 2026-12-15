"""Publish only the verified V5 run from its Kaggle archive."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).parent
REPO = "Naineeshthummar/finance-assistant-v5"
ARCHIVE = "8f471b41c768d83b89d5db4d871cc8cae425db96b9f349e2f46c52dec0d835f8"
WEIGHTS = "d9e42dfd928e72e85590c4cfde12b192ee999d14a0682d82813d809423eda044"


def stage(path: Path, folder: Path) -> None:
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Unexpected V5 archive")
    with zipfile.ZipFile(path) as src:
        for name in ("adapter_config.json", "adapter_model.safetensors", "loss.csv", "loss.png"):
            (folder / name).write_bytes(src.read(name))
    if hashlib.sha256((folder / "adapter_model.safetensors").read_bytes()).hexdigest() != WEIGHTS:
        raise ValueError("Unexpected weights")
    cfg = json.loads((folder / "adapter_config.json").read_text())
    if cfg["base_model_name_or_path"] != "Qwen/Qwen2.5-1.5B-Instruct" or cfg["r"] != 16:
        raise ValueError("Unexpected adapter config")
    (folder / "README.md").write_bytes((ROOT / "model-card.md").read_bytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--publish", action="store_true", help="Create a new public Hugging Face model")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        stage(args.archive, Path(tmp))
        print("Verified V5 archive and adapter")
        if args.publish:
            from huggingface_hub import HfApi
            api = HfApi()
            api.create_repo(repo_id=REPO, repo_type="model", private=False, exist_ok=False)
            print(api.upload_folder(folder_path=tmp, repo_id=REPO, commit_message="Publish verified V5 experiment"))


if __name__ == "__main__":
    main()
