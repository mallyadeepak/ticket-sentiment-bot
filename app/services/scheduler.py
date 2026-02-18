"""APScheduler setup for periodic analysis jobs."""
import logging
from typing import Callable

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings

logger = logging.getLogger(__name__)


class SchedulerService:
    """Service for managing scheduled analysis jobs."""

    def __init__(self):
        self.settings = get_settings()
        self.scheduler = AsyncIOScheduler()
        self._watchlist: list[str] = []

    def add_to_watchlist(self, ticker: str):
        """Add a ticker to the watchlist for scheduled analysis."""
        ticker = ticker.upper().strip()
        if ticker not in self._watchlist:
            self._watchlist.append(ticker)
            logger.info(f"Added {ticker} to watchlist")

    def remove_from_watchlist(self, ticker: str):
        """Remove a ticker from the watchlist."""
        ticker = ticker.upper().strip()
        if ticker in self._watchlist:
            self._watchlist.remove(ticker)
            logger.info(f"Removed {ticker} from watchlist")

    def get_watchlist(self) -> list[str]:
        """Get current watchlist."""
        return self._watchlist.copy()

    def clear_watchlist(self):
        """Clear the watchlist."""
        self._watchlist.clear()
        logger.info("Cleared watchlist")

    def schedule_analysis(
        self,
        job_func: Callable,
        interval_minutes: int | None = None,
        job_id: str = "scheduled_analysis",
    ):
        """
        Schedule periodic analysis job.

        Args:
            job_func: Async function to run (should accept list of tickers)
            interval_minutes: Override default interval
            job_id: Unique job identifier
        """
        interval = interval_minutes or self.settings.scheduler_interval_minutes

        # Remove existing job if present
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        self.scheduler.add_job(
            job_func,
            trigger=IntervalTrigger(minutes=interval),
            id=job_id,
            name=f"Analyze watchlist every {interval} minutes",
            replace_existing=True,
        )
        logger.info(f"Scheduled analysis job '{job_id}' every {interval} minutes")

    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")

    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self.scheduler.running


# Global scheduler instance
scheduler_service = SchedulerService()
