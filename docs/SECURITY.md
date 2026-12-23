# Security

## Uploads

| Risk | Protection |
|---|---|
| Wrong or disguised file type | File signature check, then Pillow restricted to that one format. File name and declared type are ignored. |
| Oversized body | Counted while streaming, also when `Content-Length` is missing or wrong. Limit: 8 MB. |
| Decompression bomb | Width and height are read from the header and limited (24 megapixels) before pixels are decoded. |
| Corrupted file | Fully decoded inside a guarded block. The client gets a 400 without internals. |
| Files left on disk | The multipart parser is configured to stay in memory. Nothing is written. |
| Memory exhaustion | One decode and inference at a time, with a bounded queue. |

## API

- **CORS** allows only origins listed in `CORS_ORIGINS`. `*` is refused in production.
- **Rate limits** per client (12 predictions per minute) and for the whole service (90 per minute).
- **Client address:** forwarded headers are ignored unless `CLIENT_IP_HEADER` names one. Uvicorn runs
  with `--no-proxy-headers`, because Render sets `FORWARDED_ALLOW_IPS=*`, which would make Uvicorn
  trust any `X-Forwarded-For`.
- **Errors** have one format and never contain exception text, paths or host names.
- **SQL** goes through SQLAlchemy with bound parameters only.
- **Admin analytics** need a bearer key, compared in constant time. Without a configured key the route
  returns 404. It returns aggregates only.
- **No telemetry:** ONNX Runtime would send usage events to Microsoft by default. The API switches this off
  before the library loads, and a test checks it.
- **Logs** are JSON and contain no addresses, photos or comments.

## Website

Static files only. Headers are set in [render.yaml](../render.yaml): Content-Security-Policy,
`nosniff`, frame blocking, referrer and permissions policy.

## Known limits

- `script-src` allows inline scripts, because a static Next.js export needs them. The site shows no
  user-generated HTML.
- Render does not document which header holds the client address. The Blueprint uses
  `CF-Connecting-IP`, because Render's traffic passes through Cloudflare. On the live service, requests with
  a forged header were refused with 403 (23 December 2026). If that ever changes, the limit for the whole
  service still applies. [DEPLOYMENT.md](DEPLOYMENT.md) describes the check.
- **Open advisory:** Pillow 13.0.0 is affected by CVE-2026-137940 and no fixed release existed on
  23 December 2026. The crash needs a TIFF image and Pillow's `ImageMath` module. The API rejects TIFF and
  does not use `ImageMath`, so it is not reachable here. CI ignores only this ID. Update Pillow and
  remove the exception when a fix is released.
- Rate limits live in memory and start again when the service restarts.
- There is no malware scan. Files are decoded, never stored or passed on.

## Reporting a problem

Please use GitHub's private vulnerability reporting for this repository, not a public issue.
