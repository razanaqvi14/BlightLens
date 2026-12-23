"""Request limits, security headers, rate limiting and admin authentication."""

import hashlib
import logging
import secrets
import time
import uuid
from collections import deque
from threading import Lock

from fastapi import Request
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import Settings
from app.core.errors import ApiError, error_response

logger = logging.getLogger("app.request")

SMALL_BODY = 16 * 1024
MULTIPART_OVERHEAD = 64 * 1024
API_CSP = "default-src 'none'; frame-ancestors 'none'"


class _BodyTooLarge(HTTPException):
    """An HTTPException, because FastAPI turns other errors during body parsing into a 400."""


class RequestGuardMiddleware:
    """Caps body size while streaming, adds security headers, and logs each request."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        request_id = uuid.uuid4().hex
        path: str = scope["path"]
        limit = SMALL_BODY
        if path.endswith("/predict"):
            limit = self.settings.max_upload_bytes + MULTIPART_OVERHEAD
        status = 500
        response_started = False
        received = 0

        too_large_message = f"The upload is larger than {self.settings.max_upload_mb:g} MB."

        async def guarded_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise _BodyTooLarge(413, too_large_message)
            return message

        async def guarded_send(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status = message["status"]
                response_started = True
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Cross-Origin-Resource-Policy"] = "cross-origin"
                headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                if self.settings.environment == "production":
                    headers["Strict-Transport-Security"] = "max-age=31536000"
                if not path.startswith("/docs"):
                    headers["Content-Security-Policy"] = API_CSP
                if path.startswith("/api/") and "cache-control" not in headers:
                    headers["Cache-Control"] = "no-store"
            await send(message)

        too_large = error_response(413, "payload_too_large", too_large_message)
        try:
            declared = dict(scope["headers"]).get(b"content-length", b"0")
            if not declared.isdigit() or int(declared) > limit:
                await too_large(scope, receive, guarded_send)
            else:
                await self.app(scope, guarded_receive, guarded_send)
        except _BodyTooLarge:
            if not response_started:
                await too_large(scope, receive, guarded_send)
        except Exception:
            logger.exception("unhandled error", extra={"request_id": request_id})
            if response_started:
                raise
            message = "Something went wrong on our side. Please try again."
            await error_response(500, "internal_error", message)(scope, receive, guarded_send)
        finally:
            logger.info(
                "request",
                extra={
                    "request_id": request_id,
                    "method": scope["method"],
                    "path": path,
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )


class RateLimiter:
    """Sliding one-minute window in memory. Correct for one process, which is how we deploy."""

    def __init__(self, limit: int, window: float = 60.0, max_clients: int = 10_000) -> None:
        self.limit, self.window, self.max_clients = limit, window, max_clients
        self._hits: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, client: str) -> None:
        now = time.monotonic()
        with self._lock:
            if client not in self._hits and len(self._hits) >= self.max_clients:
                self._hits = {k: v for k, v in self._hits.items() if now - v[-1] < self.window}
                if len(self._hits) >= self.max_clients:
                    raise self._error(self.window)
            hits = self._hits.setdefault(client, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                raise self._error(self.window - (now - hits[0]))
            hits.append(now)

    @staticmethod
    def _error(wait: float) -> ApiError:
        seconds = max(1, round(wait))
        return ApiError(
            429,
            "rate_limited",
            f"Too many requests. Please try again in {seconds} seconds.",
            {"Retry-After": str(seconds)},
        )


# Addresses are only ever held in memory, hashed with a key that changes on every start.
_IP_SALT = secrets.token_bytes(16)


def client_key(request: Request, settings: Settings) -> str:
    address = request.client.host if request.client else "unknown"
    if settings.client_ip_header:
        address = request.headers.get(settings.client_ip_header, address)
    return hashlib.blake2b(address.encode(), key=_IP_SALT, digest_size=16).hexdigest()


def limit_predictions(request: Request) -> None:
    state = request.app.state
    state.predict_limiter.check(client_key(request, state.settings))
    state.global_limiter.check("all")


def limit_writes(request: Request) -> None:
    state = request.app.state
    state.write_limiter.check(client_key(request, state.settings))


def require_admin(request: Request) -> None:
    state = request.app.state
    state.write_limiter.check("admin:" + client_key(request, state.settings))
    expected = state.settings.admin_api_key
    if expected is None:
        raise ApiError(404, "not_found", "Not Found")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    valid = secrets.compare_digest(token.encode(), expected.get_secret_value().encode())
    if scheme.lower() != "bearer" or not valid:
        raise ApiError(
            401, "unauthorized", "A valid admin key is required.", {"WWW-Authenticate": "Bearer"}
        )
