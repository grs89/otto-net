import asyncio
from typing import List
from app.config import settings
from app.logger import logger
from app.models.flow import FlowEvent
from app.enrichment.geoip import GeoIPEnricher
from app.enrichment.dns import DNSEnricher
from app.storage.postgres import PostgresStorage
from app.storage.clickhouse import ClickHouseStorage
from app.analysis.traffic import TrafficAnalyzer

class FlowWorker:
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue
        self.geoip = GeoIPEnricher()
        self.dns = DNSEnricher()
        self.pg = PostgresStorage()
        self.ch = ClickHouseStorage()
        self.analyzer = TrafficAnalyzer()
        self.batch = []

    async def run(self):
        await self.pg.connect()
        await self.ch.connect()
        logger.info("flow_worker_started")
        flush_task = asyncio.create_task(self._periodic_flush())
        try:
            while True:
                try:
                    event = await self.queue.get()
                    enriched_event = await self.enrich(event)
                    self.batch.append(enriched_event)
                    if len(self.batch) >= settings.STORAGE_BATCH_SIZE:
                        await self.flush()
                    self.queue.task_done()
                except Exception as e:
                    logger.error("worker_loop_error", error=str(e))
                    await asyncio.sleep(1)
        finally:
            flush_task.cancel()
            try:
                await flush_task
            except asyncio.CancelledError:
                pass
            await self.flush()

    async def _periodic_flush(self):
        while True:
            await asyncio.sleep(settings.STORAGE_FLUSH_INTERVAL)
            await self.flush()

    async def enrich(self, event: FlowEvent) -> FlowEvent:
        src_country, src_city = self.geoip.lookup(event.src_ip)
        dst_country, dst_city = self.geoip.lookup(event.dst_ip)
        src_hostname = await self.dns.lookup(event.src_ip)
        dst_hostname = await self.dns.lookup(event.dst_ip)
        return FlowEvent(
            **{**event.to_dict(),
               "src_country": src_country, "src_city": src_city,
               "dst_country": dst_country, "dst_city": dst_city,
               "src_hostname": src_hostname, "dst_hostname": dst_hostname}
        )

    async def flush(self):
        if not self.batch:
            return
        current_batch = self.batch.copy()
        self.batch = []
        analyzed_batch = self.analyzer.analyze(current_batch)
        self.analyzer.reset_counters()
        logger.info("flushing_batch", size=len(analyzed_batch))
        await asyncio.gather(
            self.pg.save_batch(analyzed_batch),
            self.ch.save_batch(analyzed_batch),
            return_exceptions=True
        )
