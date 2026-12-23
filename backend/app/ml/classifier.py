"""Loads the ONNX model once and turns images into class probabilities and heatmaps."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import onnxruntime as ort

from app.ml.preprocessing import INPUT_SIZE

ARTIFACT_DIR = Path(__file__).parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "model.onnx"
CARD_PATH = ARTIFACT_DIR / "model_card.json"


class ModelError(RuntimeError):
    """The model file is wrong or its output is not a probability distribution."""


@dataclass(frozen=True, slots=True)
class Classification:
    probabilities: np.ndarray
    cam: np.ndarray | None


class LeafClassifier:
    def __init__(
        self, model_path: Path = MODEL_PATH, card_path: Path = CARD_PATH, threads: int = 1
    ) -> None:
        self.card = json.loads(card_path.read_text(encoding="utf-8"))
        content = model_path.read_bytes()
        if hashlib.sha256(content).hexdigest() != self.card["artifact"]["sha256"]:
            raise ModelError("model.onnx does not match the checksum in model_card.json")

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        # The arena keeps peak buffers allocated forever; memory matters more here than speed.
        options.enable_cpu_mem_arena = False
        options.log_severity_level = 3
        self._session = ort.InferenceSession(content, options, providers=["CPUExecutionProvider"])

        shape = self._session.get_inputs()[0].shape
        if shape != [1, INPUT_SIZE, INPUT_SIZE, 3]:
            raise ModelError(f"unexpected model input shape {shape}")
        self.labels: tuple[str, ...] = tuple(self.card["labels"])
        self.version: str = self.card["version"]
        self.threshold: float = self.card["uncertainty"]["threshold"]
        self._run_options = ort.RunOptions()
        self._run_options.add_run_config_entry("only_execute_path_to_fetches", "1")
        self.classify(np.zeros((1, INPUT_SIZE, INPUT_SIZE, 3), dtype=np.float32), explain=True)

    def classify(self, batch: np.ndarray, explain: bool) -> Classification:
        outputs = ["probabilities", "cam"] if explain else ["probabilities"]
        result = self._session.run(outputs, {"image": batch}, self._run_options)
        probabilities = result[0][0].astype(np.float64)
        if (
            probabilities.shape != (len(self.labels),)
            or not np.isfinite(probabilities).all()
            or abs(probabilities.sum() - 1) > 1e-3
        ):
            raise ModelError("model returned an invalid probability distribution")
        return Classification(probabilities, result[1][0] if explain else None)
