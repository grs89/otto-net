import asyncio
from typing import List
from app.config import settings
from app.logger import logger
from app.models.flow import FlowEvent
from app.enrichment.geoip import GeoIPEnricher
from app.enrichment.dns import DNSEnricher
from app.storage.postgres import PostgresStorage
from app.storage.clickhouse import ClickHouseStorage

class FlowWorker:
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue
        self.geoip = GeoIPEnricher()
        self.dns = DNSEnricher()
        self.pg = PostgresStorage()
        self.ch = ClickHouseStorage()
        self.batch = []

    async def run(self):
        await self.pg.connect()
        await self.ch.connect()
        
        logger.info("flow_worker_started")
        
        while True:
            try:
                # Wait for an event
                event = await self.queue.get()
                
                # Enrich
                enriched_event = await self.enrich(event)
                self.batch.append(enriched_event)
                
                # Check Batch Size
                if len(self.batch) >= settings.STORAGE_BATCH_SIZE:
                    await self.flush()
                
                self.queue.task_done()
            except Exception as e:
                logger.error("worker_loop_error", error=str(e))
                await asyncio.sleep(1)

    async def enrich(self, event: FlowEvent) -> FlowEvent:
        # GeoIP
        src_country, src_city = self.geoip.lookup(event.src_ip)
        dst_country, dst_city = self.geoip.lookup(event.dst_ip)
        
        # DNS
        src_hostname = await self.dns.lookup(event.src_ip)
        
        # Create new enriched event (dataclasses are immutable here)
        return FlowEvent(
            **{**event.to_dict(), 
               "src_country": src_country, "src_city": src_city,
               "dst_country": dst_country, "dst_city": dst_city,
               "src_hostname": src_hostname}
        )

    async def flush(self):
        if not self.batch:
            return
        
        logger.info("flushing_batch", size=len(self.batch))
        current_batch = self.batch.copy()
        self.batch = []
        
        # Persist to both (Parallel)
        await asyncio.gather(
            self.pg.save_batch(current_batch),
            self.ch.save_batch(current_batch),
            return_exceptions=True
        )
