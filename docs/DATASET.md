# Dataset

**PlantVillage**, potato classes, colour photos. Mohanty, S. P., Hughes, D. P., Salathé, M. (2016):
*Using Deep Learning for Image-Based Plant Disease Detection.* Frontiers in Plant Science 7:1419,
[doi:10.3389/fpls.2016.01419](https://doi.org/10.3389/fpls.2016.01419).

- **Source used here:** the authors' repository,
  [spMohanty/PlantVillage-Dataset](https://github.com/spMohanty/PlantVillage-Dataset), folder
  `raw/color`. The project originally referred to
  [a repackaged copy on Kaggle](https://www.kaggle.com/datasets/arjuntejaswi/plant-village), which
  states no licence.
- **Licence:** the authors' `CITATION.cff` states CC BY-SA 3.0. The nine leaf photos in this repository
  (website samples and test fixtures) are unmodified copies from the test split under that licence. The
  file names of the website samples are in [samples.json](../frontend/lib/samples.json).

## Content

| Class | Photos | Leaves |
|---|---:|---:|
| `Potato___Early_blight` | 1,000 | 250 |
| `Potato___Late_blight` | 1,000 | 250 |
| `Potato___healthy` | 152 | 38 |
| **Total** | **2,152** | **538** |

All photos are 256 × 256 pixels: one leaf on a grey table. The leaf numbers come from the authors'
`leaf-map.json`.

## Two traps in this dataset

1. **Several photos per leaf.** There are about four photos of each leaf. A random split puts
   near-copies into training and test data and inflates the result. All splits here keep the photos of
   one leaf together ([dataset.py](../ml/src/potato_ml/dataset.py)).
2. **The table reveals the class.** Photos of one class share background and light. See
   "Shortcut test" in the [model card](ML_MODEL_CARD.md).

The website samples and test fixtures are photos the model gets right, with a typical score for their class.
They show how the app works and are no evidence of accuracy.

## Download

```bash
python ml/scripts/download_dataset.py --out Data
```

About 46 MB. Every file is verified against the Git hash of the source repository. `Data/` is ignored by
Git and must stay out of the repository.
