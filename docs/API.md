# API

Base URL: `http://localhost:8000` locally. Interactive documentation: `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Welcome message with links to the website and documentation |
| GET | `/health/live` | The process is running |
| GET | `/health/ready` | The model is loaded and predictions work |
| POST | `/api/v1/predict` | Classify one photo |
| GET | `/api/v1/model-info` | Model card with measured results |
| POST | `/api/v1/feedback` | Optional feedback about a prediction |
| GET | `/api/v1/admin/analytics?days=30` | Aggregated usage, needs `Authorization: Bearer <ADMIN_API_KEY>` |

## POST /api/v1/predict

Multipart form with `image` (JPEG, PNG or WebP, up to 8 MB) and optionally `explain` (default `true`).

```bash
curl -F "image=@leaf.jpg" http://localhost:8000/api/v1/predict
```

```json
{
  "success": true,
  "prediction_id": "7b1f3f0e-5f0c-4a35-9a53-0a6de3b1c111",
  "created_at": "2026-01-15T10:00:00Z",
  "predicted_class": "late_blight",
  "display_name": "Late blight",
  "confidence": 0.94,
  "probabilities": [
    { "label": "late_blight", "display_name": "Late blight", "probability": 0.94 },
    { "label": "early_blight", "display_name": "Early blight", "probability": 0.05 },
    { "label": "healthy", "display_name": "Healthy", "probability": 0.01 }
  ],
  "uncertainty": { "is_uncertain": false, "threshold": 0.7, "message": null },
  "warnings": [{ "code": "too_dark", "message": "..." }],
  "heatmap": "data:image/png;base64,...",
  "model": { "version": "2.0.0", "runtime": "onnxruntime" },
  "timing": { "preprocessing_ms": 3.1, "inference_ms": 12.4, "total_ms": 20.2 },
  "image": { "width": 256, "height": 256, "format": "JPEG", "analysed_size": 180 }
}
```

The values above only illustrate the format. `confidence` is a model score, not the probability of a
disease. When `is_uncertain` is true, do not present `predicted_class` as a result.
`warnings` codes: `low_resolution`, `too_dark`, `too_bright`, `no_leaf_detected`.

## POST /api/v1/feedback

```json
{
  "prediction_id": "7b1f3f0e-5f0c-4a35-9a53-0a6de3b1c111",
  "rating": "incorrect",
  "reported_class": "healthy",
  "comment": "optional, up to 500 characters",
  "consent": true
}
```

`rating`: `correct`, `incorrect` or `unsure`. `reported_class`: a class label, `other` or null.
`consent` must be `true`. One entry per prediction. Answer: 201 with a `feedback_id`.

## Errors

```json
{ "success": false, "error": { "code": "unsupported_format", "message": "Please upload a JPEG, PNG or WebP photo." } }
```

| Status | Codes |
|---|---|
| 400 | `empty_file`, `corrupted_image` |
| 401 | `unauthorized` |
| 404 | `not_found`, `prediction_not_found` |
| 409 | `feedback_exists` |
| 413 | `payload_too_large`, `too_many_pixels` |
| 415 | `unsupported_format` |
| 422 | `invalid_request`, `image_too_small`, `unusual_shape` |
| 429 | `rate_limited`, with a `Retry-After` header |
| 500 | `internal_error` |
| 503 | `busy`, `model_not_loaded`, `database_unavailable` |

Every answer carries an `X-Request-ID` header that also appears in the server log.
