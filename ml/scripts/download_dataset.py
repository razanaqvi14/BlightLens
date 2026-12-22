"""Download the three PlantVillage potato classes used by this project.

Images come from the dataset authors' repository (raw/color). Every file is
checked against the Git blob hash published in the repository tree, and files
that are already present and valid are skipped, so the script can be re-run.

    python ml/scripts/download_dataset.py --out Data
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = "spMohanty/PlantVillage-Dataset"
CLASSES = ("Potato___Early_blight", "Potato___Late_blight", "Potato___healthy")


def fetch(url: str, attempts: int = 4) -> bytes:
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "dataset-downloader"})  # noqa: S310
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                return response.read()
        except OSError:
            if attempt == attempts - 1:
                raise
    raise AssertionError("unreachable")


def blob_sha(data: bytes) -> str:
    # SHA-1 is what Git publishes; it guards against transfer errors here, not attackers.
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def tree(ref: str) -> list[dict]:
    payload = json.loads(fetch(f"https://api.github.com/repos/{REPO}/git/trees/{ref}"))
    if payload.get("truncated"):
        raise RuntimeError(f"GitHub returned a truncated listing for {ref}")
    return payload["tree"]


def child(ref: str, name: str) -> str:
    return next(entry["sha"] for entry in tree(ref) if entry["path"] == name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("Data"))
    parser.add_argument("--workers", type=int, default=24)
    args = parser.parse_args()

    commit = json.loads(fetch(f"https://api.github.com/repos/{REPO}/commits/master"))["sha"]
    root = tree(commit)
    raw = next(entry["sha"] for entry in root if entry["path"] == "raw")
    color = child(raw, "color")
    jobs = [(entry["path"], entry["sha"]) for entry in root if entry["path"] == "leaf-map.json"]
    for name in CLASSES:
        files = tree(child(color, name))
        jobs += [(f"raw/color/{name}/{f['path']}", f["sha"]) for f in files if f["type"] == "blob"]

    def download(job: tuple[str, str]) -> str | None:
        source, sha = job
        target = (
            args.out / "Potato" / Path(source).relative_to("raw/color")
            if source.startswith("raw/")
            else args.out / source
        )
        if target.exists() and blob_sha(target.read_bytes()) == sha:
            return None
        try:
            data = fetch(
                f"https://raw.githubusercontent.com/{REPO}/{commit}/{urllib.parse.quote(source)}"
            )
        except OSError as error:
            return f"{source}: {error}"
        if blob_sha(data) != sha:
            return f"{source}: checksum mismatch"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return None

    with ThreadPoolExecutor(args.workers) as pool:
        failures = [error for error in pool.map(download, jobs) if error]
    print(f"{len(jobs) - len(failures)}/{len(jobs)} files verified (source commit {commit})")
    for error in failures[:20]:
        print("FAILED", error, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
