from prometheus_client import start_http_server, Counter, Gauge, Summary
import psutil
import os

# Definitions
FLOWS_INGESTED = Counter('otto_flows_ingested_total', 'Total flows received by collector')
FLOWS_PROCESSED = Counter('otto_flows_processed_total', 'Total flows processed and enriched')
FLOWS_DROPPED = Counter('otto_flows_dropped_total', 'Total flows dropped due to queue full')
STORAGE_ERRORS = Counter('otto_storage_errors_total', 'Total errors per backend', ['backend'])
QUEUE_SIZE = Gauge('otto_queue_size', 'Current items in the internal queue')
CPU_USAGE = Gauge('otto_cpu_usage_percent', 'System CPU usage')
MEM_USAGE = Gauge('otto_memory_usage_bytes', 'Process memory usage')

def start_metrics_server(port=9090):
    start_http_server(port)

def update_system_metrics():
    CPU_USAGE.set(psutil.cpu_percent())
    MEM_USAGE.set(psutil.Process(os.getpid()).memory_info().rss)
