# Stock Sentiment Analysis Bot

A modular, extensible stock sentiment analysis application that analyzes tickers using multiple dimensions (news, technical indicators, volume) with a pluggable architecture.

## Features

- **Multi-dimensional Analysis**: Analyze stocks using news sentiment, technical indicators, and volume patterns
- **Pluggable Architecture**: Easy to add new analysis dimensions
- **RESTful API**: FastAPI backend with automatic OpenAPI documentation
- **Interactive UI**: Streamlit-based dashboard for visualization
- **Historical Tracking**: SQLite database for storing analysis history
- **Batch Analysis**: Analyze multiple tickers simultaneously
- **Docker Support**: Easy deployment with Docker Compose

## Architecture

```
ticket-sentiment-bot/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Configuration management
│   ├── models/schemas.py    # Pydantic models
│   ├── dimensions/          # Analysis plugins
│   │   ├── base.py          # Abstract base dimension
│   │   ├── registry.py      # Dimension discovery
│   │   ├── news.py          # News sentiment
│   │   ├── technical.py     # Technical indicators
│   │   └── volume.py        # Volume analysis
│   ├── db/                  # Database layer
│   ├── services/            # Business logic
│   └── api/routes.py        # API endpoints
├── ui/streamlit_app.py      # Streamlit dashboard
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Quick Start

### Using Docker (Recommended)

1. Clone the repository and navigate to the project directory

2. Copy the environment file:
   ```bash
   cp .env.example .env
   ```

3. (Optional) Add your NewsAPI key to `.env` for additional news sources

4. Build and run:
   ```bash
   docker-compose up --build
   ```

5. Access the applications:
   - **Streamlit UI**: http://localhost:8501
   - **API Documentation**: http://localhost:8000/docs
   - **API Health Check**: http://localhost:8000/api/health

### Local Development

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   python -m textblob.download_corpora
   ```

3. Copy and configure environment:
   ```bash
   cp .env.example .env
   ```

4. Run the API:
   ```bash
   uvicorn app.main:app --reload
   ```

5. In a separate terminal, run Streamlit:
   ```bash
   streamlit run ui/streamlit_app.py
   ```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/analyze` | POST | Analyze a single ticker |
| `/api/analyze/batch` | POST | Analyze multiple tickers |
| `/api/dimensions` | GET | List available dimensions |
| `/api/history/{ticker}` | GET | Get historical analysis |
| `/api/health` | GET | Health check |

### Example Request

```bash
curl -X POST "http://localhost:8000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "dimensions": ["news", "technical", "volume"]}'
```

### Example Response

```json
{
  "ticker": "AAPL",
  "overall_score": 0.45,
  "recommendation": "BUY",
  "trend": "BULLISH",
  "reasoning": "Overall analysis indicates a buying opportunity...",
  "dimensions": {
    "news": {
      "score": 0.6,
      "weight": 0.4,
      "details": "Analyzed 8 articles: 5 positive, 1 negative, 2 neutral"
    },
    "technical": {
      "score": 0.35,
      "weight": 0.35,
      "details": "RSI: 55.2 (bullish); MACD: bullish crossover..."
    },
    "volume": {
      "score": 0.25,
      "weight": 0.25,
      "details": "Volume ratio: 1.15x average; Trend: stable"
    }
  },
  "timestamp": "2026-02-17T10:30:00Z"
}
```

## Dimensions

### News Dimension
Fetches recent news from Yahoo Finance RSS feed (with NewsAPI fallback) and performs sentiment analysis using TextBlob.

### Technical Dimension
Calculates technical indicators:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- SMA 20/50 (Simple Moving Averages)
- Bollinger Bands

### Volume Dimension
Analyzes volume patterns:
- Volume ratio (current vs average)
- Volume trend analysis
- Price-volume divergence detection

## Adding Custom Dimensions

1. Create a new file in `app/dimensions/`:

```python
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult

@DimensionRegistry.register
class MyCustomDimension(BaseDimension):
    name = "custom"
    description = "My custom analysis dimension"
    default_weight = 0.3

    async def analyze(self, ticker: str) -> DimensionResult:
        # Your analysis logic here
        return DimensionResult(
            name=self.name,
            score=0.5,
            weight=self.weight,
            details="Custom analysis results",
            data={}
        )
```

2. Import your dimension in `app/dimensions/registry.py`:

```python
def register_all_dimensions():
    from app.dimensions import news, technical, volume, custom  # Add your module
```

## Configuration

All configuration is done via environment variables. See `.env.example` for available options.

| Variable | Default | Description |
|----------|---------|-------------|
| `API_HOST` | 0.0.0.0 | API bind address |
| `API_PORT` | 8000 | API port |
| `DATABASE_URL` | sqlite:///./sentiment_analysis.db | Database connection |
| `NEWS_API_KEY` | None | NewsAPI key for fallback |
| `NEWS_WEIGHT` | 0.4 | Weight for news dimension |
| `TECHNICAL_WEIGHT` | 0.35 | Weight for technical dimension |
| `VOLUME_WEIGHT` | 0.25 | Weight for volume dimension |

## License

MIT License
