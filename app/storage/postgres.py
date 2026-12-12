import asyncio
import asyncpg
from typing import List
from app.config import settings
from app.logger import logger
from app.models.flow import FlowEvent

class PostgresStorage:
    def __init__(self):
        self.pool = None
        self.batch = []

    async def connect(self):
        try:
            self.pool = await asyncpg.create_pool(dsn=settings.POSTGRES_DSN)
            logger.info("postgres_pool_initialized")
            await self.init_db()
        except Exception as e:
            logger.error("postgres_connection_failed", error=str(e))

    async def init_db(self):
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS flows (
                    id SERIAL PRIMARY KEY,
                    start_time TIMESTAMPTZ,
                    src_ip INET,
                    dst_ip INET,
                    src_port INT,
                    dst_port INT,
                    protocol INT,
                    bytes BIGINT,
                    packets BIGINT,
                    src_country TEXT,
                    src_hostname TEXT,
                    is_anomaly BOOLEAN DEFAULT FALSE
                );
                CREATE INDEX IF NOT EXISTS idx_flows_start_time ON flows(start_time);
            """)

    async def save_batch(self, events: List[FlowEvent]):
        if not self.pool:
            return

        data = [
            (e.start_time, e.src_ip, e.dst_ip, e.src_port, e.dst_port, e.protocol, e.bytes, e.packets, e.src_country, e.src_hostname, e.is_anomaly)
            for e in events
        ]
        for attempt in range(settings.STORAGE_RETRY_BACKOFF + 1):
            try:
                async with self.pool.acquire() as conn:
                    await conn.executemany("""
                        INSERT INTO flows (start_time, src_ip, dst_ip, src_port, dst_port, protocol, bytes, packets, src_country, src_hostname, is_anomaly)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    """, data)
                logger.debug("postgres_batch_inserted", count=len(events))
                return
            except Exception as e:
                if attempt < settings.STORAGE_RETRY_BACKOFF:
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error("postgres_insert_failed", error=str(e))
