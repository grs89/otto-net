from typing import List, Dict
from app.models.flow import FlowEvent
from app.logger import logger

class TrafficAnalyzer:
    def __init__(self):
        self.ip_counters = {} # To track fan-in/fan-out

    def analyze(self, events: List[FlowEvent]) -> List[FlowEvent]:
        analyzed_events = []
        for event in events:
            is_anomaly = False
            anomaly_type = None
            
            # Simple DDoS check: Rapid connections to a single DST IP (Fan-in)
            # This would normally use a time window, but here we do a per-batch check
            dst_count = self.ip_counters.get(event.dst_ip, 0) + 1
            self.ip_counters[event.dst_ip] = dst_count
            
            if dst_count > 1000: # Threshold for the batch
                is_anomaly = True
                anomaly_type = "DDOS_FAN_IN"
            
            # Top Talkers check (Heavy flows)
            if event.bytes > 100_000_000: # 100MB in a single flow
                is_anomaly = True
                anomaly_type = "HEAVY_FLOW"

            # Reconstruct event with anomaly info
            new_event = FlowEvent(
                **{**event.to_dict(), 
                   "is_anomaly": is_anomaly, 
                   "anomaly_type": anomaly_type}
            )
            analyzed_events.append(new_event)
            
        return analyzed_events

    def reset_counters(self):
        self.ip_counters = {}
