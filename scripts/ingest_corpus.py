"""Verify and ingest the packaged PDFs in manifest order (no model calls with --verify-only)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load_corpus(folder: Path, manifest: dict) -> list[Path]:
    documents = manifest.get("documents", [])
    if not documents:
        raise ValueError("Empty corpus manifest")
    files = []
    for item in documents:
        name = item["filename"]
        if Path(name).name != name or not name.lower().endswith(".pdf"):
            raise ValueError(f"Invalid corpus filename: {name}")
        pdf = folder / name
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"SHA256 mismatch: {name}")
        files.append(pdf)
    if len(set(files)) != len(files):
        raise ValueError("Duplicate corpus filenames")
    return files


def ingest_corpus(files: list[Path], run=subprocess.run) -> None:
    for pdf in files:
        run([sys.executable, str(ROOT / "main.py"), "ingest", str(pdf)], check=True, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "corpus/manifest.json")
    parser.add_argument("--folder", type=Path, default=ROOT / "corpus/documents")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    files = load_corpus(args.folder, json.loads(args.manifest.read_text(encoding="utf-8")))
    print(f"Verified {len(files)} PDFs")
    if not args.verify_only:
        ingest_corpus(files)


if __name__ == "__main__":
    main()
