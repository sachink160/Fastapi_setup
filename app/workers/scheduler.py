"""
APScheduler job scheduler
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta
from typing import Optional
import asyncio

from app.logger import get_logger
from app.workers.tasks import (
    cleanup_old_files_task,
    send_reminder_emails_task,
    update_subscription_status_task,
    generate_reports_task,
    health_check_task
)

logger = get_logger(__name__)


class TaskScheduler:
    """Task scheduler using APScheduler"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False
    
    def start(self):
        """Start the scheduler"""
        if not self.is_running:
            self._add_jobs()
            self.scheduler.start()
            self.is_running = True
            logger.info("Task scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("Task scheduler stopped")
    
    def _add_jobs(self):
        """Add scheduled jobs"""
        
        # Daily cleanup at 2 AM
        self.scheduler.add_job(
            cleanup_old_files_task,
            CronTrigger(hour=2, minute=0),
            id="daily_cleanup",
            name="Daily file cleanup",
            replace_existing=True
        )
        
        # Hourly subscription status check
        self.scheduler.add_job(
            update_subscription_status_task,
            IntervalTrigger(hours=1),
            id="subscription_check",
            name="Subscription status check",
            replace_existing=True
        )
        
        # Daily reminder emails at 9 AM
        self.scheduler.add_job(
            send_reminder_emails_task,
            CronTrigger(hour=9, minute=0),
            id="daily_reminders",
            name="Daily reminder emails",
            replace_existing=True
        )
        
        # Weekly reports on Monday at 8 AM
        self.scheduler.add_job(
            generate_reports_task,
            CronTrigger(day_of_week=0, hour=8, minute=0),
            id="weekly_reports",
            name="Weekly reports generation",
            replace_existing=True
        )
        
        # Health check every 5 minutes
        self.scheduler.add_job(
            health_check_task,
            IntervalTrigger(minutes=5),
            id="health_check",
            name="Health check",
            replace_existing=True
        )
        
        logger.info("Scheduled jobs added")
    
    def add_one_time_job(self, func, run_date: datetime, job_id: str, **kwargs):
        """Add a one-time job"""
        self.scheduler.add_job(
            func,
            'date',
            run_date=run_date,
            id=job_id,
            replace_existing=True,
            **kwargs
        )
        logger.info(f"One-time job added: {job_id}")
    
    def add_interval_job(self, func, minutes: int, job_id: str, **kwargs):
        """Add an interval job"""
        self.scheduler.add_job(
            func,
            IntervalTrigger(minutes=minutes),
            id=job_id,
            replace_existing=True,
            **kwargs
        )
        logger.info(f"Interval job added: {job_id}")
    
    def add_cron_job(self, func, cron_expression: str, job_id: str, **kwargs):
        """Add a cron job"""
        self.scheduler.add_job(
            func,
            CronTrigger.from_crontab(cron_expression),
            id=job_id,
            replace_existing=True,
            **kwargs
        )
        logger.info(f"Cron job added: {job_id}")
    
    def remove_job(self, job_id: str):
        """Remove a job"""
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"Job removed: {job_id}")
        except Exception as e:
            logger.error(f"Failed to remove job {job_id}: {str(e)}")
    
    def get_jobs(self):
        """Get all scheduled jobs"""
        return self.scheduler.get_jobs()
    
    def get_job(self, job_id: str):
        """Get a specific job"""
        return self.scheduler.get_job(job_id)
    
    def pause_job(self, job_id: str):
        """Pause a job"""
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"Job paused: {job_id}")
        except Exception as e:
            logger.error(f"Failed to pause job {job_id}: {str(e)}")
    
    def resume_job(self, job_id: str):
        """Resume a job"""
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"Job resumed: {job_id}")
        except Exception as e:
            logger.error(f"Failed to resume job {job_id}: {str(e)}")


# Global scheduler instance
scheduler = TaskScheduler()


async def start_scheduler():
    """Start the scheduler (call this in main.py)"""
    scheduler.start()


async def stop_scheduler():
    """Stop the scheduler (call this in main.py)"""
    scheduler.stop()
