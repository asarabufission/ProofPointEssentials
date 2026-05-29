import asyncpg
from app.core.config import settings
from app.core.logger import logger


class Database:
    def __init__(self):
        self.pool: asyncpg.Pool | None = None

    async def connect(self):
        logger.info("Connecting to PostgreSQL", dsn=settings.postgres_dsn)
        self.pool = await asyncpg.create_pool(
            dsn=settings.postgres_dsn,
            min_size=1,
            max_size=5
        )

    async def disconnect(self):
        if self.pool:
            await self.pool.close()
            logger.info("Disconnected from PostgreSQL")

    async def execute(self, query: str, *args):
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)

    async def executemany(self, query: str, args_list: list[tuple]):
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                await conn.executemany(query, args_list)


db = Database()