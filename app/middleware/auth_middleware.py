from jose import JWTError, jwt
from fastapi import Request
from fastapi.responses import JSONResponse

from app.config import settings


# Public routes that do not require authentication  
PUBLIC_PATHS = {
    "/",
    "/docs",
    "/openapi.json",
    "/users/login",
    "/users/token",
    "/users/register",
    "/users/forgot-password",
    "/users/reset-password",
}

PUBLIC_GET_COLLECTIONS = {"/task", "/task/", "/users", "/users/"}


def is_public_get_path(path: str) -> bool:
    if path in PUBLIC_GET_COLLECTIONS:
        return True

    for collection in ("/task/", "/users/"):
        item_id = path.removeprefix(collection)
        if item_id.isdigit():
            return True

    return False


async def authentication_middleware(request: Request, call_next):

    # 1. Allow CORS preflight requests
    if request.method == "OPTIONS":
        return await call_next(request)

    # 2. Allow public routes and static CSS files without a token.
    # Public GET endpoints may still use a supplied token for user-scoped
    # behavior such as task caching.
    is_public_get = (
        request.method == "GET"
        and is_public_get_path(request.url.path)
    )
    if (
        request.url.path in PUBLIC_PATHS
        or request.url.path.startswith("/static/")
        or (is_public_get and not request.headers.get("Authorization"))
    ):
        return await call_next(request)

    # 3. Read the Authorization header
    auth_header = request.headers.get("Authorization")

    if not auth_header:
        return JSONResponse(
            status_code=401,
            content={"detail": "Authorization header is missing"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 4. Check the Bearer token format
    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid authorization header format"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = parts[1]

    try:
        # 5. Decode and verify the JWT
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )

        # 6. Read the user ID from the token payload
        user_id = payload.get("user_id")

        if user_id is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "Token does not contain user_id"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 7. Make the authenticated user ID available
        # to downstream endpoints
        request.state.user_id = user_id

    except JWTError:
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid or expired token"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 8. Continue to the endpoint
    response = await call_next(request)

    return response