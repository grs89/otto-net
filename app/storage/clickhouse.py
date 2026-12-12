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
            self.client = Client(
                host=settings.CLICKHOUSE_HOST,
                port=settings.CLICKHOUSE_PORT,
                user=settings.CLICKHOUSE_USER,
                password=settings.CLICKHOUSE_PASSWORD
            )
            logger.info("clickhouse_client_initialized")
            self.init_db()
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
        
        try:
            data = [
                (e.start_time.replace(tzinfo=None), e.src_ip, e.dst_ip, e.src_port, e.dst_port, e.protocol, e.bytes, e.packets, 
                 e.src_country or "", e.dst_country or "", e.src_hostname or "", e.dst_hostname or "")
                for e in events
            ]
            self.client.execute(
                f"INSERT INTO {settings.CLICKHOUSE_DATABASE}.flows VALUES",
                data
            )
            logger.debug("clickhouse_batch_inserted", count=len(events))
        except Exception as e:
            logger.error("clickhouse_insert_failed", error=str(e))
