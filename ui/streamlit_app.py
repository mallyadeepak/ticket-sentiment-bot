"""Streamlit UI for Stock Sentiment Analysis."""
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# API Configuration
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Stock Sentiment Analysis",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Stock Sentiment Analysis")
st.markdown("Analyze stock sentiment using multiple dimensions: News, Technical Indicators, and Volume Analysis.")


def get_dimensions():
    """Fetch available dimensions from API."""
    try:
        response = requests.get(f"{API_URL}/api/dimensions", timeout=10)
        response.raise_for_status()
        return response.json()["dimensions"]
    except Exception as e:
        st.error(f"Failed to fetch dimensions: {e}")
        return []


def analyze_ticker(ticker: str, dimensions: list[str]):
    """Analyze a ticker using the API."""
    try:
        response = requests.post(
            f"{API_URL}/api/analyze",
            json={"ticker": ticker, "dimensions": dimensions},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        st.error(f"API Error: {e.response.text}")
        return None
    except Exception as e:
        st.error(f"Failed to analyze: {e}")
        return None


def analyze_batch(tickers: list[str], dimensions: list[str]):
    """Analyze multiple tickers using the API."""
    try:
        response = requests.post(
            f"{API_URL}/api/analyze/batch",
            json={"tickers": tickers, "dimensions": dimensions},
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["results"]
    except Exception as e:
        st.error(f"Failed to analyze batch: {e}")
        return None


def get_history(ticker: str, limit: int = 20):
    """Get historical analysis for a ticker."""
    try:
        response = requests.get(
            f"{API_URL}/api/history/{ticker}",
            params={"limit": limit},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()["entries"]
    except Exception as e:
        return []


def display_recommendation_badge(recommendation: str):
    """Display colored recommendation badge."""
    colors = {
        "BUY": "green",
        "SELL": "red",
        "HOLD": "orange",
    }
    color = colors.get(recommendation, "gray")
    st.markdown(
        f'<span style="background-color: {color}; color: white; padding: 5px 15px; '
        f'border-radius: 15px; font-weight: bold;">{recommendation}</span>',
        unsafe_allow_html=True,
    )


def display_score_gauge(score: float, title: str):
    """Display a gauge chart for score."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            title={"text": title},
            domain={"x": [0, 1], "y": [0, 1]},
            gauge={
                "axis": {"range": [-1, 1]},
                "bar": {"color": "darkblue"},
                "steps": [
                    {"range": [-1, -0.2], "color": "red"},
                    {"range": [-0.2, 0.2], "color": "yellow"},
                    {"range": [0.2, 1], "color": "green"},
                ],
                "threshold": {
                    "line": {"color": "black", "width": 4},
                    "thickness": 0.75,
                    "value": score,
                },
            },
        )
    )
    fig.update_layout(height=250)
    return fig


def display_dimension_results(dimensions: dict):
    """Display dimension results in expandable sections."""
    for name, result in dimensions.items():
        with st.expander(f"📊 {name.title()} Dimension (Score: {result['score']:.2f})"):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**Details:** {result['details']}")
                st.markdown(f"**Weight:** {result['weight']:.2f}")

            with col2:
                st.plotly_chart(
                    display_score_gauge(result["score"], name.title()),
                    use_container_width=True,
                )

            # Display dimension-specific data
            if name == "news" and result.get("data", {}).get("articles"):
                st.markdown("**Recent Articles:**")
                for article in result["data"]["articles"][:5]:
                    sentiment_emoji = (
                        "🟢" if article["sentiment_label"] == "positive"
                        else "🔴" if article["sentiment_label"] == "negative"
                        else "🟡"
                    )
                    st.markdown(f"- {sentiment_emoji} [{article['title']}]({article['url']})")

            if name == "technical" and result.get("data", {}).get("indicators"):
                indicators = result["data"]["indicators"]
                st.markdown("**Indicators:**")
                ind_cols = st.columns(4)
                if indicators.get("rsi"):
                    ind_cols[0].metric("RSI", f"{indicators['rsi']:.1f}")
                if indicators.get("current_price"):
                    ind_cols[1].metric("Price", f"${indicators['current_price']:.2f}")
                if indicators.get("sma_20"):
                    ind_cols[2].metric("SMA20", f"${indicators['sma_20']:.2f}")
                if indicators.get("sma_50"):
                    ind_cols[3].metric("SMA50", f"${indicators['sma_50']:.2f}")

            if name == "volume" and result.get("data", {}).get("indicators"):
                indicators = result["data"]["indicators"]
                st.markdown("**Volume Metrics:**")
                vol_cols = st.columns(3)
                if indicators.get("volume_ratio"):
                    vol_cols[0].metric("Volume Ratio", f"{indicators['volume_ratio']:.2f}x")
                if indicators.get("volume_trend"):
                    vol_cols[1].metric("Trend", indicators["volume_trend"])
                if indicators.get("price_volume_divergence"):
                    vol_cols[2].metric("Signal", indicators["price_volume_divergence"])


def display_debug_stats(result: dict):
    """Display debug stats and data availability info in an expandable section."""
    with st.expander("🔧 Debug & Data Stats", expanded=False):
        st.markdown("### Query Summary")

        # Overall stats
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Ticker Queried", result["ticker"])
        with col2:
            st.metric("Dimensions Analyzed", len(result["dimensions"]))
        with col3:
            st.metric("Timestamp", result["timestamp"][:19].replace("T", " "))

        st.markdown("---")
        st.markdown("### Data Availability by Dimension")

        for name, dim_result in result["dimensions"].items():
            data = dim_result.get("data", {})

            if name == "news":
                st.markdown("#### 📰 News Dimension")
                articles = data.get("articles", [])
                article_count = data.get("article_count", len(articles))

                stats_cols = st.columns(4)
                stats_cols[0].metric("Articles Found", article_count)
                stats_cols[1].metric("Data Available", "Yes" if article_count > 0 else "No")
                stats_cols[2].metric("Source", "Yahoo Finance RSS")
                stats_cols[3].metric("Sentiment Engine", "TextBlob")

                if articles:
                    # Sentiment breakdown
                    positive = sum(1 for a in articles if a.get("sentiment_label") == "positive")
                    negative = sum(1 for a in articles if a.get("sentiment_label") == "negative")
                    neutral = sum(1 for a in articles if a.get("sentiment_label") == "neutral")

                    st.markdown("**Sentiment Breakdown:**")
                    breakdown_cols = st.columns(3)
                    breakdown_cols[0].metric("Positive", positive, delta=None)
                    breakdown_cols[1].metric("Negative", negative, delta=None)
                    breakdown_cols[2].metric("Neutral", neutral, delta=None)
                else:
                    st.warning("No news articles were retrieved. This may affect sentiment accuracy.")

            elif name == "technical":
                st.markdown("#### 📈 Technical Dimension")
                indicators = data.get("indicators", {})

                # Count available indicators
                indicator_names = ["rsi", "macd", "macd_signal", "macd_histogram",
                                   "sma_20", "sma_50", "ema_12", "ema_26",
                                   "bollinger_upper", "bollinger_middle", "bollinger_lower",
                                   "current_price"]
                available = sum(1 for ind in indicator_names if indicators.get(ind) is not None)

                stats_cols = st.columns(4)
                stats_cols[0].metric("Indicators Available", f"{available}/{len(indicator_names)}")
                stats_cols[1].metric("Data Available", "Yes" if available > 0 else "No")
                stats_cols[2].metric("Source", "yfinance")
                stats_cols[3].metric("Period", "3 months")

                # Show which indicators are missing
                missing = [ind for ind in indicator_names if indicators.get(ind) is None]
                if missing:
                    st.warning(f"Missing indicators: {', '.join(missing)}")

                # Raw indicator values table
                if indicators:
                    st.markdown("**Raw Indicator Values:**")
                    indicator_data = []
                    for ind in indicator_names:
                        value = indicators.get(ind)
                        indicator_data.append({
                            "Indicator": ind.upper().replace("_", " "),
                            "Value": f"{value:.4f}" if value is not None else "N/A",
                            "Status": "✅" if value is not None else "❌"
                        })
                    st.dataframe(pd.DataFrame(indicator_data), use_container_width=True, hide_index=True)

            elif name == "volume":
                st.markdown("#### 📊 Volume Dimension")
                indicators = data.get("indicators", {})
                analysis = data.get("analysis", {})

                stats_cols = st.columns(4)
                stats_cols[0].metric("Current Volume", f"{indicators.get('current_volume', 0):,}")
                stats_cols[1].metric("Avg Volume", f"{indicators.get('average_volume', 0):,}")
                stats_cols[2].metric("Source", "yfinance")
                stats_cols[3].metric("Data Available", "Yes" if indicators else "No")

                if analysis:
                    st.markdown("**Analysis Signals:**")
                    analysis_cols = st.columns(3)
                    analysis_cols[0].metric("Volume Spike", analysis.get("volume_spike", "N/A"))
                    analysis_cols[1].metric("Trend Signal", analysis.get("trend_signal", "N/A"))
                    analysis_cols[2].metric("Divergence", analysis.get("divergence_signal", "N/A"))

            st.markdown("---")


# Sidebar
st.sidebar.header("Configuration")

# Dimension selection
dimensions = get_dimensions()
dimension_names = [d["name"] for d in dimensions]
selected_dimensions = st.sidebar.multiselect(
    "Select Dimensions",
    dimension_names,
    default=dimension_names,
    help="Choose which analysis dimensions to use",
)

# Analysis mode
analysis_mode = st.sidebar.radio(
    "Analysis Mode",
    ["Single Ticker", "Multiple Tickers"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### About")
st.sidebar.markdown(
    """
    This app analyzes stock sentiment using:
    - **News**: Sentiment from recent articles
    - **Technical**: RSI, MACD, Moving Averages
    - **Volume**: Volume patterns and divergence
    """
)

# Main content
if analysis_mode == "Single Ticker":
    col1, col2 = st.columns([3, 1])
    with col1:
        ticker = st.text_input(
            "Enter Stock Ticker",
            placeholder="e.g., AAPL, GOOGL, MSFT",
            help="Enter a valid stock ticker symbol",
        ).upper().strip()
    with col2:
        st.write("")
        st.write("")
        analyze_button = st.button("🔍 Analyze", type="primary", use_container_width=True)

    if analyze_button and ticker:
        if not selected_dimensions:
            st.warning("Please select at least one dimension")
        else:
            with st.spinner(f"Analyzing {ticker}..."):
                result = analyze_ticker(ticker, selected_dimensions)

            if result:
                # Results header
                st.markdown("---")
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("Ticker", result["ticker"])
                with col2:
                    st.metric("Overall Score", f"{result['overall_score']:.2f}")
                with col3:
                    display_recommendation_badge(result["recommendation"])
                with col4:
                    st.metric("Trend", result["trend"])

                # Reasoning
                st.markdown("### Analysis Summary")
                st.info(result["reasoning"])

                # Overall gauge
                st.plotly_chart(
                    display_score_gauge(result["overall_score"], "Overall Sentiment"),
                    use_container_width=True,
                )

                # Dimension details
                st.markdown("### Dimension Breakdown")
                display_dimension_results(result["dimensions"])

                # Debug stats section
                st.markdown("### Debug & Stats")
                display_debug_stats(result)

                # Historical data
                history = get_history(ticker)
                if history:
                    st.markdown("### Historical Analysis")
                    df = pd.DataFrame(history)
                    df["timestamp"] = pd.to_datetime(df["timestamp"])

                    fig = px.line(
                        df,
                        x="timestamp",
                        y="overall_score",
                        title=f"{ticker} Sentiment History",
                        markers=True,
                    )
                    fig.add_hline(y=0.2, line_dash="dash", line_color="green", annotation_text="Buy threshold")
                    fig.add_hline(y=-0.2, line_dash="dash", line_color="red", annotation_text="Sell threshold")
                    st.plotly_chart(fig, use_container_width=True)

else:
    # Multiple tickers mode
    tickers_input = st.text_area(
        "Enter Tickers (comma-separated)",
        placeholder="AAPL, GOOGL, MSFT, AMZN, META",
        help="Enter up to 20 tickers separated by commas",
    )

    if st.button("🔍 Analyze All", type="primary"):
        if not tickers_input:
            st.warning("Please enter at least one ticker")
        elif not selected_dimensions:
            st.warning("Please select at least one dimension")
        else:
            tickers = [t.strip().upper() for t in tickers_input.split(",") if t.strip()]
            tickers = tickers[:20]  # Limit to 20

            with st.spinner(f"Analyzing {len(tickers)} tickers..."):
                results = analyze_batch(tickers, selected_dimensions)

            if results:
                # Summary table
                st.markdown("### Analysis Results")

                summary_data = []
                for r in results:
                    summary_data.append({
                        "Ticker": r["ticker"],
                        "Score": r["overall_score"],
                        "Recommendation": r["recommendation"],
                        "Trend": r["trend"],
                    })

                df = pd.DataFrame(summary_data)

                # Color-coded recommendation column
                def color_recommendation(val):
                    colors = {"BUY": "green", "SELL": "red", "HOLD": "orange"}
                    return f"background-color: {colors.get(val, 'gray')}; color: white"

                styled_df = df.style.applymap(color_recommendation, subset=["Recommendation"])
                st.dataframe(styled_df, use_container_width=True)

                # Comparison chart
                fig = px.bar(
                    df,
                    x="Ticker",
                    y="Score",
                    color="Recommendation",
                    color_discrete_map={"BUY": "green", "SELL": "red", "HOLD": "orange"},
                    title="Sentiment Comparison",
                )
                fig.add_hline(y=0.2, line_dash="dash", line_color="green")
                fig.add_hline(y=-0.2, line_dash="dash", line_color="red")
                st.plotly_chart(fig, use_container_width=True)

                # Detailed results
                st.markdown("### Detailed Results")
                for result in results:
                    with st.expander(f"{result['ticker']} - {result['recommendation']}"):
                        st.info(result["reasoning"])
                        display_dimension_results(result["dimensions"])
                        display_debug_stats(result)
