"""
HTTP hardening helpers: request size limits, security headers and rate limiting.
"""
import threading
import time
from collections import deque
from typing import Deque, Dict, Tuple

from fastapi import HTTPException, Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

from app.core.config import settings

# Allowance for multipart boundaries/headers and for plain JSON requests.
_BODY_OVERHEAD_BYTES = 1024 * 1024


class MaxBodySizeMiddleware:
    """
    Reject oversized bodies while they are being received. Without this,
    multipart uploads are spooled to disk in full before any route code
    gets a chance to check the size.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        limit = _BODY_OVERHEAD_BYTES
        if headers.get("content-type", "").lower().startswith("multipart/form-data"):
            limit += settings.max_file_size_bytes

        content_length = headers.get("content-length", "")
        if content_length.isdigit() and int(content_length) > limit:
            response = JSONResponse({"detail": "Request body too large"}, status_code=413)
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            # Content-Length can be absent (chunked encoding), so count as well.
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(status_code=413, detail="Request body too large")
            return message

        await self.app(scope, limited_receive, send)


class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, send_with_headers)


class RateLimiter:
    """
    Sliding-window limiter held in process memory. With several workers or
    instances each one counts separately; use a shared store in that case.
    """

    _SWEEP_INTERVAL = 60.0

    def __init__(self):
        self._hits: Dict[Tuple[str, str], Tuple[float, Deque[float]]] = {}
        self._lock = threading.Lock()
        self._last_sweep = 0.0

    def check(self, bucket: str, key: str, limit: int, window_seconds: float) -> None:
        now = time.monotonic()
        with self._lock:
            if now - self._last_sweep > self._SWEEP_INTERVAL:
                self._last_sweep = now
                self._hits = {
                    k: (window, hits)
                    for k, (window, hits) in self._hits.items()
                    if hits and now - hits[-1] < window
                }
            _, hits = self._hits.setdefault((bucket, key), (window_seconds, deque()))
            while hits and now - hits[0] >= window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                retry_after = max(1, int(window_seconds - (now - hits[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()


def client_ip(request: Request) -> str:
    """
    Address used for per-client limits. X-Forwarded-For is client-controlled,
    so it is only read when TRUSTED_PROXY_COUNT says how many proxies append
    to it, and then counted from the right.
    """
    if settings.TRUSTED_PROXY_COUNT > 0:
        hops = [
            h.strip()
            for value in request.headers.getlist("x-forwarded-for")
            for h in value.split(",")
            if h.strip()
        ]
        if len(hops) >= settings.TRUSTED_PROXY_COUNT:
            return hops[-settings.TRUSTED_PROXY_COUNT]
    return request.client.host if request.client else "unknown"
