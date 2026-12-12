import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime, timezone
from app.models.flow import FlowEvent
from app.storage.postgres import PostgresStorage
from app.storage.clickhouse import ClickHouseStorage

@pytest.mark.asyncio
async def test_postgres_storage_connect_and_save():
    storage = PostgresStorage()
    
    # Mock pool and connection
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn
    
    with patch("asyncpg.create_pool", new_callable=AsyncMock) as mock_create_pool:
        mock_create_pool.return_value = mock_pool
        await storage.connect()
        
        assert storage.pool == mock_pool
        mock_conn.execute.assert_called() # Database initialization
        
        # Test save_batch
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
            output_interface=0,
            src_country="US",
            src_hostname="host.example.com",
            is_anomaly=False
        )
        
        await storage.save_batch([event])
        mock_conn.executemany.assert_called_once()

@pytest.mark.asyncio
async def test_postgres_connect_failure():
    storage = PostgresStorage()
    with patch("asyncpg.create_pool", new_callable=AsyncMock, side_effect=Exception("conn refused")):
        await storage.connect()
        assert storage.pool is None


@pytest.mark.asyncio
async def test_postgres_save_batch_no_pool():
    storage = PostgresStorage()
    # pool=None, should return silently
    await storage.save_batch([])


@pytest.mark.asyncio
async def test_postgres_save_batch_insert_error():
    storage = PostgresStorage()
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_conn.executemany.side_effect = Exception("insert error")
    mock_pool.acquire.return_value.__aenter__.return_value = mock_conn

    with patch("asyncpg.create_pool", new_callable=AsyncMock, return_value=mock_pool):
        await storage.connect()

    event = FlowEvent(
        src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
        bytes=0, packets=0, start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
    )
    with patch("asyncio.sleep", new_callable=AsyncMock):
        await storage.save_batch([event])  # should retry then log error, not raise


@pytest.mark.asyncio
async def test_clickhouse_storage_connect_and_save():
    storage = ClickHouseStorage()
    
    mock_client = MagicMock()
    with patch("app.storage.clickhouse.Client", return_value=mock_client):
        await storage.connect()
        assert storage.client == mock_client
        mock_client.execute.assert_any_call("CREATE DATABASE IF NOT EXISTS otto")
        
        # Test save_batch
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
        
        await storage.save_batch([event])
        mock_client.execute.assert_any_call(
            "INSERT INTO otto.flows VALUES",
            [(event.start_time.replace(tzinfo=None), "192.168.1.1", "10.0.0.1", 80, 443, 6, 100, 1, "", "", "", "")]
        )


@pytest.mark.asyncio
async def test_clickhouse_connect_failure():
    storage = ClickHouseStorage()
    with patch("app.storage.clickhouse.Client", side_effect=Exception("conn refused")):
        await storage.connect()
        assert storage.client is None


@pytest.mark.asyncio
async def test_clickhouse_save_batch_no_client():
    storage = ClickHouseStorage()
    await storage.save_batch([])  # client=None, should return silently


@pytest.mark.asyncio
async def test_clickhouse_save_batch_insert_error():
    storage = ClickHouseStorage()
    mock_client = MagicMock()
    # 2 calls for init_db, then 3 failures (1 attempt + 2 retries)
    mock_client.execute.side_effect = [None, None] + [Exception("insert error")] * 3
    with patch("app.storage.clickhouse.Client", return_value=mock_client):
        await storage.connect()

    event = FlowEvent(
        src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=0, dst_port=0, protocol=0,
        bytes=0, packets=0, start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc), input_interface=0, output_interface=0
    )
    with patch("asyncio.sleep", new_callable=AsyncMock):
        await storage.save_batch([event])  # should retry then log error, not raise
