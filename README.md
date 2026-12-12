<!-- START_BADGES -->
<p align="center">
  <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/build.svg?job=generate_badges" alt="Build" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/tags"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/version.svg?job=generate_badges" alt="Version" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/coverage.svg?job=generate_badges" alt="Coverage" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/quality.svg?job=generate_badges" alt="Code Quality" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/security/vulnerability_report"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/security.svg?job=generate_badges" alt="Security" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/iac-audit.svg?job=generate_badges" alt="IaC Audit" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/licenses.svg?job=generate_badges" alt="Licenses" style="vertical-align: middle; margin: 0 3px;"></a> <a href="https://gitlab.com/infra-grs/apps/otto-net/-/pipelines"><img src="https://gitlab.com/infra-grs/apps/otto-net/-/jobs/artifacts/main/raw/badges/supply-chain.svg?job=generate_badges" alt="Supply Chain" style="vertical-align: middle; margin: 0 3px;"></a> 
</p>
<!-- END_BADGES -->
# otto-net

<div align="center">
  <p align="center">
    <a href="#spanish">🇨🇴 Español</a> | 
    <a href="#english">🇺🇸 English</a> | 
    <a href="#portuguese">🇧🇷 Português</a>
  </p>
</div>

---

<a name="spanish"></a>
## 🇨🇴 Español

### Descripción del Proyecto
`otto-net` es un recolector y analizador de tráfico de red de alto rendimiento, diseñado con una arquitectura cloud-native, asíncrona y altamente resiliente. Permite la ingesta masiva de datos NetFlow y SNMP para proporcionar visibilidad en tiempo real y análisis histórico profundo.

### 🌟 Características Principales
- **SaaS Ready**: Arquitectura multi-tenant preparada para despliegues escalables.
- **6 Pilares de Arquitectura**: Ingesta, Buffer, Workers, Enriquecimiento, Análisis y Persistencia Dual.
- **RAG (Rule-based Analysis & Geo-enrichment)**: Procesamiento inteligente de flujos con geolocalización y resolución DNS.
- **Dashboard de Observabilidad**: Visualización avanzada mediante Grafana y métricas de Prometheus.

### 🏗️ Arquitectura Técnica de Alto Nivel
```mermaid
graph TD
    subgraph "Capa de Ingesta"
        R1[Dispositivos de Red] -- "NetFlow/UDP" --> NC[Colector NetFlow]
        R1 -- "SNMP" --> SC[Colector SNMP]
    end

    subgraph "Buffer de Procesamiento"
        NC --> IQ["asyncio.Queue"]
    end

    subgraph "Capa de Workers"
        IQ --> FW[Flow Worker]
        FW --> EE["Motor de Enriquecimiento: GeoIP/DNS"]
        FW --> AE["Motor de Análisis: DDoS/TopTalkers"]
    end

    subgraph "Persistencia y UI"
        AE --> DB_PG[("PostgreSQL - Hot")]
        AE --> DB_CH[("ClickHouse - OLAP")]
        DB_PG --> G[("Grafana Dashboard")]
        DB_CH --> G
    end
```

### Diagrama de Secuencia
```mermaid
sequenceDiagram
    participant D as Dispositivo de Red
    participant C as "Colector (UDP 2055)"
    participant Q as "Queue (asyncio)"
    participant W as FlowWorker
    participant E as "Enriquecimiento (GeoIP/DNS)"
    participant S as "Storage (Postgres/ClickHouse)"
    
    D->>C: Envía Paquete NetFlow
    C->>Q: Encola Evento Parcial
    Q->>W: Consume Evento
    W->>E: Solicita GeoIP/DNS
    E-->>W: Retorna Datos Enriquecidos
    W->>S: Persistencia en Lotes (Batching)
    S-->>W: Confirmación
```

### Stack Tecnológico
| Capa | Tecnología |
| :--- | :--- |
| **Backend / API** | Python 3.12 (asyncio) |
| **Ingesta / VoIP** | NetFlow v5/v9, SNMP, UDP |
| **Bases de Datos** | PostgreSQL 16, ClickHouse (OLAP) |
| **UI / Visualización** | Grafana 12.0, Prometheus |

### Requisitos Previos
- Docker & Docker Compose.
- Base de Datos GeoIP (MaxMind) en `./data/`.
- Python 3.12+ (para desarrollo local).

### 🛠️ Instrucciones de Despliegue
1. Configura el archivo `.env` basándote en `.env.example`.
2. Asegúrate de que los directorios `data`, `postgres_data` y `clickhouse_data` tengan permisos de escritura.
3. Copia tu base de datos GeoIP a `./data/GeoLite2-City.mmdb`.

### Inicio Rápido
```bash
docker compose up -d
```

### Ejecución de Pruebas
```bash
# Validar Backend
pytest tests/

# Validar Frontend (Si aplica)
npm run test:vitest
```

### Licencia
Este proyecto está bajo la licencia MIT.

---

<a name="english"></a>
## 🇺🇸 English

### Project Description
`otto-net` is a high-performance network traffic collector and analyzer, designed with a cloud-native, asynchronous, and highly resilient architecture. It enables massive ingestion of NetFlow and SNMP data to provide real-time visibility and deep historical analysis.

### 🌟 Main Features
- **SaaS Ready**: Multi-tenant architecture prepared for scalable deployments.
- **6 Architectural Pillars**: Ingestion, Buffer, Workers, Enrichment, Analysis, and Dual Persistence.
- **RAG (Rule-based Analysis & Geo-enrichment)**: Intelligent flow processing with geolocation and DNS resolution.
- **Observability Dashboard**: Advanced visualization via Grafana and Prometheus metrics.

### 🏗️ High-Level Technical Architecture
```mermaid
graph TD
    subgraph "Ingestion Layer"
        R1[Network Devices] -- "NetFlow/UDP" --> NC[NetFlow Collector]
        R1 -- "SNMP" --> SC[SNMP Collector]
    end

    subgraph "Processing Buffer"
        NC --> IQ["asyncio.Queue"]
    end

    subgraph "Worker Layer"
        IQ --> FW[Flow Worker]
        FW --> EE["Enrichment Engine: GeoIP/DNS"]
        FW --> AE["Analysis Engine: DDoS/TopTalkers"]
    end

    subgraph "Persistence & UI"
        AE --> DB_PG[("PostgreSQL - Hot")]
        AE --> DB_CH[("ClickHouse - OLAP")]
        DB_PG --> G[("Grafana Dashboard")]
        DB_CH --> G
    end
```

### Sequence Diagram
```mermaid
sequenceDiagram
    participant D as Network Device
    participant C as "Collector (UDP 2055)"
    participant Q as "Queue (asyncio)"
    participant W as FlowWorker
    participant E as "Enrichment (GeoIP/DNS)"
    participant S as "Storage (Postgres/ClickHouse)"
    
    D->>C: Sends NetFlow Packet
    C->>Q: Enqueue Partial Event
    Q->>W: Consume Event
    W->>E: Request GeoIP/DNS
    E-->>W: Return Enriched Data
    W->>S: Batch Persistence
    S-->>W: Confirmation
```

### Technical Stack
| Layer | Technology |
| :--- | :--- |
| **Backend / API** | Python 3.12 (asyncio) |
| **Ingestion / VoIP** | NetFlow v5/v9, SNMP, UDP |
| **Databases** | PostgreSQL 16, ClickHouse (OLAP) |
| **UI / Visualization** | Grafana 12.0, Prometheus |

### Prerequisites
- Docker & Docker Compose.
- GeoIP Database (MaxMind) in `./data/`.
- Python 3.12+ (for local development).

### 🛠️ Deployment Instructions
1. Configure the `.env` file based on `.env.example`.
2. Ensure `data`, `postgres_data`, and `clickhouse_data` directories have write permissions.
3. Copy your GeoIP database to `./data/GeoLite2-City.mmdb`.

### Quick Start
```bash
docker compose up -d
```

### Running Tests
```bash
# Validate Backend
pytest tests/

# Validate Frontend (If applicable)
npm run test:vitest
```

### License
This project is licensed under the MIT License.

---

<a name="portuguese"></a>
## 🇧🇷 Português

### Descrição do Projeto
O `otto-net` é um coletor e analisador de tráfego de rede de alto desempenho, projetado com uma arquitetura cloud-native, assíncrona e altamente resiliente. Permite a ingestão massiva de dados NetFlow e SNMP para fornecer visibilidade em tempo real e análise histórica profunda.

### 🌟 Características Principais
- **SaaS Ready**: Arquitetura multi-tenant preparada para implantações escaláveis.
- **6 Pilares de Arquitetura**: Ingestão, Buffer, Workers, Enriquecimento, Análise e Persistência Dual.
- **RAG (Rule-based Analysis & Geo-enrichment)**: Processamento inteligente de fluxos com geolocalização e resolução DNS.
- **Painel de Observabilidade**: Visualização avançada via Grafana e métricas do Prometheus.

### 🏗️ Arquitetura Técnica de Alto Nível
```mermaid
graph TD
    subgraph "Camada de Ingestão"
        R1[Dispositivos de Rede] -- "NetFlow/UDP" --> NC[Coletor NetFlow]
        R1 -- "SNMP" --> SC[Coletor SNMP]
    end

    subgraph "Buffer de Processamento"
        NC --> IQ["asyncio.Queue"]
    end

    subgraph "Camada de Workers"
        IQ --> FW[Flow Worker]
        FW --> EE["Motor de Enriquecimento: GeoIP/DNS"]
        FW --> AE["Motor de Análise: DDoS/TopTalkers"]
    end

    subgraph "Persistência e UI"
        AE --> DB_PG[("PostgreSQL - Hot")]
        AE --> DB_CH[("ClickHouse - OLAP")]
        DB_PG --> G[("Grafana Dashboard")]
        DB_CH --> G
    end
```

### Diagrama de Sequência
```mermaid
sequenceDiagram
    participant D as Dispositivo de Rede
    participant C as "Coletor (UDP 2055)"
    participant Q as "Fila (asyncio)"
    participant W as FlowWorker
    participant E as "Enriquecimento (GeoIP/DNS)"
    participant S as "Armazenamento (Postgres/ClickHouse)"
    
    D->>C: Envia Pacote NetFlow
    C->>Q: Enfileira Evento Parcial
    Q->>W: Consome Evento
    W->>E: Solicita GeoIP/DNS
    E-->>W: Retorna Dados Enriquecidos
    W->>S: Persistência em Lote (Batching)
    S-->>W: Confirmação
```

### Stack Tecnológico
| Camada | Tecnologia |
| :--- | :--- |
| **Backend / API** | Python 3.12 (asyncio) |
| **Ingestão / VoIP** | NetFlow v5/v9, SNMP, UDP |
| **Bancos de Dados** | PostgreSQL 16, ClickHouse (OLAP) |
| **UI / Visualização** | Grafana 12.0, Prometheus |

### Requisitos Prévios
- Docker & Docker Compose.
- Banco de dados GeoIP (MaxMind) em `./data/`.
- Python 3.12+ (para desenvolvimento local).

### 🛠️ Instruções de Implantação
1. Configure o arquivo `.env` com base no `.env.example`.
2. Certifique-se de que os diretórios `data`, `postgres_data` e `clickhouse_data` tenham permissões de gravação.
3. Copie seu banco de dados GeoIP para `./data/GeoLite2-City.mmdb`.

### Início Rápido
```bash
docker compose up -d
```

### Execução de Testes
```bash
# Validar Backend
pytest tests/

# Validar Frontend (Se aplicável)
npm run test:vitest
```

### Licença
Este projeto está licenciado sob a Licença MIT.
