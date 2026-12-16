import logging
import re
import secrets
import time
import asyncio
from contextlib import asynccontextmanager
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.router import router
from app.core.config import get_settings
from app.db.session import engine
from app.core.security import decode_token
from app.core.sentry import init_sentry
from app.services.push_scheduler import push_scheduler_enabled, run_push_scheduler_once

# Basic logging configuration so app.* loggers actually emit to stdout.
# uvicorn only configures its own "uvicorn"/"uvicorn.error"/"uvicorn.access"
# loggers — the root logger has no handler under uvicorn's default config,
# so without this every logger.info()/logger.exception() in app code was
# silently dropped. basicConfig is a no-op when a root handler already
# exists, so this never clobbers an outer/production logging setup.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("app.main")

NON_PRODUCTION_ENVS = {"dev", "development", "test"}
MIN_JWT_SECRET_LENGTH = 32
_DEFAULT_JWT_SECRETS = {"development-only-secret", "replace-with-a-long-random-secret"}


def validate_startup_settings(settings):
    """Refuse to boot a production-like environment with unsafe secrets.

    Anything other than APP_ENV=dev/development/test counts as production
    (including the default), so dev and the test suite are unaffected.
    """
    if settings.app_env.lower() in NON_PRODUCTION_ENVS:
        return
    problems = []
    secret = settings.jwt_secret
    if secret in _DEFAULT_JWT_SECRETS:
        problems.append("JWT_SECRET is the built-in JWT secret or a placeholder")
    elif len(secret) < MIN_JWT_SECRET_LENGTH:
        problems.append(f"JWT_SECRET is shorter than {MIN_JWT_SECRET_LENGTH} characters")
    try:
        db_password = make_url(settings.database_url).password
    except Exception:
        db_password = None
    if db_password == "change-me":
        problems.append('the database password in DATABASE_URL is the placeholder "change-me"')
    if problems:
        raise RuntimeError(
            "Refusing to start in a production-like environment (APP_ENV="
            f"{settings.app_env!r}): " + "; ".join(problems)
            + ". Set strong values, or APP_ENV=dev/test for local development and tests."
        )

s=get_settings()
validate_startup_settings(s)
init_sentry(s)  # no-op unless SENTRY_DSN is set
async def _push_scheduler_loop():
    while True:
        try:
            await asyncio.to_thread(run_push_scheduler_once)
        except Exception:
            logger.exception("push reminder scheduler iteration failed")
        await asyncio.sleep(15 * 60)


@asynccontextmanager
async def lifespan(_app):
    task = asyncio.create_task(_push_scheduler_loop()) if push_scheduler_enabled() else None
    try:
        yield
    finally:
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app=FastAPI(title=s.app_name,version="1.0.0",description="Local-first language learning API",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=s.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])

# Accept a client-supplied X-Request-ID only if it's a short, safe token —
# anything else (too long, control chars, log-injection attempts) gets a
# fresh server-generated id instead.
_REQUEST_ID_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    incoming = request.headers.get("X-Request-ID", "")
    rid = incoming if _REQUEST_ID_RE.fullmatch(incoming) else secrets.token_hex(6)
    request.state.request_id = rid
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response

def _user_id_for_log(request: Request):
    """Best-effort user id from the bearer token, for log correlation only.

    Deliberately never touches the DB and never raises — a missing,
    malformed, or expired token just correlates as None. This is NOT an
    auth check; it only labels log lines.
    """
    auth = request.headers.get("Authorization", "")
    if auth[:7].lower() == "bearer ":
        try:
            return decode_token(auth[7:].strip())
        except Exception:
            return None
    return None

@app.exception_handler(HTTPException)
async def http_error(request:Request,exc:HTTPException):
    detail=exc.detail if isinstance(exc.detail,dict) and "code" in exc.detail else {"code":"http_error","message":str(exc.detail)}
    return JSONResponse(status_code=exc.status_code,content={"error":detail})
@app.exception_handler(RequestValidationError)
async def validation_error(request:Request,exc:RequestValidationError):
    return JSONResponse(status_code=422,content={"error":{"code":"validation_error","message":"; ".join(f"{'.'.join(map(str,e['loc']))}: {e['msg']}" for e in exc.errors())}})
@app.exception_handler(Exception)
async def internal_error(request:Request,exc:Exception):
    rid = getattr(request.state, "request_id", None)
    logger.exception(
        "unhandled exception request_id=%s method=%s path=%s user_id=%s",
        rid, request.method, request.url.path, _user_id_for_log(request),
        exc_info=exc,
    )
    # Starlette's ServerErrorMiddleware invokes this handler OUTSIDE the
    # request-id middleware (which only wraps the inner app), so the
    # X-Request-ID header must be attached here explicitly — the
    # middleware never sees this response.
    return JSONResponse(
        status_code=500,
        content={"error":{"code":"internal_error","message":"An unexpected server error occurred"}},
        headers={"X-Request-ID": rid} if rid else None,
    )
@app.get("/health")
def health(): return {"status":"ok"}

@app.get("/health/ready")
def health_ready():
    """Readiness: verifies the database answers. /health stays static (liveness)."""
    backoffs = (0.2, 0.5)
    for attempt in range(len(backoffs) + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return {"status":"ok","database":"ok"}
        except DBAPIError as exc:
            if attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            first_line = (str(exc).splitlines() or [""])[0]
            logger.warning("readiness check failed: %s: %s", type(exc).__name__, first_line)
            return JSONResponse(status_code=503, content={"status":"unavailable","database":"down"})
        except Exception:
            logger.exception("readiness check failed")
            return JSONResponse(status_code=503, content={"status":"unavailable","database":"down"})

from app.review.api import router as review_router
router.include_router(review_router)
app.include_router(router, prefix="/v1")
app.include_router(router, include_in_schema=False)
