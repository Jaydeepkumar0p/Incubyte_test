"""Application entry point.  Run locally:  uvicorn main:app --reload

One process serves both the JSON API (/api/...) and the React frontend (static/).
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.data.db import ensure_indexes
from src.errors import AppError
from src.routes import auth_routes, booking_routes, event_routes


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_indexes()
    yield


app = FastAPI(title="Event Ticket Booking", version="1.0.0", lifespan=lifespan)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


app.include_router(auth_routes.router)
app.include_router(event_routes.router)
app.include_router(booking_routes.router)

# Mounted LAST so it never shadows the API routes above.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="frontend")
