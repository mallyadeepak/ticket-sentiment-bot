# Design Document: System Documentation

## Overview

This design document outlines the structure and content for comprehensive system documentation of the Stock Sentiment Analysis Bot. The documentation consists of two primary artifacts: a visionary document that articulates the system's purpose and strategic direction, and an architecture document that provides technical details for developers and operators.

The documentation will be created as markdown files in the repository root, making them easily accessible and version-controlled alongside the codebase.

## Architecture

### Documentation Structure

The system documentation will consist of two main documents:

1. **VISION.md** - Strategic vision and product direction
2. **ARCHITECTURE.md** - Technical architecture and implementation details

Both documents will use ASCII diagrams for visual representation and follow a clear hierarchical structure for easy navigation.

### Content Organization

```
Documentation Hierarchy:
├── VISION.md
│   ├── Vision Statement
│   ├── Problem & Solution
│   ├── Target Users
│   ├── Core Principles
│   ├── Value Proposition
│   └── Future Roadmap
└── ARCHITECTURE.md
    ├── System Overview
    ├── Architecture Diagrams
    ├── Component Details
    ├── Data Flow
    ├── Design Patterns
    ├── Extension Guide
    └── Deployment Architecture
```

## Components and Interfaces

### VISION.md Components

#### Vision Statement
- Articulates the overarching goal of democratizing stock analysis
- Emphasizes the pluggable, extensible nature of the platform
- Highlights the multi-dimensional analysis approach

#### Problem & Solution
- Describes the challenge of synthesizing multiple data sources for stock analysis
- Explains how the system addresses this through modular dimensions
- Positions the system as a framework, not just a tool

#### Target Users
- Individual investors seeking data-driven insights
- Quantitative analysts building custom analysis pipelines
- Developers creating financial analysis tools
- Research teams studying market sentiment

#### Core Principles
- Modularity: Pluggable dimension architecture
- Extensibility: Easy to add new analysis methods
- Transparency: Clear reasoning for recommendations
- Simplicity: Clean APIs and intuitive interfaces
- Reliability: Robust error handling and data validation

#### Value Proposition
- For investors: Multi-dimensional view reduces blind spots
- For developers: Framework for building custom analysis tools
- For researchers: Extensible platform for testing hypotheses
- For teams: Shared infrastructure for analysis workflows

#### Future Roadmap
- Additional dimensions (social media, options flow, insider trading)
- Machine learning integration for pattern recognition
- Real-time streaming analysis
- Portfolio-level analysis
- Backtesting framework
- Custom dimension marketplace

### ARCHITECTURE.md Components

#### System Overview
High-level description of the three-tier architecture:
- Presentation Layer (Streamlit UI)
- Application Layer (FastAPI + Services)
- Data Layer (SQLite + External APIs)

#### Architecture Diagrams

**System Context Diagram:**
Shows external actors (users, data sources) and system boundaries

**Component Diagram:**
Illustrates major components and their relationships

**Data Flow Diagram:**
Traces the flow of analysis requests through the system

**Dimension Plugin Architecture:**
Details the plugin registration and execution model

#### Component Details

**API Layer:**
- FastAPI application (`app/main.py`)
- Route handlers (`app/api/routes.py`)
- Request/response schemas (`app/models/schemas.py`)
- CORS middleware and OpenAPI documentation

**Service Layer:**
- Analysis Service: Orchestrates multi-dimensional analysis
- Sentiment Analyzer: Interprets scores and generates recommendations
- Scheduler Service: Manages periodic analysis tasks

**Dimension System:**
- Base Dimension: Abstract interface for all dimensions
- Dimension Registry: Plugin discovery and management
- Concrete Dimensions: News, Technical, Volume implementations

**Database Layer:**
- SQLAlchemy models for persistence
- Database initialization and session management
- Historical analysis storage

**UI Layer:**
- Streamlit application for interactive visualization
- Real-time analysis requests
- Historical data visualization

#### Data Flow

**Analysis Request Flow:**
1. User submits ticker via API or UI
2. API validates request and extracts parameters
3. Analysis Service creates dimension instances
4. Dimensions execute in parallel using asyncio
5. Results aggregated with weighted scoring
6. Sentiment Analyzer generates recommendation
7. Results persisted to database
8. Response returned to client

**Dimension Execution Flow:**
1. Dimension receives ticker symbol
2. Fetches data from external source (Yahoo Finance, etc.)
3. Performs dimension-specific analysis
4. Calculates normalized score (-1 to 1)
5. Returns DimensionResult with score, details, and metadata

#### Design Patterns

**Plugin Architecture:**
- Dimensions inherit from BaseDimension abstract class
- @DimensionRegistry.register decorator for auto-discovery
- Registry pattern for managing plugin lifecycle
- Strategy pattern for interchangeable analysis algorithms

**Dependency Injection:**
- Settings injected via get_settings() function
- Database sessions injected into route handlers
- Service instances created at module level

**Async/Await Concurrency:**
- All dimension analysis methods are async
- asyncio.gather() for parallel execution
- Non-blocking I/O for external API calls

**Configuration Management:**
- Pydantic Settings for type-safe configuration
- Environment variables for deployment flexibility
- Cached settings instance with @lru_cache

**Error Handling:**
- Graceful degradation when dimensions fail
- Exception capture in asyncio.gather()
- Error responses with meaningful messages

#### Extension Guide

**Adding a New Dimension:**

Step-by-step process:
1. Create new file in `app/dimensions/`
2. Inherit from BaseDimension
3. Define name, description, default_weight class attributes
4. Implement async analyze() method
5. Decorate class with @DimensionRegistry.register
6. Import in registry.py's register_all_dimensions()
7. Add configuration variables to Settings if needed

**Dimension Interface Contract:**
- Must inherit from BaseDimension
- Must define name, description, default_weight
- Must implement async analyze(ticker: str) -> DimensionResult
- Score must be normalized to [-1, 1] range
- Should handle errors gracefully and return meaningful details

**Example Implementations:**
- News Dimension: Fetches RSS feed, performs sentiment analysis
- Technical Dimension: Calculates indicators from price data
- Volume Dimension: Analyzes volume patterns and trends

#### Deployment Architecture

**Docker Containerization:**
- Multi-stage Dockerfile for optimized image size
- Python 3.11 slim base image
- Separate containers for API and UI

**Docker Compose Orchestration:**
- API service on port 8000
- UI service on port 8501
- Shared volume for SQLite database
- Environment variable configuration
- Health checks for service monitoring

**Environment Configuration:**
- .env file for local development
- Environment variables for production
- Secrets management for API keys
- Configurable weights and parameters

**Database Persistence:**
- SQLite for simplicity and portability
- Volume mount for data persistence
- Automatic schema initialization
- Migration strategy for schema changes

**Scaling Considerations:**
- Stateless API design enables horizontal scaling
- Database can be migrated to PostgreSQL for production
- Caching layer (Redis) for frequently accessed data
- Rate limiting for external API calls
- Load balancer for multiple API instances

## Data Models

### Documentation Metadata

```python
class DocumentationSection:
    title: str
    content: str
    subsections: List[DocumentationSection]
    diagrams: List[MermaidDiagram]
```

### ASCII Diagram Types

**System Context:**
```
┌──────┐
│ User │
└──┬───┘
   │
   ├─────────────────┐
   │                 │
   ▼                 ▼
┌─────────────┐  ┌─────────┐
│ Streamlit   │  │ FastAPI │
│     UI      │  │   API   │
└─────────────┘  └────┬────┘
                      │
                      ▼
              ┌───────────────┐
              │   Analysis    │
              │    Service    │
              └───────┬───────┘
                      │
        ┌─────────────┼─────────────┐
        │             │             │
        ▼             ▼             ▼
   ┌────────┐   ┌──────────┐  ┌────────┐
   │  News  │   │Technical │  │ Volume │
   │Dimension│   │Dimension │  │Dimension│
   └───┬────┘   └────┬─────┘  └───┬────┘
       │             │             │
       └─────────────┼─────────────┘
                     │
                     ▼
              ┌─────────────┐
              │Yahoo Finance│
              │  External   │
              │    APIs     │
              └─────────────┘
                     │
                     ▼
              ┌─────────────┐
              │   SQLite    │
              │  Database   │
              └─────────────┘
```

**Component Architecture:**
```
┌─────────────────────────────────────────────────────────┐
│                  PRESENTATION LAYER                      │
│  ┌─────────────────────────────────────────────────┐   │
│  │           Streamlit UI                           │   │
│  └─────────────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────┼──────────────────────────────────┐
│                      │    APPLICATION LAYER              │
│  ┌───────────────────▼──────────────────────────────┐  │
│  │              FastAPI Routes                       │  │
│  └───────────────────┬──────────────────────────────┘  │
│                      │                                   │
│  ┌───────────────────▼──────────────────────────────┐  │
│  │           Analysis Service                        │  │
│  └───────────────────┬──────────────────────────────┘  │
│                      │                                   │
│  ┌──────────────┬────┴────┬──────────────┐             │
│  │              │         │              │             │
│  ▼              ▼         ▼              ▼             │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│ │Sentiment │ │Scheduler │ │ Registry │ │  Config  │  │
│ │Analyzer  │ │ Service  │ │          │ │          │  │
│ └──────────┘ └──────────┘ └────┬─────┘ └──────────┘  │
└──────────────────────────────────┼────────────────────┘
                                   │
┌──────────────────────────────────┼────────────────────┐
│                                  │   DIMENSION LAYER   │
│                    ┌─────────────▼─────────────┐      │
│                    │   Dimension Registry      │      │
│                    └─────────────┬─────────────┘      │
│                                  │                     │
│                    ┌─────────────▼─────────────┐      │
│                    │    Base Dimension         │      │
│                    │      (Abstract)           │      │
│                    └─────────────┬─────────────┘      │
│                                  │                     │
│              ┌───────────────────┼───────────────┐    │
│              │                   │               │    │
│              ▼                   ▼               ▼    │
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
│                    │  (Yahoo Finance)      │              │
│                    └───────────────────────┘              │
│                                                            │
│                    ┌───────────────────────┐              │
│                    │   SQLite Database     │              │
│                    │  (Analysis History)   │              │
│                    └───────────────────────┘              │
└────────────────────────────────────────────────────────────┘
```

**Data Flow:**
```
User
  │
  │ 1. POST /api/analyze {ticker, dimensions}
  ▼
FastAPI
  │
  │ 2. analyze(ticker, dimensions)
  ▼
Analysis Service
  │
  │ 3. create_instances(dimensions)
  ▼
Dimension Registry
  │
  │ 4. [dimension_objects]
  ▼
Analysis Service
  │
  │ 5. Parallel Execution (asyncio.gather)
  ├─────────────┬─────────────┐
  │             │             │
  ▼             ▼             ▼
News Dim    Tech Dim      Vol Dim
  │             │             │
  │ 6. fetch_data(ticker)     │
  ▼             ▼             ▼
Yahoo Finance API (parallel requests)
  │             │             │
  │ 7. data     │             │
  ▼             ▼             ▼
News Dim    Tech Dim      Vol Dim
  │             │             │
  │ 8. DimensionResult        │
  └─────────────┴─────────────┘
                │
                ▼
        Analysis Service
                │
                │ 9. calculate_overall_score()
                │ 10. generate_recommendation()
                ▼
        Analysis Service
                │
                │ 11. save_to_history()
                ▼
          SQLite Database
                │
                │ 12. AnalysisResponse
                ▼
            FastAPI
                │
                │ 13. JSON response
                ▼
             User
```

**Dimension Plugin System:**
```
┌─────────────────────────────────────────┐
│         BaseDimension (Abstract)        │
├─────────────────────────────────────────┤
│ + name: str                             │
│ + description: str                      │
│ + default_weight: float                 │
│ + weight: float                         │
├─────────────────────────────────────────┤
│ + analyze(ticker): DimensionResult      │
│ + get_info(): dict                      │
└──────────────────┬──────────────────────┘
                   │
                   │ inherits
        ┌──────────┼──────────┐
        │          │          │
        ▼          ▼          ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│   News   │ │Technical │ │  Volume  │
│Dimension │ │Dimension │ │Dimension │
├──────────┤ ├──────────┤ ├──────────┤
│name="news"│name="tech"│name="vol" │
└──────────┘ └──────────┘ └──────────┘
        │          │          │
        └──────────┼──────────┘
                   │
                   │ registered in
                   ▼
        ┌─────────────────────┐
        │ DimensionRegistry   │
        ├─────────────────────┤
        │ - _dimensions: dict │
        ├─────────────────────┤
        │ + register()        │
        │ + get(name)         │
        │ + get_all()         │
        │ + create_instance() │
        │ + create_instances()│
        └─────────────────────┘
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Documentation Completeness

*For any* required section defined in the requirements, the generated documentation SHALL include that section with non-empty content.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6**

### Property 2: ASCII Diagram Validity

*For any* ASCII diagram included in the documentation, the diagram SHALL be properly formatted with correct box drawing characters and alignment.

**Validates: Requirements 2.6**

### Property 3: Component Coverage

*For all* major components in the codebase (API, Services, Dimensions, Database, UI), the architecture documentation SHALL include a description of that component.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

### Property 4: Extension Guide Completeness

*For any* developer following the extension guide to add a new dimension, the guide SHALL provide all necessary steps without requiring additional documentation.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**

### Property 5: Deployment Configuration Coverage

*For all* environment variables used in the application, the deployment architecture documentation SHALL describe the variable's purpose and default value.

**Validates: Requirements 6.3**

## Error Handling

### Documentation Generation Errors

- Missing source code files: Document with placeholder and note
- Invalid ASCII diagram formatting: Validate diagrams before inclusion
- Incomplete information: Mark sections as "TODO" with explanation

### Validation Errors

- Broken internal links: Validate all markdown links
- Missing required sections: Fail generation with clear error
- Inconsistent terminology: Use glossary terms consistently

## Testing Strategy

### Unit Tests

Unit tests will verify specific documentation generation functions:

- Section content generation
- ASCII diagram formatting validation
- Markdown formatting
- Link validation

### Property-Based Tests

Property-based tests will validate universal properties across documentation:

- All required sections present (Property 1)
- All ASCII diagrams valid (Property 2)
- All components documented (Property 3)
- Extension guide completeness (Property 4)
- Configuration coverage (Property 5)

Each property test will run a minimum of 100 iterations to ensure comprehensive coverage through randomization.

### Integration Tests

- Generate complete documentation and validate structure
- Verify all links resolve correctly
- Ensure diagrams display correctly in markdown viewers
- Validate cross-references between documents

### Manual Validation

- Review documentation for clarity and completeness
- Verify technical accuracy against codebase
- Test extension guide by following steps
- Validate deployment instructions in clean environment
