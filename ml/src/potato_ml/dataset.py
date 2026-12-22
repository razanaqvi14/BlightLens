"""Dataset index and leaf-grouped splits.

PlantVillage contains several photos of each physical leaf. Splitting by image
puts photos of one leaf in both training and test data, which inflates scores,
so every split here keeps all photos of a leaf together.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

# Alphabetical folder order, i.e. the label order Keras assigned during training.
CLASSES = ("Potato___Early_blight", "Potato___Late_blight", "Potato___healthy")
SEED = 42


@dataclass(frozen=True)
class Dataset:
    paths: list[Path]
    labels: np.ndarray
    leaves: np.ndarray


def load_index(root: Path) -> Dataset:
    leaf_map = json.loads((root / "leaf-map.json").read_text(encoding="utf-8"))
    paths, labels, leaves = [], [], []
    for label, name in enumerate(CLASSES):
        files = sorted((root / "Potato" / name).iterdir())
        if not files:
            raise FileNotFoundError(f"no images for {name}; run ml/scripts/download_dataset.py")
        for path in files:
            key = path.stem.split("___")[-1].lower()
            leaf = next(entry for entry in leaf_map[key] if entry.startswith(name))
            paths.append(path)
            labels.append(label)
            leaves.append(leaf)
    return Dataset(paths, np.array(labels), np.array(leaves))


def split_indices(data: Dataset, seed: int = SEED) -> dict[str, np.ndarray]:
    """70 / 15 / 15 train, validation and test split, stratified and grouped by leaf."""
    folds = StratifiedGroupKFold(n_splits=20, shuffle=True, random_state=seed)
    parts = [test for _, test in folds.split(data.labels, data.labels, data.leaves)]
    split = {
        "test": np.sort(np.concatenate(parts[:3])),
        "val": np.sort(np.concatenate(parts[3:6])),
        "train": np.sort(np.concatenate(parts[6:])),
    }
    groups = {name: set(data.leaves[index]) for name, index in split.items()}
    if sum(map(len, groups.values())) != len(set(data.leaves)):
        raise RuntimeError("a leaf appears in more than one split")
    return split
