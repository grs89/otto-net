import asyncio
import struct
from datetime import datetime, timezone
from app.logger import logger
from app.models.flow import FlowEvent

class NetFlowCollector(asyncio.DatagramProtocol):
    def __init__(self, queue: asyncio.Queue):
        self.queue = queue
        self.templates = {} # For v9/IPFIX
        self._background_tasks = set()

    def connection_made(self, transport):
        self.transport = transport
        logger.info("netflow_collector_started", addr=transport.get_extra_info('sockname'))

    def datagram_received(self, data, addr):
        try:
            version = struct.unpack('!H', data[:2])[0]
            if version == 5:
                self.parse_v5(data)
            elif version == 9:
                self.parse_v9(data, addr)
            elif version == 10: # IPFIX
                self.parse_ipfix()
            else:
                logger.warning("unsupported_netflow_version", version=version, addr=addr)
        except Exception as e:
            logger.error("netflow_parsing_error", error=str(e), addr=addr)

    def parse_v5(self, data):
        # Header: version(2), count(2), sys_uptime(4), unix_secs(4), unix_nsecs(4), flow_sequence(4), engine_type(1), engine_id(1), sampling_interval(2)
        header = struct.unpack('!HHIIIIBBH', data[:24])
        count = header[1]
        
        for i in range(count):
            offset = 24 + (i * 48)
            record = struct.unpack('!IIIHHIIIIHHBBBBHHBBH', data[offset:offset+48])
            
            # Fields based on NetFlow v5 Spec
            flow = FlowEvent(
                src_ip=self.int_to_ip(record[0]),
                dst_ip=self.int_to_ip(record[1]),
                src_port=record[9],
                dst_port=record[10],
                protocol=record[13],
                bytes=record[6],
                packets=record[5],
                start_time=datetime.fromtimestamp(header[3], tz=timezone.utc), # Simplification
                end_time=datetime.fromtimestamp(header[3], tz=timezone.utc),
                input_interface=record[3],
                output_interface=record[4]
            )
            self._submit_flow(flow)

    # Common NetFlow v9 Field Types (from IANA/Cisco Spec)
    FIELD_TYPES = {
        1: "bytes",
        2: "packets",
        4: "protocol",
        7: "src_port",
        8: "src_ip",
        10: "input_interface",
        11: "dst_port",
        12: "dst_ip",
        14: "output_interface"
    }

    def parse_v9(self, data, addr):
        # Header: version(2), count(2), uptime(4), seconds(4), package_seq(4), source_id(4)
        header = struct.unpack('!HHIIII', data[:20])
        offset = 20

        # Process each FlowSet in the packet
        while offset < len(data):
            flowset_id, length = struct.unpack('!HH', data[offset:offset+4])
            flowset_data = data[offset+4:offset+length]
            
            if flowset_id == 0:  # Template FlowSet
                self.handle_template_flowset(flowset_data, addr)
            elif flowset_id == 1: # Options Template
                pass 
            elif flowset_id > 255: # Data FlowSet
                self.handle_data_flowset(flowset_id, flowset_data, addr, header)
            
            offset += length

    def handle_template_flowset(self, data, addr):
        offset = 0
        while offset < len(data):
            template_id, field_count = struct.unpack('!HH', data[offset:offset+4])
            offset += 4
            
            fields = []
            for _ in range(field_count):
                f_type, f_len = struct.unpack('!HH', data[offset:offset+4])
                fields.append((f_type, f_len))
                offset += 4
            
            # Key templates by (source_addr, template_id)
            self.templates[(addr[0], template_id)] = fields
            logger.info("v9_template_registered", template_id=template_id, addr=addr[0], fields=len(fields))

    def handle_data_flowset(self, template_id, data, addr, header):
        template = self.templates.get((addr[0], template_id))
        if not template:
            logger.debug("v9_template_not_found_skipping_flowset", template_id=template_id, addr=addr[0])
            return

        record_len = sum(f[1] for f in template)
        if record_len == 0: return

        offset = 0
        while offset + record_len <= len(data):
            values = {}
            for f_type, f_len in template:
                val = data[offset:offset+f_len]
                offset += f_len
                
                # Simple parsing for common types
                if f_type in self.FIELD_TYPES:
                    field_name = self.FIELD_TYPES[f_type]
                    if f_len == 4 and field_name.endswith("_ip"):
                        values[field_name] = self.int_to_ip(struct.unpack('!I', val)[0])
                    elif f_len == 1:
                        values[field_name] = struct.unpack('!B', val)[0]
                    elif f_len == 2:
                        values[field_name] = struct.unpack('!H', val)[0]
                    elif f_len == 4:
                        values[field_name] = struct.unpack('!I', val)[0]
                    elif f_len == 8:
                        values[field_name] = struct.unpack('!Q', val)[0]

            # Construct FlowEvent if we have enough data
            if "src_ip" in values and "dst_ip" in values:
                flow = FlowEvent(
                    src_ip=values.get("src_ip"),
                    dst_ip=values.get("dst_ip"),
                    src_port=values.get("src_port", 0),
                    dst_port=values.get("dst_port", 0),
                    protocol=values.get("protocol", 0),
                    bytes=values.get("bytes", 0),
                    packets=values.get("packets", 0),
                    start_time=datetime.fromtimestamp(header[3], tz=timezone.utc),
                    end_time=datetime.fromtimestamp(header[3], tz=timezone.utc),
                    input_interface=values.get("input_interface", 0),
                    output_interface=values.get("output_interface", 0)
                )
                self._submit_flow(flow)

    def parse_ipfix(self):
        # Placeholder for IPFIX (similar to v9 but with 10 as version)
        logger.debug("ipfix_received_logic_pending")

    def _submit_flow(self, flow: FlowEvent):
        task = asyncio.create_task(self.queue.put(flow))
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    @staticmethod
    def int_to_ip(n):
        return f"{(n >> 24) & 0xff}.{(n >> 16) & 0xff}.{(n >> 8) & 0xff}.{n & 0xff}"
