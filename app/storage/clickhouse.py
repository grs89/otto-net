import asyncio
from clickhouse_driver import Client
from typing import List
from app.config import settings
from app.logger import logger
from app.models.flow import FlowEvent

class ClickHouseStorage:
    def __init__(self):
        self.client = None

    async def connect(self):
        try:
            loop = asyncio.get_running_loop()
            self.client = await loop.run_in_executor(None, lambda: Client(
                host=settings.CLICKHOUSE_HOST,
                port=settings.CLICKHOUSE_PORT,
                user=settings.CLICKHOUSE_USER,
                password=settings.CLICKHOUSE_PASSWORD
            ))
            logger.info("clickhouse_client_initialized")
            await loop.run_in_executor(None, self.init_db)
        except Exception as e:
            logger.error("clickhouse_connection_failed", error=str(e))

    def init_db(self):
        self.client.execute(f"CREATE DATABASE IF NOT EXISTS {settings.CLICKHOUSE_DATABASE}")
        self.client.execute(f"""
            CREATE TABLE IF NOT EXISTS {settings.CLICKHOUSE_DATABASE}.flows (
                start_time DateTime,
                src_ip String,
                dst_ip String,
                src_port UInt16,
                dst_port UInt16,
                protocol UInt8,
                bytes UInt64,
                packets UInt64,
                src_country String,
                dst_country String,
                src_hostname String,
                dst_hostname String
            ) ENGINE = MergeTree()
            ORDER BY (start_time, src_ip)
        """)

    async def save_batch(self, events: List[FlowEvent]):
        if not self.client:
            return

        data = [
            (e.start_time.replace(tzinfo=None), e.src_ip, e.dst_ip, e.src_port, e.dst_port, e.protocol, e.bytes, e.packets,
             e.src_country or "", e.dst_country or "", e.src_hostname or "", e.dst_hostname or "")
            for e in events
        ]
        loop = asyncio.get_running_loop()
        for attempt in range(settings.STORAGE_RETRY_BACKOFF + 1):
            try:
                await loop.run_in_executor(None, lambda: self.client.execute(
                    f"INSERT INTO {settings.CLICKHOUSE_DATABASE}.flows VALUES", data
                ))
                logger.debug("clickhouse_batch_inserted", count=len(events))
                return
            except Exception as e:
                if attempt < settings.STORAGE_RETRY_BACKOFF:
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error("clickhouse_insert_failed", error=str(e))
