import asyncio
import signal
from app.config import settings
from app.logger import setup_logging, logger
from app.collector.netflow import NetFlowCollector

async def main():
    setup_logging()
    logger.info("otto_net_starting", version="1.0.0")

    # Internal Buffer
    queue = asyncio.Queue(maxsize=settings.QUEUE_MAXSIZE)

    # Ingestion Layer
    loop = asyncio.get_running_loop()
    
    # NetFlow Collector
    transport, protocol = await loop.create_datagram_endpoint(
        lambda: NetFlowCollector(queue),
        local_addr=(settings.NETFLOW_HOST, settings.NETFLOW_PORT)
    )

    # Consumers (Workers)
    from app.worker import FlowWorker
    worker = FlowWorker(queue)
    worker_task = asyncio.create_task(worker.run())


    try:
        # Keep alive
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        logger.info("otto_net_shutting_down")
    finally:
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass
        transport.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
