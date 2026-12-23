"""Create the sample leaves shown on the website and the images used by the backend tests.

    python ml/scripts/export_website_assets.py

Only held-out test leaves are used. Samples are picked from correctly classified photos,
closest to the class's median confidence, so they are typical and not the best cases.
"""

from __future__ import annotations

import argparse
import base64
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ml" / "src"), str(ROOT / "backend")]

import numpy as np
from PIL import Image

from app.ml.classifier import LeafClassifier
from app.ml.heatmap import render_heatmap
from app.ml.preprocessing import preprocess
from potato_ml.dataset import load_index, split_indices

FIXTURES_PER_CLASS = 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    args = parser.parse_args()

    classifier = LeafClassifier()
    data = load_index(args.data)
    test = split_indices(data)["test"]
    website = ROOT / "frontend" / "public" / "samples"
    fixtures = ROOT / "backend" / "tests" / "fixtures"
    for folder in (website, fixtures):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)

    samples = []
    for label, name in enumerate(classifier.labels):
        correct = []
        for index in test[data.labels[test] == label]:
            with Image.open(data.paths[index]) as image:
                result = classifier.classify(preprocess(image), explain=False)
            confidence = float(result.probabilities[label])
            sure = confidence >= classifier.threshold
            if result.probabilities.argmax() == label and sure:
                correct.append((confidence, index))
        median = float(np.median([confidence for confidence, _ in correct]))
        correct.sort(key=lambda item: (abs(item[0] - median), item[1]))

        # One photo per leaf, so that the fixtures are different leaves.
        chosen, seen = [], set()
        for item in correct:
            if data.leaves[item[1]] not in seen:
                chosen.append(item)
                seen.add(data.leaves[item[1]])
        for number, (_, index) in enumerate(chosen[:FIXTURES_PER_CLASS], start=1):
            shutil.copyfile(data.paths[index], fixtures / f"{name}_{number}.jpg")

        confidence, index = chosen[0]
        slug = name.replace("_", "-")
        shutil.copyfile(data.paths[index], website / f"{slug}.jpg")
        with Image.open(data.paths[index]) as image:
            cam = classifier.classify(preprocess(image), explain=True).cam
        overlay = render_heatmap(cam)
        if overlay is None:
            raise RuntimeError(f"no heatmap for the {name} sample")
        (website / f"{slug}-heatmap.png").write_bytes(base64.b64decode(overlay.split(",")[1]))
        samples.append(
            {
                "key": name,
                "name": classifier.card["display_names"][name],
                "src": f"/samples/{slug}.jpg",
                "heatmap": f"/samples/{slug}-heatmap.png",
                "confidence": round(confidence, 6),
                "dataset_file": f"{data.paths[index].parent.name}/{data.paths[index].name}",
            }
        )
        print(name, f"{confidence:.4f}", data.paths[index].name)
    target = ROOT / "frontend" / "lib" / "samples.json"
    target.write_text(json.dumps(samples, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
