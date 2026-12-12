import pytest
from unittest.mock import patch, MagicMock
from app.telemetry.metrics import start_metrics_server, update_system_metrics, CPU_USAGE, MEM_USAGE

@patch("app.telemetry.metrics.start_http_server")
def test_start_metrics_server(mock_start_http_server):
    start_metrics_server(9091)
    mock_start_http_server.assert_called_once_with(9091)

@patch("psutil.cpu_percent", return_value=45.2)
@patch("psutil.Process")
def test_update_system_metrics(mock_process_class, mock_cpu):
    mock_process = MagicMock()
    mock_process.memory_info.return_value.rss = 104857600 # 100MB
    mock_process_class.return_value = mock_process
    
    update_system_metrics()
    
    assert CPU_USAGE._value.get() == 45.2
    assert MEM_USAGE._value.get() == 104857600
