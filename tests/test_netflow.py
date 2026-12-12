import asyncio
import struct
import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock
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


def test_connection_made():
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    mock_transport = MagicMock()
    mock_transport.get_extra_info.return_value = ("0.0.0.0", 2055)
    collector.connection_made(mock_transport)
    assert collector.transport == mock_transport


@pytest.mark.asyncio
async def test_datagram_received_ipfix_and_unknown():
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    addr = ("127.0.0.1", 12345)

    # IPFIX (version 10) — hits parse_ipfix placeholder
    collector.datagram_received(struct.pack('!H', 10) + b'\x00' * 10, addr)

    # Unknown version — hits warning branch
    collector.datagram_received(struct.pack('!H', 99) + b'\x00' * 10, addr)

    # Queue should stay empty (no flows produced)
    assert queue.empty()


@pytest.mark.asyncio
async def test_v9_options_template_skipped():
    """flowset_id=1 (Options Template) is intentionally a no-op."""
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    addr = ("127.0.0.1", 12345)

    header = struct.pack('!HHIIII', 9, 1, 1000, 1600000000, 1, 1)
    # flowset_id=1 (options), length=8 (header + 4 bytes padding)
    options_flowset = struct.pack('!HH', 1, 8) + b'\x00' * 4
    collector.datagram_received(header + options_flowset, addr)
    assert queue.empty()


@pytest.mark.asyncio
async def test_v9_template_not_found():
    """Data flowset arrives before its template — should be skipped."""
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    addr = ("127.0.0.1", 12345)

    header = struct.pack('!HHIIII', 9, 1, 1000, 1600000000, 1, 1)
    # template_id=300 never registered; data flowset length=12
    data_flowset = struct.pack('!HH II', 300, 12, 0xC0A80103, 0x0A000003)
    collector.datagram_received(header + data_flowset, addr)
    assert queue.empty()


@pytest.mark.asyncio
async def test_v9_field_sizes_1_2_8_bytes():
    """Cover 1-byte (protocol), 2-byte (port), 8-byte (bytes) field parsing."""
    queue = asyncio.Queue()
    collector = NetFlowCollector(queue)
    addr = ("127.0.0.1", 12345)

    # Template: src_ip(8,4), dst_ip(12,4), protocol(4,1), src_port(7,2), bytes(1,8)
    # Total record = 4+4+1+2+8 = 19 bytes; flowset length = 4(hdr) + 4(tmpl_hdr) + 5*4(fields) + 2(padding) = 30?
    # Let's compute: template flowset = flowset_hdr(4) + tmpl_id+count(4) + 5 field entries(20) = 28 bytes total
    tmpl_fields = struct.pack('!HHHHHHHHHH', 8, 4, 12, 4, 4, 1, 7, 2, 1, 8)
    tmpl_hdr = struct.pack('!HH', 257, 5)  # template_id=257, 5 fields
    flowset_len = 4 + 4 + len(tmpl_fields)  # flowset_id+len + tmpl_hdr + fields
    tmpl_flowset = struct.pack('!HH', 0, flowset_len) + tmpl_hdr + tmpl_fields

    header = struct.pack('!HHIIII', 9, 1, 0, 1600000000, 1, 1)
    collector.datagram_received(header + tmpl_flowset, addr)

    # Data: src_ip, dst_ip, protocol=17, src_port=53, bytes=9999
    record = struct.pack('!II', 0xC0A80104, 0x0A000004)  # src_ip, dst_ip
    record += struct.pack('!B', 17)                        # protocol (1 byte)
    record += struct.pack('!H', 53)                        # src_port (2 bytes)
    record += struct.pack('!Q', 9999)                      # bytes (8 bytes)
    data_flowset_len = 4 + len(record)
    data_flowset = struct.pack('!HH', 257, data_flowset_len) + record

    data_header = struct.pack('!HHIIII', 9, 1, 0, 1600000010, 2, 1)
    collector.datagram_received(data_header + data_flowset, addr)

    flow = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert flow.src_ip == "192.168.1.4"
    assert flow.protocol == 17
    assert flow.src_port == 53
    assert flow.bytes == 9999
