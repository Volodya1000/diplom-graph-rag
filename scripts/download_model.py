"""Download the pinned Gemma 4 E4B FP8 checkpoint for vLLM."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

MODEL_ID = "axteam/gemma-4-E4B-it-FP8-dynamic"
MODEL_REVISION = "9e8f7be59df2ed8b164c2878e59eb2a16beba0ec"
MODEL_FORMAT = "FP8 E4M3 W8A8 (dynamic activations, compressed-tensors)"
DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "gemma-4-e4b-fp8"

# File sizes and SHA-256 digests for the pinned Hugging Face revision.
FILES = {
    "README.md": (13_016, "67ca92a2162b834ea6db06fe0f69b2b534f9f9a1c134f7e3f177c30b2bfad7b0"),
    "chat_template.jinja": (18_569, "0a2c8073c878ab1da004bee933a998606537bbb62016310352c7285c3f01c5b5"),
    "config.json": (6_660, "3d52eabab9e89540eb6d96b9ced550588aacbf3c2bb7fead58d717f9e1229e0e"),
    "generation_config.json": (208, "d4226bbe3117d2d253ba4609720ba82c6c4ce4627a9a6ae05387c78983ac03de"),
    "model.safetensors": (12_049_818_428, "000d326f289cae70afe3765dfded1520c1400933e30dcc17c4341e9fccd01057"),
    "model.safetensors.index.json": (211_376, "b5dcb761abb6f01b06f8b9bdcd4e222276a8032593c1b2c0e09e9269c1e4d934"),
    "processor_config.json": (1_689, "32bdf45d2ad4cc29a0822ddd157a182de76644f0419a6228d151495256e9813c"),
    "tokenizer.json": (32_169_626, "cc8d3a0ce36466ccc1278bf987df5f71db1719b9ca6b4118264f45cb627bfe0f"),
    "tokenizer_config.json": (3_082, "9f4fec4b1dc6ecddf8f4a92e9caea5971c0e67d81309f3f9066a2bee8c362633"),
}


def check_files(model_dir: Path, *, check_hashes: bool) -> list[str]:
    problems = []
    for name, (size, sha256) in FILES.items():
        path = model_dir / name
        if not path.is_file():
            problems.append(f"{name} is missing")
        elif path.stat().st_size != size:
            problems.append(f"{name} has the wrong size (expected {size:,} bytes)")
        elif check_hashes:
            with path.open("rb") as file:
                digest = hashlib.file_digest(file, "sha256").hexdigest()
            if digest != sha256:
                problems.append(f"{name} has the wrong SHA-256 digest")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-dir", type=Path, default=DEFAULT_MODEL_DIR)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="Show the pinned revision and local file sizes.")
    modes.add_argument("--check", action="store_true", help="Verify local file sizes and SHA-256 without downloading.")
    parser.add_argument("--force-download", action="store_true", help="Replace cached copies of the pinned files.")
    args = parser.parse_args()
    if args.force_download and (args.dry_run or args.check):
        parser.error("--force-download applies only when downloading")
    model_dir = args.local_dir.resolve()

    if args.dry_run:
        print(
            json.dumps(
                {
                    "repository": MODEL_ID,
                    "revision": MODEL_REVISION,
                    "format": MODEL_FORMAT,
                    "local_dir": str(model_dir),
                    "weights_bytes": FILES["model.safetensors"][0],
                    "weights_sha256": FILES["model.safetensors"][1],
                    "local_file_problems": check_files(model_dir, check_hashes=False),
                },
                indent=2,
            )
        )
        return 0

    if not args.check:
        from huggingface_hub import snapshot_download

        snapshot_download(
            MODEL_ID,
            revision=MODEL_REVISION,
            local_dir=model_dir,
            allow_patterns=list(FILES),
            token=False,
            force_download=args.force_download,
        )

    problems = check_files(model_dir, check_hashes=True)
    if problems:
        print(f"Checkpoint verification failed in {model_dir}", file=sys.stderr)
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    print(f"Verified {MODEL_ID} at {MODEL_REVISION} in {model_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
