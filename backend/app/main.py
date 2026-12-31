from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import engine
from app.routers import auth, departments, employees


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


app = FastAPI(title="PeopleDesk API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(departments.router)
app.include_router(employees.router)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 with each field and its rule only: never echoes what was sent (e.g. passwords)."""
    return JSONResponse(
        {"detail": [_field_error(error) for error in exc.errors()]},
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


def _field_error(error: dict) -> dict[str, str]:
    if error["type"] == "json_invalid":  # its loc is a character position, not a field
        return {"field": "body", "message": "Body is not valid JSON"}
    # Drop the location prefix: ("body", "address", "city") -> "address.city".
    field = ".".join(str(part) for part in error["loc"][1:])
    ctx = error.get("ctx") or {}
    # SecretStr's own messages say "items" and give the sent length ("not 5"): state the rule only.
    if error["type"] == "too_short":
        return {"field": field, "message": f"Should have at least {ctx['min_length']} characters"}
    if error["type"] == "too_long":
        return {"field": field, "message": f"Should have at most {ctx['max_length']} characters"}
    return {"field": field, "message": error["msg"]}


@app.get("/health")
async def health() -> JSONResponse:
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except SQLAlchemyError, OSError:
        return JSONResponse({"status": "error", "database": "unreachable"}, status_code=503)
    return JSONResponse({"status": "ok", "database": "ok"})
