"""Train the classifier on leaf-grouped splits.

    python ml/scripts/train.py --recipe original   # same network and recipe as models/1.keras
    python ml/scripts/train.py --recipe compact    # small network, trained to ignore background

The compact recipe swaps the background of most training photos and blurs half of them. Weights are
also validated that way, because the original model turned out to rely on the table under the leaf,
and a first compact model failed on blurred photos.

Weights are selected on the validation split only. The test split is not read here;
use ml/scripts/evaluate.py for the final numbers.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ml" / "src"), str(ROOT / "backend")]

# oneDNN changes rounding between machines, and on CPUs without AVX2 its reference code makes
# convolution gradients hundreds of times slower. This must be set before TensorFlow loads.
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import keras
import numpy as np
import tensorflow as tf
from keras import layers
from PIL import Image, ImageFilter

from app.ml.preprocessing import resize_bilinear, to_training_format
from potato_ml.background import is_plausible, leaf_mask, random_background, replace_background
from potato_ml.dataset import SEED, load_index, split_indices
from potato_ml.runtime import load_batch
from potato_ml.shortcut import with_new_background

SOURCE, INPUT = 256, 180
NEW_BACKGROUND_SHARE = 0.7
BLUR_SHARE = 0.5
MAX_BLUR = 2.5  # Gaussian radius in pixels at 256 x 256


def load_source(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(to_training_format(image).resize((SOURCE, SOURCE)))


def build(recipe: str) -> keras.Model:
    """`original` repeats models/1.keras layer for layer.

    `compact` replaces the 6.5 million weights after its last feature map with an average over
    all positions. It can no longer memorise where something is in the picture, only whether
    leaf texture of a class is present, and batch normalisation makes it robust to lighting.
    """
    stack = [keras.Input((INPUT, INPUT, 3)), layers.Rescaling(1 / 255)]
    if recipe == "original":
        for count in (32, 64, 128):
            stack += [layers.Conv2D(count, 3, activation="relu"), layers.MaxPooling2D()]
        stack += [layers.Flatten(), layers.Dense(128, activation="relu"), layers.Dropout(0.5)]
    else:
        for count, stride in ((24, 2), (32, 1), (64, 1), (128, 1), (192, 1)):
            stack += [
                layers.Conv2D(count, 3, strides=stride, use_bias=False),
                layers.BatchNormalization(momentum=0.9),
                layers.ReLU(),
            ]
            if count in (32, 64, 128):
                stack.append(layers.MaxPooling2D())
        stack += [layers.GlobalAveragePooling2D(), layers.Dropout(0.3)]
    stack.append(layers.Dense(3, activation="softmax"))
    return keras.Sequential(stack, name=f"potato_leaf_{recipe}")


def blurred(path: Path) -> np.ndarray:
    """Validation photo with a new background and the blur of a badly focused phone photo."""
    sharp = Image.fromarray(with_new_background(path).astype(np.uint8))
    return np.asarray(sharp.filter(ImageFilter.GaussianBlur(1)), dtype=np.float32)


def augment(image: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Variation expected from hand-held photos: orientation, framing and lighting.

    One affine transform per image. The equivalent Keras layers are far slower on a CPU.
    """
    margin = SOURCE // 2
    padded = Image.fromarray(np.pad(image, ((margin, margin), (margin, margin), (0, 0)), "reflect"))
    angle = rng.uniform(-np.pi / 2, np.pi / 2)
    scale = rng.uniform(0.85, 1.4)  # above 1 the leaf appears smaller, as if further away
    flip = rng.choice((-1.0, 1.0))
    cos, sin = np.cos(angle) * scale, np.sin(angle) * scale
    centre, half = margin + SOURCE / 2, SOURCE / 2
    matrix = (cos * flip, -sin, centre - half * (cos * flip - sin),
              sin * flip, cos, centre - half * (sin * flip + cos))  # fmt: skip
    warped = padded.transform((SOURCE, SOURCE), Image.Transform.AFFINE, matrix,
                              resample=Image.Resampling.BILINEAR)  # fmt: skip
    if rng.random() < BLUR_SHARE:
        warped = warped.filter(ImageFilter.GaussianBlur(rng.uniform(0, MAX_BLUR)))
    pixels = np.asarray(warped, dtype=np.float32)
    contrast, brightness = rng.uniform(0.75, 1.25), rng.uniform(-50, 50)
    return np.clip((pixels - pixels.mean()) * contrast + pixels.mean() + brightness, 0, 255)


class TrainingBatches(keras.utils.PyDataset):
    """Shuffled batches, resized exactly like the inference pipeline."""

    def __init__(self, images: np.ndarray, labels: np.ndarray, masks: np.ndarray | None):
        """`masks` marks the leaf in each image. None switches all augmentation off."""
        super().__init__(workers=1)
        self.images, self.labels, self.masks, self.size = images, labels, masks, 32
        self.rng = np.random.default_rng(SEED)
        self.order = self.rng.permutation(len(images))

    def __len__(self) -> int:
        return int(np.ceil(len(self.images) / self.size))

    def __getitem__(self, index: int):
        chosen = self.order[index * self.size : (index + 1) * self.size]
        batch = np.stack([resize_bilinear(self._image(i), INPUT) for i in chosen])
        return batch, self.labels[chosen]

    def _image(self, index: int) -> np.ndarray:
        image = self.images[index]
        if self.masks is None:
            return image
        mask = self.masks[index]
        if is_plausible(mask) and self.rng.random() < NEW_BACKGROUND_SHARE:
            image = replace_background(image, mask, random_background(self.rng, SOURCE))
        return augment(image.astype(np.uint8), self.rng)

    def on_epoch_end(self) -> None:
        self.order = self.rng.permutation(len(self.images))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", choices=("original", "compact"), required=True)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--patience", type=int, default=8)
    parser.add_argument("--threads", type=int, default=0, help="0 uses every core")
    parser.add_argument("--data", type=Path, default=ROOT / "Data")
    parser.add_argument("--out", type=Path, default=ROOT / "ml" / "runs")
    args = parser.parse_args()

    if args.threads:
        tf.config.threading.set_intra_op_parallelism_threads(args.threads)
        tf.config.threading.set_inter_op_parallelism_threads(2)
    keras.utils.set_random_seed(SEED)
    data = load_index(args.data)
    split = split_indices(data)
    sources = load_batch([data.paths[i] for i in split["train"]], load_source)
    train_labels = data.labels[split["train"]]
    val_inputs = load_batch([data.paths[i] for i in split["val"]])
    val_labels = data.labels[split["val"]]

    masks = None
    if args.recipe == "compact":
        with ThreadPoolExecutor(3) as pool:
            masks = np.stack(list(pool.map(leaf_mask, sources)))
        val_paths = [data.paths[i] for i in split["val"]]
        harder = [load_batch(val_paths, change) for change in (with_new_background, blurred)]
        val_inputs = np.concatenate([val_inputs, *harder])
        val_labels = np.tile(val_labels, 3)
    dataset = TrainingBatches(sources, train_labels, masks)
    weights = None
    if args.recipe == "compact":
        counts = np.bincount(train_labels, minlength=3)
        # Square-root weighting: corrects the 6.5:1 imbalance without letting 100 images dominate.
        balance = np.sqrt(counts.max() / counts)
        weights = {i: float(w) for i, w in enumerate(balance)}

    model = build(args.recipe)
    compact = args.recipe == "compact"
    rate = keras.optimizers.schedules.CosineDecay(2e-3, args.epochs * len(dataset), alpha=0.01)
    model.compile(
        optimizer=keras.optimizers.Adam(rate if compact else 1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
        jit_compile=False,
    )
    target = args.out / args.recipe
    target.mkdir(parents=True, exist_ok=True)
    checkpoint = target / "best.keras"
    started = time.time()
    history = model.fit(
        dataset,
        validation_data=(val_inputs, val_labels),
        epochs=args.epochs,
        class_weight=weights,
        verbose=2,
        callbacks=[
            keras.callbacks.ModelCheckpoint(checkpoint, monitor="val_loss", save_best_only=True),
            keras.callbacks.EarlyStopping(monitor="val_loss", patience=args.patience),
        ],
    )
    # Store inference weights only: the original file is 3x larger because it holds Adam state.
    best = keras.models.load_model(checkpoint, compile=False)
    best.save(target / "model.keras")
    record = {
        "recipe": args.recipe,
        "seed": SEED,
        "parameters": best.count_params(),
        "class_weights": weights,
        "new_background_share": NEW_BACKGROUND_SHARE if masks is not None else 0,
        "blur_share": BLUR_SHARE if masks is not None else 0,
        "images": {name: len(index) for name, index in split.items()},
        "leaves": {name: len(set(data.leaves[index])) for name, index in split.items()},
        "training_seconds": round(time.time() - started),
        "history": {k: [float(v) for v in values] for k, values in history.history.items()},
    }
    (target / "training.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
