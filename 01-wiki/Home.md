# Documentación de Arquitectura - otto-net / Architecture Documentation - otto-net

---

## 🇪🇸 Versión en Español

`otto-net` es un recolector y analizador de tráfico de red de alto rendimiento, diseñado con una arquitectura cloud-native, asíncrona y resiliente.

### Descripción General del Sistema

El sistema sigue el patrón **Producer-Consumer** (Productor-Consumidor) para desacoplar la ingesta de datos a alta velocidad de las tareas de enriquecimiento y persistencia, que son más costosas computacionalmente.

```mermaid
graph TD
    subgraph "Capa de Ingesta"
        R1[Dispositivos de Red] -- NetFlow/IPFIX --> NC[Colector NetFlow]
        R1 -- SNMP --> SC[Colector SNMP]
    end

    subgraph "Buffer de Procesamiento"
        NC --> IQ[asyncio.Queue]
    end

    subgraph "Capa de Workers (Consumidor)"
        IQ --> FW[Flow Worker]
        FW --> GE[Enriquecimiento GeoIP]
        FW --> DE[Enriquecimiento DNS]
        FW --> TA[Analizador de Tráfico]
    end

    subgraph "Capa de Persistencia"
        TA --> DB_PG[(PostgreSQL)]
        TA --> DB_CH[(ClickHouse)]
    end

    subgraph "Observabilidad"
        OT[Prometheus Metrics] --> G[(Grafana)]
        DB_PG --> G
        DB_CH --> G
    end
```

### Desglose de Componentes

1.  **Capa de Ingesta (Colectores)**:
    - **Colector NetFlow**: Implementación de `asyncio.DatagramProtocol` que escucha paquetes UDP. Soporta NetFlow v5 (v9/IPFIX en desarrollo).
    - **Colector SNMP**: Sondeo asíncrono de métricas de interfaz y capacidad del dispositivo.
    - **SSH Control Plane**: Usa `asyncssh` para tareas de gestión remota (validación de exportadores, estado del dispositivo).

2.  **Pipeline de Procesamiento**:
    - **Buffer Interno**: Una `asyncio.Queue` con tamaño configurable gestiona picos de tráfico.
    - **Flow Worker**: Orquestador que consume de la cola, enriquece y gestiona la persistencia por lotes.

3.  **Motor de Enriquecimiento**:
    - **GeoIP**: Uso local de MaxMind GeoLite2 con caché LRU para evitar latencia externa.
    - **DNS Reverso**: Resolución asíncrona mediante `aiodns` con caché basada en TTL.

4.  **Análisis de Tráfico**:
    - Motor basado en reglas que detecta: **Top Talkers**, **DDoS Fan-in/out** y anomalías de protocolo.

5.  **Persistencia Dual**:
    - **PostgreSQL**: Datos recientes, alertas y estado del sistema.
    - **ClickHouse**: Análisis de series temporales de alto volumen a largo plazo.
    - **Resiliencia**: Inserciones en lotes de 500, escritura paralela y tolerancia a fallos independiente por backend.

6.  **Observabilidad**:
    - **Prometheus & Grafana**: Métricas internas de salud y visualización unificada del tráfico.

---

## 🇺🇸 English Version

`otto-net` is a high-performance network traffic collector and analyzer designed with a cloud-native, asynchronous, and resilient architecture.

### System Overview

The system follows a **Producer-Consumer** pattern to decouple high-speed network data ingestion from computationally expensive enrichment and persistence tasks.

### Component Breakdown

1.  **Ingestion Layer (Collectors)**:
    - **NetFlow Collector**: `asyncio.DatagramProtocol` implementation for UDP packets. Supports NetFlow v5 with a scalable architecture for v9 and IPFIX.
    - **SNMP Collector**: Asynchronous polling of interface metrics and device capacity (counters).
    - **SSH Control Plane**: `asyncssh` for remote device management (exporter validation, device state).

2.  **Processing Pipeline**:
    - **Internal Buffer**: `asyncio.Queue` with configurable `maxsize` to handle traffic spikes.
    - **Flow Worker**: Orchestrator that consumes from the queue, triggers enrichment, and manages batch persistence.

3.  **Enrichment Engine**:
    - **GeoIP**: Local MaxMind GeoLite2 usage with LRU cache to minimize latency.
    - **Reverse DNS**: Asynchronous resolution using `aiodns` with a TTL-based cache.

4.  **Traffic Analysis**:
    - Rule-based engine for: **Top Talkers**, **DDoS Patterns** (Fan-in/Fan-out), and protocol anomalies.

5.  **Multi-Storage Persistence**:
    - **PostgreSQL (Hot Data/Alerts)**: Stores recent flow events, system state, and identified anomalies.
    - **ClickHouse (Long-term Analytics)**: Optimized for high-volume time-series data.
    - **Resilience**: Batch insertions (500 records), asynchronous parallel writing, and independent backend fault tolerance.

6.  **Observability**:
    - **Prometheus & Grafana**: Internal health metrics (telemetry) and unified traffic analysis visualization.

---

## Data Model / Modelo de Datos (FlowEvent)

| Field / Campo | Description / Descripción | Type / Tipo |
| :--- | :--- | :--- |
| `src_ip` | Dirección IP Origen / Source IP | String (INET) |
| `dst_ip` | Dirección IP Destino / Destination IP | String (INET) |
| `src_port` | Puerto Origen / Source Port | Integer |
| `dst_port` | Puerto Destino / Destination Port | Integer |
| `protocol` | Número de Protocolo IANA / IANA Protocol Number | Integer |
| `bytes` | Total de bytes en el flujo / Total bytes | BigInt |
| `packets` | Total de paquetes / Total packets | Integer |
| `start_time` | Marca de tiempo inicial / Start timestamp | DateTime |
| `src_country` | País enriquecido (GeoIP) / Enriched Country | String |
| `src_hostname` | Hostname enriquecido (DNS) / Enriched Hostname | String |
