# Model card: BlightLens 2.1.0

<!-- Written by ml/scripts/write_model_card.py from ml/reports. Do not edit numbers by hand. -->

## Summary

- **Task:** early blight, late blight or healthy, from one photo of one potato leaf.
- **Type:** convolutional network trained from scratch. Five convolutions with batch normalisation, global
  average pooling, one softmax layer. 323,243 parameters,
  1.3 MB as ONNX.
- **Result on held-out leaves:** 96.6% accuracy (95% interval 94.0% to
  98.1%), macro F1 0.941, 324 photos of 81 leaves.
- **Not measured:** photos taken in a field. Expect lower accuracy there.

## Changes

- **2.1.0:** blur added to training. Version 2.0.0 was right for only 49% of strongly blurred validation photos,
  2.1.0 for 95%. In return it answers "Not sure" more often, and on darkened validation photos it is
  1.2 percentage points less accurate (91.7% instead of 92.9%).
- **2.0.0:** new network with global average pooling, trained with swapped backgrounds.

## Intended use

Learning, demonstration, and a first hint about what to look at. Not for treatment or harvest decisions, not
for other plants or diseases, and not as a replacement for a laboratory test.

## Data and split

PlantVillage, see [DATASET.md](DATASET.md). There are about four photos per leaf, so all photos of one leaf
stay in one group, stratified by class, seed 42:

|  | Training | Validation | Test |
| --- | --- | --- | --- |
| Photos | 1504 | 324 | 324 |
| Leaves | 376 | 81 | 81 |

## Preprocessing

RGB, upright by EXIF, central square, 256 × 256, then TensorFlow-style bilinear resize to 180 × 180 without
antialiasing, float32 from 0 to 255. The network divides by 255 itself. One implementation serves
training, evaluation and the API: [preprocessing.py](../backend/app/ml/preprocessing.py).

## Results on the test split

| Class | Precision | Recall | F1 | Photos |
| --- | --- | --- | --- | --- |
| Early blight | 96.8% | 99.3% | 98.1% | 152 |
| Late blight | 98.0% | 94.7% | 96.3% | 152 |
| Healthy | 85.7% | 90.0% | 87.8% | 20 |

Weighted F1 0.966. Expected calibration error
1.7%.

| Actual \ predicted | Early blight | Late blight | Healthy |
| --- | --- | --- | --- |
| Early blight | 151 | 1 | 0 |
| Late blight | 5 | 144 | 3 |
| Healthy | 0 | 2 | 18 |

The interval treats photos as independent. Photos of one leaf are not, so the real uncertainty is larger,
most of all for healthy leaves.

### Harder photos

| Change to the test photos | Accuracy |
| --- | --- |
| 40% darker | 96.6% |
| 40% brighter | 95.7% |
| Blurred | 96.6% |
| Rotated by 90° | 95.7% |
| Photo taken from further away | 97.8% |

## Shortcut test: leaf or background?

In PlantVillage, photos of one class share a table and light. A model can score well without looking at the
disease. Three checks show whether it does:

| Shortcut test, same 324 photos | Original model | BlightLens model |
| --- | --- | --- |
| Correct with a new background (higher is better) | 74.4% | 96.9% |
| Correct with the leaf painted out (near 46.9% is good) | 60.5% | 46.9% |
| Heatmap weight on the leaf (leaf area: 54.0%) | 49.1% | 59.7% |

The original model may have seen part of these photos in training, which works in its favour.
To counter the shortcut, 70% of the training photos got a new synthetic background. Half of them were also
blurred. Weights were selected on validation photos: original, with swapped backgrounds, and blurred.

## When the model is unsure

Below a score of **0.99** the app shows "Not sure". The value is the
lowest value at which accepted validation predictions are >= 99% correct (searched 0.50-0.99), using original and swapped backgrounds. On the test split it accepts
84.0% of photos and is right for 100.0% of them. It
flags 11 of 11 errors.

A score is not a probability of disease. A photo without a potato leaf can still get a high score.

## Heatmap

Grad-CAM on the last convolution, computed inside the ONNX graph and checked against TensorFlow's automatic
differentiation. It shows what raised the winning score, at a coarse resolution. It is no proof of disease.

## Keras and ONNX give the same result

|  | Original model | BlightLens model |
| --- | --- | --- |
| Photos compared | 2152 | 2152 |
| Same label | 100.0% | 100.0% |
| Largest score difference | 2.1e-06 | 6.0e-07 |
| Largest heatmap difference | 5.1e-06 | 1.0e-06 |
| Parameters | 6,647,363 | 323,243 |
| Size of the Keras file | 79.8 MB | 1.4 MB |

## The original model

`models/1.keras` and `models/model.keras` are unchanged. The old app stated an accuracy of 95%. This could not
be confirmed: the split was never recorded, so nobody knows which photos the model had seen.

The table uses all 2,152 photos, most of them probably training photos. It compares ways of
preparing the input. **It is not a test result.**

| Input to the original model | Accuracy | Macro F1 |
| --- | --- | --- |
| rgb 0 255 training resize | 97.9% | 0.971 |
| bgr channel order as in notebook | 75.8% | 0.678 |
| scaled twice 0 1 | 46.5% | 0.212 |
| pillow antialiased resize | 97.6% | 0.952 |

## Known limits

- Three classes only, and always one of them. Other diseases, pests and plants get a wrong label.
- Single leaves on a table in even light. No field photos in training or test.
- Only 152 photos of 38 healthy leaves.
- Synthetic backgrounds reduce the background problem but do not replace real photos.
- All photos come from one source. Varieties and regions are not documented.

Reproduce everything with the steps in [ml/README.md](../ml/README.md).
