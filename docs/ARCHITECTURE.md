# Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[Static Next.js site]
  end
  subgraph Render
    CDN[Static Site: HTML, CSS, JS]
    API[FastAPI, one process]
    ORT[ONNX Runtime + model.onnx]
  end
  DB[(Neon PostgreSQL)]
  CDN --> UI
  UI -- photo, multipart --> API
  API --> ORT
  API -- result, scores, heatmap --> UI
  API -. result metadata, after the response .-> DB
  UI -- optional feedback --> API
```

## One prediction, step by step

1. **Browser** ([lib/image.ts](../frontend/lib/image.ts)): checks the file signature, shrinks photos
   over 7.5 MB or 20 megapixels, and waits for the API if it is asleep.
2. **Guards** ([core/security.py](../backend/app/core/security.py)): body-size cap while
   streaming, rate limit, security headers.
3. **Decoding** ([services/image_service.py](../backend/app/services/image_service.py)): the header is
   validated before any pixel is decoded. Everything stays in memory.
4. **Preprocessing** ([ml/preprocessing.py](../backend/app/ml/preprocessing.py)): the only
   implementation in the project. Training and evaluation import the same file.
5. **Inference** ([ml/classifier.py](../backend/app/ml/classifier.py)): one ONNX run returns the
   scores and, if requested, the Grad-CAM map.
6. **Answer** ([services/prediction_service.py](../backend/app/services/prediction_service.py)): adds
   uncertainty, photo warnings and timing.
7. **Storage** ([services/analytics_service.py](../backend/app/services/analytics_service.py)): metadata
   is written after the response was sent. A database outage never blocks a prediction.

## Decisions

| Decision | Reason |
|---|---|
| ONNX Runtime instead of TensorFlow in production | Same predictions, a fraction of the memory and start-up time. Needed for 512 MB. |
| Grad-CAM inside the ONNX graph | For this network the gradient has a closed form, so no autograd framework is needed. Checked against TensorFlow. |
| Model file inside `backend/` | The service is self-contained and deploys without a download step. A SHA-256 check at start-up refuses a wrong file. |
| Model card as JSON | `ml/scripts/evaluate.py` writes one file that the API serves and the website renders. A test fails if the two copies differ. |
| One process, one prediction at a time | More workers would each load the model. On 0.1 CPU, parallel runs only add memory. Further requests queue, then get a clear 503. |
| Migrations in the Render build step | Free services have no pre-deploy command or shell. Cold starts stay fast, and a wrong database URL fails the deploy. |
| `/health/ready` ignores the database | Predictions work without it, and polling Neon would use up its free compute hours. |
| In-memory rate limiting | Correct for a single process and needs no extra service. It must move to a shared store before scaling out. |
| No accounts | Nothing in the product needs an identity. History stays in the browser. |

## Measured on a free-sized server

Container with 512 MB and 0.1 CPU, the limits of a free Render instance, on a desktop from 2012
(Intel i5-3470), model 2.1.0. Repeat it with
[benchmark_container.py](../backend/scripts/benchmark_container.py). Render's processors will differ.

| | |
|---|---:|
| Memory after start | 119 MB |
| Highest process memory, including 24-megapixel photos and 4 parallel requests | 219 MB |
| Highest container memory, including file cache | 314 MB |
| Loading the model | 0.6 s |
| Start of the container until the model is ready | about 39 s |
| Inference (median) | 97 ms |
| Whole request without / with heatmap (median) | 0.25 s / 0.60 s |
| 24-megapixel photo, baseline / progressive JPEG | 2.6 s / 7.8 s |

The original TensorFlow setup was not measured in this container. Photos over 20 megapixels are normally shrunk in
the browser before the upload.

## Database

```mermaid
erDiagram
  predictions ||--o| feedback : "receives"
  predictions {
    uuid id PK
    timestamptz created_at "indexed with predicted_class"
    varchar predicted_class "checked"
    float confidence "0 to 1"
    jsonb probabilities
    boolean uncertain
    varchar model_version
    float inference_ms
    int image_width
    int image_height
    varchar image_format
  }
  feedback {
    uuid id PK
    uuid prediction_id FK "unique, cascades"
    varchar rating "checked"
    varchar reported_class "optional"
    varchar comment "max 500"
    smallint consent_version
    timestamptz created_at
  }
```

Analytics are computed from these two tables on request. Separate summary tables would add
bookkeeping without a benefit at this size. Rows older than `DATA_RETENTION_DAYS` are deleted at most
once a day, after a prediction was stored.

## Repository

```
backend/    FastAPI service, migrations, tests, deployed model (app/ml/artifacts)
frontend/   Next.js site (static export) and Playwright tests
ml/         download, training, export, evaluation; reports with measured results
models/     the two original Keras files from 2024, unchanged
legacy/     the original Streamlit app
docs/       this documentation; docs/original holds the first project notes
```
