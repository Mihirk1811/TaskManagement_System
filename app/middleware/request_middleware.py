
import logging
import time
import uuid

from starlette.requests import Request


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


async def request_tracking_middleware(
    request: Request,
    call_next,
):
    # 1. Generate a unique ID for this request
    request_id = str(uuid.uuid4())

    # 2. Store the ID so routes can access it if needed
    request.state.request_id = request_id

    # 3. Record the request start time
    start_time = time.perf_counter()

    # 4. Log the incoming request
    logger.info(
        "Request started | method=%s | path=%s | request_id=%s",
        request.method,
        request.url.path,
        request_id,
    )

    try:
        # 5. Send the request to the next application layer
        response = await call_next(request)

        # 6. Calculate the elapsed processing time
        process_time = time.perf_counter() - start_time

        # 7. Add custom headers to the response
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.6f}"

        # 8. Log the completed request
        logger.info(
            "Request completed | method=%s | path=%s | "
            "status=%s | time=%.6f sec | request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            process_time,
            request_id,
        )

        # 9. Return the modified response
        return response

    except Exception:
        # Log the error and preserve normal exception handling
        logger.exception(
            "Request failed | method=%s | path=%s | request_id=%s",
            request.method,
            request.url.path,
            request_id,
        )
        raise