# Architecture: Stock Sentiment Analysis Bot

## System Overview

The Stock Sentiment Analysis Bot is built on a **three-tier architecture** that separates concerns between presentation, application logic, and data management. This architectural pattern provides clear boundaries between components, enabling independent development, testing, and scaling of each layer.

### Three-Tier Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  PRESENTATION LAYER                      │
│  ┌─────────────────────────────────────────────────┐   │
│  │           Streamlit UI (Port 8501)              │   │
│  │  - Interactive dashboard for visualization       │   │
│  │  - Real-time analysis requests                   │   │
│  │  - Historical data charts                        │   │
│  └─────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP/REST
┌──────────────────────┼──────────────────────────────────┐
│                      │    APPLICATION LAYER              │
│  ┌───────────────────▼──────────────────────────────┐  │
│  │         FastAPI REST API (Port 8000)             │  │
│  │  - RESTful endpoints with OpenAPI docs           │  │
│  │  - Request validation and routing                │  │
│  │  - CORS middleware                               │  │
│  └───────────────────┬──────────────────────────────┘  │
│                      │                                   │
│  ┌───────────────────▼──────────────────────────────┐  │
│  │           Analysis Service                        │  │
│  │  - Orchestrates multi-dimensional analysis       │  │
│  │  - Parallel dimension execution (asyncio)        │  │
│  │  - Weighted score aggregation                    │  │
│  └───────────────────┬──────────────────────────────┘  │
│                      │                                   │
│  ┌──────────────┬────┴────┬──────────────┐             │
│  │              │         │              │             │
│  ▼              ▼         ▼              ▼             │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│ │Sentiment │ │Scheduler │ │ Registry │ │  Config  │  │
│ │Analyzer  │ │ Service  │ │          │ │          │  │
│ └──────────┘ └──────────┘ └────┬─────┘ └──────────┘  │
│                                 │                       │
│                    ┌────────────▼─────────────┐        │
│                    │   Dimension Registry     │        │
│                    │  - Plugin discovery      │        │
│                    │  - Instance management   │        │
│                    └────────────┬─────────────┘        │
│                                 │                       │
│              ┌──────────────────┼──────────────┐       │
│              │                  │              │       │
│              ▼                  ▼              ▼       │
│      ┌──────────────┐   ┌──────────────┐  ┌──────────────┐
│      │    News      │   │  Technical   │  │   Volume     │
│      │  Dimension   │   │  Dimension   │  │  Dimension   │
│      └──────┬───────┘   └──────┬───────┘  └──────┬───────┘
└─────────────┼──────────────────┼─────────────────┼────────┘
              │                  │                  │
┌─────────────┼──────────────────┼─────────────────┼────────┐
│             │                  │   DATA LAYER    │        │
│             └──────────────────┼─────────────────┘        │
│                                │                           │
│                    ┌───────────▼───────────┐              │
│                    │   External APIs       │              │
│                    │  - Yahoo Finance      │              │
│                    │  - NewsAPI (optional) │              │
│                    └───────────────────────┘              │
│                                                            │
│                    ┌───────────────────────┐              │
│                    │   SQLite Database     │              │
│                    │  - Analysis history   │              │
│                    │  - Persistent storage │              │
│                    └───────────────────────┘              │
└────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

#### Presentation Layer
The presentation layer provides user-facing interfaces for interacting with the system:

- **Streamlit UI** (`ui/streamlit_app.py`): An interactive web dashboard that allows users to submit analysis requests, visualize results with charts and metrics, and explore historical analysis data. The UI communicates with the application layer via HTTP REST API calls.

#### Application Layer
The application layer contains the core business logic and orchestration:

- **FastAPI Application** (`app/main.py`): The REST API server that exposes endpoints for analysis requests, dimension management, and historical data retrieval. Includes automatic OpenAPI documentation, CORS middleware, and lifecycle management.

- **Analysis Service** (`app/services/analyzer.py`): The central orchestrator that coordinates multi-dimensional analysis. It creates dimension instances, executes them in parallel using asyncio, aggregates weighted scores, and generates recommendations.

- **Sentiment Analyzer** (`app/services/sentiment.py`): Interprets numerical scores and converts them into actionable recommendations (BUY/SELL/HOLD) and trend indicators (BULLISH/BEARISH/NEUTRAL).

- **Scheduler Service** (`app/services/scheduler.py`): Manages periodic analysis tasks for automated monitoring and alerts.

- **Dimension Registry** (`app/dimensions/registry.py`): The plugin management system that discovers, registers, and instantiates dimension modules using a decorator-based pattern.

- **Configuration** (`app/config.py`): Centralized configuration management using Pydantic Settings with environment variable support.

#### Data Layer
The data layer handles persistence and external data retrieval:

- **SQLite Database** (`app/db/`): Stores historical analysis results, enabling trend analysis and performance tracking over time. Uses SQLAlchemy ORM for database interactions.

- **External APIs**: Dimensions fetch data from external sources like Yahoo Finance for price data, news feeds, and market information. The system is designed to gracefully handle API failures without crashing the entire analysis.

### Key Architectural Characteristics

**Modularity**: Each layer and component has well-defined responsibilities with minimal coupling. Dimensions are completely independent modules that can be developed and tested in isolation.

**Extensibility**: The plugin architecture allows new analysis dimensions to be added without modifying core code. The dimension registry automatically discovers and integrates new modules.

**Concurrency**: Asynchronous execution using Python's asyncio enables parallel dimension execution, minimizing latency when fetching data from multiple external sources.

**Resilience**: Graceful degradation ensures that failures in individual dimensions don't prevent the overall analysis from completing. Error handling at each layer provides meaningful feedback to users.

**Scalability**: The stateless API design enables horizontal scaling by running multiple API instances behind a load balancer. The database can be migrated from SQLite to PostgreSQL for production workloads.

**Transparency**: Every analysis result includes detailed breakdowns showing how each dimension contributed to the overall score, enabling users to understand and trust the recommendations.

