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
