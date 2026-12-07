from pathlib import Path
import hashlib

import pytest
from scripts.ingest_corpus import load_corpus, ingest_corpus

pytestmark = pytest.mark.unit


def test_manifest_detects_changed_pdf_before_ingestion(tmp_path):
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"changed")
    manifest = {"documents": [{"filename": "sample.pdf", "sha256": hashlib.sha256(b"original").hexdigest()}]}
    with pytest.raises(ValueError, match="SHA256"):
        load_corpus(tmp_path, manifest)


def test_batch_stops_on_failed_document_and_preserves_order(tmp_path):
    seen = []
    def run(args, **kwargs):
        import subprocess
        seen.append(Path(args[-1]).name)
        if seen[-1] == "b.pdf":
            raise subprocess.CalledProcessError(1, args)
    files = [tmp_path / name for name in ("a.pdf", "b.pdf", "c.pdf")]
    import subprocess
    with pytest.raises(subprocess.CalledProcessError):
        ingest_corpus(files, run=run)
    assert seen == ["a.pdf", "b.pdf"]
