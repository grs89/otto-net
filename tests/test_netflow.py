import asyncio
import struct
import pytest
from datetime import datetime, timezone
from app.collector.netflow import NetFlowCollector
from app.models.flow import FlowEvent

@pytest.mark.asyncio
async def test_parse_v5():
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    
    # Header: v5, count=1, uptime=1000, unix_secs=1600000000, nsecs=0, seq=1, engine=0, engine_id=0, sampling=0
    header = struct.pack('!HHIIIIBBH', 5, 1, 1000, 1600000000, 0, 1, 0, 0, 0)
    
    # Record (48 bytes): src_ip, dst_ip, nexthop, input, output, pkts, bytes, first, last, src_port, dst_port, pad, tcp_flags, prot, tos, src_as, dst_as, src_mask, dst_mask, pad
    # 192.168.1.1 (0xC0A80101), 10.0.0.1 (0x0A000001), 0.0.0.0, 1, 2, 10, 1000, 0, 0, 123, 456, 0, 0, 6, 0, 0, 0, 24, 24, 0
    record = struct.pack('!IIIHHIIIIHHBBBBHHBBH', 
                         0xC0A80101, 0x0A000001, 0, 1, 2, 10, 1000, 0, 0, 123, 456, 0, 0, 6, 0, 0, 0, 24, 24, 0)
    
    collector.datagram_received(header + record, ("127.0.0.1", 12345))
    
    flow = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert flow.src_ip == "192.168.1.1"
    assert flow.dst_ip == "10.0.0.1"
    assert flow.bytes == 1000
    assert flow.protocol == 6

@pytest.mark.asyncio
async def test_parse_v9():
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    addr = ("127.0.0.1", 12345)

    # 1. Template
    header = struct.pack('!HHIIII', 9, 1, 1000, 1600000000, 1, 1)
    template_flowset = struct.pack('!HHHH HHHH', 
                                   0, 16, # ID 0, Len 16
                                   256, 2, # Temp 256, 2 fields
                                   8, 4, # SRC_IP
                                   12, 4) # DST_IP
    collector.datagram_received(header + template_flowset, addr)

    # 2. Data
    data_header = struct.pack('!HHIIII', 9, 1, 1010, 1600000010, 2, 1)
    data_flowset = struct.pack('!HH II', 256, 12, 0xC0A80102, 0x0A000002)
    collector.datagram_received(data_header + data_flowset, addr)

    flow = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert flow.src_ip == "192.168.1.2"
    assert flow.dst_ip == "10.0.0.2"
