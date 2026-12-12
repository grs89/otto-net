import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime, timezone
from app.models.flow import FlowEvent
from app.worker import FlowWorker

@pytest.mark.asyncio
async def test_flow_worker_batching_and_flush():
    queue = asyncio.Queue()
    
    # Prepopulate queue with 3 events
    for i in range(3):
        event = FlowEvent(
            src_ip="192.168.1.1",
            dst_ip="10.0.0.1",
            src_port=80,
            dst_port=443,
            protocol=6,
            bytes=100,
            packets=1,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            input_interface=0,
            output_interface=0
        )
        await queue.put(event)
        
    with patch("app.worker.GeoIPEnricher") as mock_geoip_class, \
         patch("app.worker.DNSEnricher") as mock_dns_class, \
         patch("app.worker.PostgresStorage") as mock_pg_class, \
         patch("app.worker.ClickHouseStorage") as mock_ch_class, \
         patch("app.worker.TrafficAnalyzer") as mock_analyzer_class, \
         patch("app.worker.settings") as mock_settings:

        mock_analyzer = mock_analyzer_class.return_value
        mock_analyzer.analyze.side_effect = lambda batch: batch
        mock_analyzer.reset_counters = MagicMock()

        # Configure batch size to 2
        mock_settings.STORAGE_BATCH_SIZE = 2
        mock_settings.STORAGE_FLUSH_INTERVAL = 3600
        
        # Mocks
        mock_geoip = mock_geoip_class.return_value
        mock_geoip.lookup.return_value = ("United States", "Mountain View")
        
        mock_dns = mock_dns_class.return_value
        mock_dns.lookup = AsyncMock(return_value="host.example.com")
        
        mock_pg = mock_pg_class.return_value
        mock_pg.connect = AsyncMock()
        mock_pg.save_batch = AsyncMock()
        
        mock_ch = mock_ch_class.return_value
        mock_ch.connect = AsyncMock()
        mock_ch.save_batch = AsyncMock()
        
        worker = FlowWorker(queue)
        
        # Start runner in background task
        worker_task = asyncio.create_task(worker.run())
        
        # Give worker a brief moment to run and process the queue items
        await asyncio.sleep(0.1)
        
        # Verify pg and ch connect was called
        mock_pg.connect.assert_called_once()
        mock_ch.connect.assert_called_once()
        
        # With 3 elements and batch size = 2, it should have flushed once (2 elements),
        # leaving 1 element in worker.batch.
        assert len(worker.batch) == 1
        mock_pg.save_batch.assert_called_once()
        mock_ch.save_batch.assert_called_once()
        
        # Now let's trigger flush manually to check flushing remainder
        await worker.flush()
        assert len(worker.batch) == 0
        assert mock_pg.save_batch.call_count == 2
        
        # Cleanup
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_flow_worker_flush_empty_batch():
    queue = asyncio.Queue()
    with patch("app.worker.GeoIPEnricher"), patch("app.worker.DNSEnricher"), \
         patch("app.worker.PostgresStorage"), patch("app.worker.ClickHouseStorage"), \
         patch("app.worker.TrafficAnalyzer"):
        worker = FlowWorker(queue)
        await worker.flush()  # batch is empty, should return immediately
        assert len(worker.batch) == 0


@pytest.mark.asyncio
async def test_flow_worker_loop_exception():
    """Worker loop catches exceptions and continues."""
    queue = asyncio.Queue()

    event = FlowEvent(
        src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
        bytes=0, packets=0, start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
    )
    await queue.put(event)

    with patch("app.worker.GeoIPEnricher") as mock_geoip_class, \
         patch("app.worker.DNSEnricher") as mock_dns_class, \
         patch("app.worker.PostgresStorage") as mock_pg_class, \
         patch("app.worker.ClickHouseStorage") as mock_ch_class, \
         patch("app.worker.TrafficAnalyzer"), \
         patch("app.worker.settings") as mock_settings:

        mock_settings.STORAGE_BATCH_SIZE = 100
        mock_settings.STORAGE_FLUSH_INTERVAL = 3600
        mock_pg_class.return_value.connect = AsyncMock()
        mock_pg_class.return_value.save_batch = AsyncMock()
        mock_ch_class.return_value.connect = AsyncMock()
        mock_ch_class.return_value.save_batch = AsyncMock()
        mock_geoip_class.return_value.lookup.side_effect = RuntimeError("boom")
        mock_dns_class.return_value.lookup = AsyncMock(return_value=None)

        worker = FlowWorker(queue)
        worker_task = asyncio.create_task(worker.run())
        await asyncio.sleep(0.15)
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_flow_worker_shutdown_flushes_remaining():
    """Cancelling the worker flushes whatever is left in the batch."""
    queue = asyncio.Queue()

    with patch("app.worker.GeoIPEnricher") as mock_geoip_class, \
         patch("app.worker.DNSEnricher") as mock_dns_class, \
         patch("app.worker.PostgresStorage") as mock_pg_class, \
         patch("app.worker.ClickHouseStorage") as mock_ch_class, \
         patch("app.worker.TrafficAnalyzer") as mock_analyzer_class, \
         patch("app.worker.settings") as mock_settings:

        mock_settings.STORAGE_BATCH_SIZE = 100  # never auto-flushes
        mock_settings.STORAGE_FLUSH_INTERVAL = 3600
        mock_pg = mock_pg_class.return_value
        mock_pg.connect = AsyncMock()
        mock_pg.save_batch = AsyncMock()
        mock_ch = mock_ch_class.return_value
        mock_ch.connect = AsyncMock()
        mock_ch.save_batch = AsyncMock()
        mock_geoip_class.return_value.lookup.return_value = (None, None)
        mock_dns_class.return_value.lookup = AsyncMock(return_value=None)
        mock_analyzer = mock_analyzer_class.return_value
        mock_analyzer.analyze.side_effect = lambda batch: batch
        mock_analyzer.reset_counters = MagicMock()

        worker = FlowWorker(queue)
        worker_task = asyncio.create_task(worker.run())

        # Push one event
        event = FlowEvent(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
            bytes=0, packets=0, start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
        )
        await queue.put(event)
        await asyncio.sleep(0.1)  # let worker consume it into batch

        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass

        # flush should have been called with the remaining item
        mock_pg.save_batch.assert_called_once()


@pytest.mark.asyncio
async def test_flow_worker_enrich_dst_hostname():
    """dst_hostname is populated from DNS lookup on dst_ip."""
    queue = asyncio.Queue()

    with patch("app.worker.GeoIPEnricher") as mock_geoip_class, \
         patch("app.worker.DNSEnricher") as mock_dns_class, \
         patch("app.worker.PostgresStorage") as mock_pg_class, \
         patch("app.worker.ClickHouseStorage") as mock_ch_class, \
         patch("app.worker.TrafficAnalyzer"):

        mock_geoip_class.return_value.lookup.return_value = (None, None)
        mock_dns_class.return_value.lookup = AsyncMock(side_effect=["src.host", "dst.host"])
        mock_pg_class.return_value.connect = AsyncMock()
        mock_ch_class.return_value.connect = AsyncMock()

        worker = FlowWorker(queue)
        event = FlowEvent(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
            bytes=0, packets=0, start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
        )
        enriched = await worker.enrich(event)
        assert enriched.src_hostname == "src.host"
        assert enriched.dst_hostname == "dst.host"


@pytest.mark.asyncio
async def test_flow_worker_traffic_analyzer_called_on_flush():
    """TrafficAnalyzer.analyze is called during flush."""
    queue = asyncio.Queue()

    with patch("app.worker.GeoIPEnricher") as mock_geoip_class, \
         patch("app.worker.DNSEnricher") as mock_dns_class, \
         patch("app.worker.PostgresStorage") as mock_pg_class, \
         patch("app.worker.ClickHouseStorage") as mock_ch_class, \
         patch("app.worker.TrafficAnalyzer") as mock_analyzer_class:

        mock_geoip_class.return_value.lookup.return_value = (None, None)
        mock_dns_class.return_value.lookup = AsyncMock(return_value=None)
        mock_pg_class.return_value.connect = AsyncMock()
        mock_pg_class.return_value.save_batch = AsyncMock()
        mock_ch_class.return_value.connect = AsyncMock()
        mock_ch_class.return_value.save_batch = AsyncMock()
        mock_analyzer = mock_analyzer_class.return_value
        mock_analyzer.analyze.side_effect = lambda batch: batch
        mock_analyzer.reset_counters = MagicMock()

        worker = FlowWorker(queue)
        event = FlowEvent(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
            bytes=0, packets=0, start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
        )
        worker.batch = [event]
        await worker.flush()

        mock_analyzer.analyze.assert_called_once_with([event])
        mock_analyzer.reset_counters.assert_called_once()
