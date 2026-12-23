# BlightLens – Potato Leaf Health Assessment

BlightLens looks at a photo of a potato leaf and tells early blight, late blight and healthy leaves apart. It
shows how sure it is, where it looked, and says so when it cannot tell.

[![CI](https://github.com/razanaqvi14/potato-leaf-health-assessment-system/actions/workflows/ci.yml/badge.svg)](https://github.com/razanaqvi14/potato-leaf-health-assessment-system/actions/workflows/ci.yml)

![Result for a leaf with late blight](docs/images/analysis.png)

> An educational tool. It does not replace advice from an agronomist or a laboratory test.

## The problem

Early and late blight look similar at first, but late blight can destroy a field within days. A quick second
opinion helps people to look more closely and ask for advice in time. High accuracy on a
dataset says little about new photos, so this project also measures and shows where its model fails.

## Features

- Upload, drag and drop, or phone camera, with sample leaves to try
- Scores for all classes and an "unsure" result below a measured threshold
- Heatmap of the areas that influenced the result (Grad-CAM)
- Warnings for dark, bright or tiny photos and for photos without a leaf
- Disease library, printable report, and a history that stays in the browser
- Public model page with every test result, including the weak ones
- Photos are analysed in memory and never stored
- Works with a sleeping free server: the page wakes it up and waits

## Screenshots

| Home | Phone |
|---|---|
| ![Home page](docs/images/home.png) | <img src="docs/images/mobile.png" alt="Analysis page on a phone" width="220"> |

## Architecture

```
Browser ── static Next.js site (Render Static Site)
   │
   └── photo ──> FastAPI + ONNX Runtime (Render Web Service, 512 MB)
                    └── result metadata, no photos ──> PostgreSQL (Neon)
```

Details and decisions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

| Part | Technology |
|---|---|
| Website | Next.js 16 (static export), React, TypeScript, Tailwind CSS |
| API | FastAPI, Pydantic, SQLAlchemy, Alembic |
| Model | Keras for training, ONNX Runtime in production |
| Quality | pytest, Playwright, axe, Ruff, ESLint, GitHub Actions |

## Model

<!-- model:start (written by ml/scripts/write_model_card.py) -->
A convolutional network with 323,243 parameters, trained on PlantVillage photos of
early blight, late blight and healthy leaves. On 324 photos of leaves it had never seen, it
reaches **96.6% accuracy** and a macro F1 of 0.941. These are photos of
single leaves on a table. Field photos were not tested and will be harder.

The original model of this project partly recognised the table instead of the disease. The new one was trained
with swapped backgrounds:

| Shortcut test, same 324 photos | Original model | BlightLens model |
| --- | --- | --- |
| Correct with a new background (higher is better) | 74.4% | 96.9% |
| Correct with the leaf painted out (near 46.9% is good) | 60.5% | 46.9% |
| Heatmap weight on the leaf (leaf area: 54.0%) | 49.1% | 59.7% |
<!-- model:end -->

Full results and limits: [docs/ML_MODEL_CARD.md](docs/ML_MODEL_CARD.md). The two original Keras models are
unchanged in [models/](models).

## Run locally

You need Python 3.12 and Node.js 22 or later.

**API**, with predictions but without storage:

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate            # Windows. Elsewhere: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --port 8000 --no-proxy-headers
```

**API with PostgreSQL**, using Docker instead:

```bash
docker compose up --build
```

**Website:**

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:3000>. The API documentation is at <http://localhost:8000/docs>.

All settings have working defaults. To change them, copy [.env.example](.env.example) to `backend/.env`. Every
variable is explained in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#environment-variables).

## API

```bash
curl -F "image=@leaf.jpg" http://localhost:8000/api/v1/predict
```

`GET /health/ready`, `GET /api/v1/model-info`, `POST /api/v1/feedback` and more are described in
[docs/API.md](docs/API.md).

## Database

Two tables, `predictions` and `feedback`, managed by Alembic. To apply migrations by hand:

```bash
cd backend
python -m app.db.migrate
```

## Tests

```bash
ruff check . && ruff format --check .
cd backend && python -m pytest         # set TEST_DATABASE_URL to include the database tests
cd frontend && npm run lint && npm run typecheck && npm run build && npm run test:e2e
```

Browser tests need a browser once: `npx playwright install chromium`. With the API running, `LIVE_API=1`
adds tests without mocks. CI runs all of this, and a memory test in a 512 MB container.

## Deployment

Free on Render and Neon with the included [render.yaml](render.yaml). Step by step:
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Limitations

- The model knows three classes. Any other disease, plant or object still gets one of them or "unsure".
- It was trained on single leaves photographed on a table. There is no measurement for field photos.
- It is cautious: it answers "Not sure" for some clear photos too, most often in poor light.
- There are only 38 healthy leaves in the dataset, so results for that class are the least certain.
- The free server sleeps after 15 minutes. The first analysis then takes about a minute.

## Ideas for later

- Collect and label real field photos, then measure and train on them
- Add more diseases and an "other" class
- Run the model in the browser, so that it works without a connection

## Further reading

[Security](docs/SECURITY.md) · [Dataset and licence](docs/DATASET.md) · [Training and evaluation](ml/README.md) ·
[Original Streamlit app](legacy/README.md)
