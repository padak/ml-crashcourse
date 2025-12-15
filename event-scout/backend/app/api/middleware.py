import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import set_request_id


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to generate and attach request ID to each request."""

    async def dispatch(self, request: Request, call_next):
        # Generate a unique request ID
        request_id = str(uuid.uuid4())

        # Store request ID in context for logging
        set_request_id(request_id)

        # Process the request
        response: Response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response
