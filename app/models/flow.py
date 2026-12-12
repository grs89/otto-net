from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime

@dataclass(frozen=True)
class FlowEvent:
    # Basic flow info
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    protocol: int  # IANA Protocol Number
    
    bytes: int
    packets: int
    
    start_time: datetime
    end_time: datetime
    
    input_interface: int
    output_interface: int
    
    # Enrichment fields (Optional)
    src_country: Optional[str] = None
    src_city: Optional[str] = None
    dst_country: Optional[str] = None
    dst_city: Optional[str] = None
    
    src_hostname: Optional[str] = None
    dst_hostname: Optional[str] = None
    
    # Analytics
    is_anomaly: bool = False
    anomaly_type: Optional[str] = None

    def to_dict(self):
        return asdict(self)
