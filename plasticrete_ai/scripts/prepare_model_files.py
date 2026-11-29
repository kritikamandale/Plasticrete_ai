"""Materialize model files when a deployment checkout contains Git LFS pointers."""

import hashlib
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
MEDIA = "https://media.githubusercontent.com/media/kritikamandale/Plasticrete_ai"


def prepare(path: Path, revision: str) -> None:
    with path.open("rb") as source:
        if source.readline(128).rstrip() != b"version https://git-lfs.github.com/spec/v1":
            return
        pointer = dict(line.split(maxsplit=1) for line in source.read().decode().splitlines())

    oid = pointer["oid"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", oid):
        raise ValueError(f"Invalid LFS checksum in {path}")
    relative = path.relative_to(ROOT).as_posix()
    url = f"{MEDIA}/{quote(revision, safe='')}/plasticrete_ai/{quote(relative)}"
    print(f"Fetching {relative}", flush=True)
    digest = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
    try:
        with urlopen(url, timeout=90) as response, temporary.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
        if temporary.stat().st_size != int(pointer["size"]) or oid != f"sha256:{digest.hexdigest()}":
            raise ValueError(f"Downloaded model failed LFS verification: {relative}")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    revision = os.environ.get("RAILWAY_GIT_COMMIT_SHA") or "main"
    for model in sorted((ROOT / "models").rglob("*")):
        if model.is_file():
            prepare(model, revision)
