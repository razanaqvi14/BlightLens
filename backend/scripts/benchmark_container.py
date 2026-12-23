"""Load-test a running API and report latency. Memory limits belong to the container:

    docker run -d --name blightlens-bench --memory 512m --memory-swap 512m --cpus 0.1 \
        -e PREDICT_RATE_PER_MINUTE=1000 -e PREDICT_RATE_GLOBAL_PER_MINUTE=1000 \
        -p 127.0.0.1:8001:8000 blightlens-api
    python backend/scripts/benchmark_container.py --container blightlens-bench

Prints JSON. Exits with an error when the peak exceeds --max-mb.
"""

from __future__ import annotations

import argparse
import io
import json
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

LEAF = Path(__file__).parents[1] / "tests" / "fixtures" / "late_blight_1.jpg"


def docker(*arguments: str) -> str:
    return subprocess.run(
        ["docker", *arguments], check=True, capture_output=True, text=True
    ).stdout.strip()


def cgroup_mb(container: str, name: str) -> float:
    return round(int(docker("exec", container, "cat", f"/sys/fs/cgroup/{name}")) / 2**20, 1)


def process_mb(container: str, field: str) -> float:
    status = docker("exec", container, "cat", "/proc/1/status")
    line = next(line for line in status.splitlines() if line.startswith(field))
    return round(int(line.split()[1]) / 1024, 1)


def phone_photo(progressive: bool) -> bytes:
    """A 24-megapixel JPEG, the largest accepted image. Progressive files need most memory."""
    with Image.open(LEAF) as leaf:
        large = leaf.convert("RGB").resize((6000, 4000), Image.Resampling.BILINEAR)
    grain = np.random.default_rng(0).integers(0, 12, (4000, 6000, 1), dtype=np.uint8)
    large = Image.fromarray(np.clip(np.asarray(large) // 2 * 2 + grain, 0, 255).astype(np.uint8))
    buffer = io.BytesIO()
    large.save(buffer, "JPEG", quality=70, progressive=progressive)
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--container", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8001")
    parser.add_argument("--requests", type=int, default=15)
    parser.add_argument("--max-mb", type=float, default=450)
    args = parser.parse_args()

    client = httpx.Client(base_url=args.url, timeout=120)
    while True:
        try:
            if client.get("/health/ready").status_code == 200:
                break
        except httpx.TransportError:
            pass
        time.sleep(0.2)
    logs = docker("logs", args.container).splitlines()
    loaded = next(json.loads(line) for line in logs if '"model loaded"' in line)
    report: dict[str, object] = {
        "startup": {
            "model_load_ms": loaded["load_ms"],
            "rss_mb": process_mb(args.container, "VmRSS"),
        }
    }

    def predict(data: bytes, explain: bool) -> dict:
        started = time.perf_counter()
        response = client.post(
            "/api/v1/predict", files={"image": ("leaf", data)}, data={"explain": str(explain)}
        )
        response.raise_for_status()
        return response.json()["timing"] | {"http_ms": (time.perf_counter() - started) * 1000}

    leaf = LEAF.read_bytes()
    for name, explain in (("prediction", False), ("prediction_with_heatmap", True)):
        rows = [predict(leaf, explain) for _ in range(args.requests)]
        report[name] = {
            f"{key}_median": round(statistics.median(row[key] for row in rows), 1)
            for key in ("inference_ms", "total_ms", "http_ms")
        }
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda _: predict(leaf, True), range(8)))
    for progressive in (False, True):
        photo = phone_photo(progressive)
        key = "photo_24mp_progressive" if progressive else "photo_24mp"
        report[key] = {"upload_mb": round(len(photo) / 2**20, 1), **predict(photo, True)}

    peak = cgroup_mb(args.container, "memory.peak")
    report["memory"] = {
        "process_peak_rss_mb": process_mb(args.container, "VmHWM"),
        "container_peak_mb_including_file_cache": peak,
        "limit_mb": args.max_mb,
    }
    print(json.dumps(report, indent=2))
    if report["memory"]["process_peak_rss_mb"] > args.max_mb:
        raise SystemExit("peak memory is too high for a 512 MB instance")


if __name__ == "__main__":
    main()
