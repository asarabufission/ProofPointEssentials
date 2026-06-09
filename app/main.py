from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.core.config import settings
from app.core.logger import setup_logging, logger
from app.db.database import db
from app.db import queries
from app.api.routes import router
from app.api.acquire_v1 import router as acquire_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.LOG_LEVEL)
    logger.info("App startup")

    await db.connect()
    await db.execute(queries.CREATE_USER_LICENSES_TABLE)
    await db.execute(queries.CREATE_PRODUCTS_TABLE)

    yield

    await db.disconnect()
    logger.info("App shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
)

app.include_router(router)
app.include_router(acquire_router)   # POST /acquire — called by MSP Guardian