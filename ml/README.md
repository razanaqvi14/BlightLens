# Machine learning

Everything needed to reproduce the deployed model. Results are in [reports](reports), the interpretation
is in the [model card](../docs/ML_MODEL_CARD.md).

```
notebooks/   the original experiment from 2024, unchanged
reports/     measured results as JSON, written by the scripts
scripts/     command-line steps, listed below
src/         shared code: splits, metrics, background tools, ONNX export
runs/        training output, ignored by Git
```

## Reproduce

Python 3.12, from the repository root:

```bash
python -m venv .venv-ml
.venv-ml/Scripts/activate        # Windows. Elsewhere: source .venv-ml/bin/activate
pip install -r ml/requirements.txt

python ml/scripts/download_dataset.py --out Data
python ml/scripts/train.py --recipe compact --epochs 30 --patience 12
python ml/scripts/export_onnx.py --keras ml/runs/compact/model.keras --out ml/runs/compact/model.onnx --report ml/reports/parity_compact.json
python ml/scripts/evaluate.py --model ml/runs/compact/model.onnx --name compact
```

To audit the original model:

```bash
python ml/scripts/export_onnx.py --keras models/1.keras --out ml/runs/original.onnx --report ml/reports/parity_original.json
python ml/scripts/audit_baseline.py --model ml/runs/original.onnx
```

`models/blightlens-2.1.0.keras` is the deployed model as a Keras file, without optimizer state.

Training uses fixed seeds, but results can still differ slightly between machines.

## Publish a new model

1. Compare the new `ml/reports/evaluation_<name>.json` with the previous one, including the shortcut test.
2. Add `--publish <version>` to the evaluation command. This writes the ONNX file and model card for the
   API, and the same card for the website.
3. Run `python ml/scripts/export_website_assets.py` to refresh the samples and test fixtures.
4. Run `python ml/scripts/write_model_card.py` to update the documentation.
5. Run the backend and frontend tests. They fail if the two cards or the checksum do not match.

## Rules

- Photos of one leaf stay in one split. Always use `potato_ml.dataset.split_indices`.
- Preprocessing lives in [backend/app/ml/preprocessing.py](../backend/app/ml/preprocessing.py) only.
- The test split is for reporting. Choose weights and thresholds on the validation split.
