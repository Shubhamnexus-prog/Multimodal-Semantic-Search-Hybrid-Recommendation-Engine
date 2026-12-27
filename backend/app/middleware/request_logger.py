
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.utils.logger import logger


class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        # Unique request identifier
        request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        # Request metadata
        start_time = time.perf_counter()

        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        method = request.method
        path = request.url.path

        try:
            response = await call_next(request)

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            # Attach request ID to response
            response.headers["X-Request-ID"] = request_id

            # Log successful and HTTP error responses
            logger.info(
                "request_id=%s client_ip=%s method=%s "
                "path=%s status=%s duration_ms=%.2f",
                request_id,
                client_ip,
                method,
                path,
                response.status_code,
                duration_ms
            )

            return response

        except Exception:

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            logger.exception(
                "request_id=%s client_ip=%s method=%s "
                "path=%s duration_ms=%.2f",
                request_id,
                client_ip,
                method,
                path,
                duration_ms
            )

            raise
