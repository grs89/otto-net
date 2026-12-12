# AGENTS.md — otto-net

## Build / Lint / Test Commands
```bash
# Run all tests
pytest tests/

# Run a single test file
pytest tests/test_netflow.py

# Run a single test function (with verbose output)
pytest tests/test_netflow.py::test_parse_v5 -v

# Run tests matching a keyword
pytest tests/ -k "v9"

# Run with live output (no capture)
pytest tests/ -s

# Build Docker image
docker compose build

# Start full stack
docker compose up -d

# Start stack and rebuild
docker compose up -d --build

# View logs
docker compose logs -f otto-net

# Run app locally (requires DBs)
python -m app.main
```

## Code Style Guidelines

### Imports
Order: standard library → third-party → local. Group with single blank lines between groups.

### Formatting
- 4-space indentation. No tabs.
- Max line length: informally ~100 chars.
- Single blank line between top-level definitions, two between classes.
- No trailing whitespace.
- Use descriptive comments prefixed with `# ` for section headers.

### Type Annotations
Use type hints from `typing` on all function signatures, including return types. Use `Optional[T]` for nullable fields, not `T | None`. Use `List[T]`, `Dict[K, V]` from `typing`.

### Naming Conventions
| Kind | Style | Example |
| :--- | :--- | :--- |
| Classes | PascalCase | `NetFlowCollector`, `FlowEvent` |
| Functions / methods | snake_case | `parse_v5()`, `int_to_ip()` |
| Variables | snake_case | `flow`, `template_id` |
| Private methods | snake_case with `_` prefix | `_submit_flow()` |
| Settings / constants | UPPER_SNAKE_CASE | `NETFLOW_HOST` |
| Log event names | snake_case | `"otto_net_starting"` |

### Error Handling
- Catch specific known exceptions when possible (`FileNotFoundError`, `struct.error`), fallback to `Exception` for unexpected errors.
- Never silence errors; always log via `structlog` with a descriptive event key.
- Implement graceful degradation: return None on lookup failure if a dependency is missing.
- Worker loops must wrap the entire body in `try/except Exception` to prevent crashes.

### Logging
Use `structlog` (via `app.logger`). Log events must use snake_case keys and structured context for clarity.

### Async Patterns
- Use `asyncio` throughout for I/O-bound operations.
- Utilize `asyncio.Queue` for producer-consumer patterns.
- Use `asyncio.DatagramProtocol` for UDP reception.
- Employ `asyncio.gather()` for parallel operations.
- Track cleanup for fire-and-forget tasks using `self._background_tasks`.

### Data Classes
- Use immutable dataclasses (`@dataclass(frozen=True)`) for all domain models like `FlowEvent`.

### Package Structure
```
app/
  main.py                 # Entry point
  config.py               # Settings
  logger.py               # structlog setup
  collector/netflow.py    # NetFlow v5/v9/IPFIX parser
  models/flow.py          # FlowEvent dataclass
  enrichment/geoip.py     # GeoIP lookup (MaxMind)
  enrichment/dns.py       # Reverse DNS lookup (aiodns)
  analysis/traffic.py     # DDoS / heavy flow detection
  storage/postgres.py     # PostgreSQL persistence
  storage/clickhouse.py   # ClickHouse persistence
  telemetry/metrics.py    # Prometheus metrics
  parser/                 # Placeholder
tests/
  test_netflow.py         # Parser tests
```