import pytest
from datetime import datetime, timezone
from app.models.flow import FlowEvent
from app.analysis.traffic import TrafficAnalyzer

def test_traffic_analyzer_normal():
    analyzer = TrafficAnalyzer()
    
    event = FlowEvent(
        src_ip="192.168.1.1",
        dst_ip="10.0.0.1",
        src_port=123,
        dst_port=456,
        protocol=6,
        bytes=1000,
        packets=10,
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        input_interface=0,
        output_interface=0
    )
    
    results = analyzer.analyze([event])
    assert len(results) == 1
    assert results[0].is_anomaly is False
    assert results[0].anomaly_type is None

def test_traffic_analyzer_ddos_fan_in():
    analyzer = TrafficAnalyzer()
    
    events = [
        FlowEvent(
            src_ip=f"192.168.1.{i}",
            dst_ip="10.0.0.1",
            src_port=123,
            dst_port=456,
            protocol=6,
            bytes=1000,
            packets=10,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            input_interface=0,
            output_interface=0
        )
        for i in range(1005)
    ]
    
    results = analyzer.analyze(events)
    # The 1001st event (index 1000) will have dst_count = 1001 > 1000
    assert results[999].is_anomaly is False
    assert results[1000].is_anomaly is True
    assert results[1000].anomaly_type == "DDOS_FAN_IN"

def test_traffic_analyzer_heavy_flow():
    analyzer = TrafficAnalyzer()
    
    event = FlowEvent(
        src_ip="192.168.1.1",
        dst_ip="10.0.0.1",
        src_port=123,
        dst_port=456,
        protocol=6,
        bytes=200_000_000, # > 100MB
        packets=100,
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        input_interface=0,
        output_interface=0
    )
    
    results = analyzer.analyze([event])
    assert len(results) == 1
    assert results[0].is_anomaly is True
    assert results[0].anomaly_type == "HEAVY_FLOW"

def test_reset_counters():
    analyzer = TrafficAnalyzer()
    analyzer.ip_counters["10.0.0.1"] = 5
    analyzer.reset_counters()
    assert analyzer.ip_counters == {}
