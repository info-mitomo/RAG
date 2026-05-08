from fastapi import FastAPI

from app.config import settings
from app.routers import health

app = FastAPI(title=settings.app_name, version=settings.version)

app.include_router(health.router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": f"Welcome to {settings.app_name}"}
