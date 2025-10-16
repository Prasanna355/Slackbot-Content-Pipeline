import asyncio
import logging
from typing import Callable, Any
from concurrent.futures import ThreadPoolExecutor
import uuid

logger = logging.getLogger(__name__)

# Global thread pool for running blocking operations
_thread_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="async-worker")

# Track running tasks
_running_tasks = {}


class AsyncTaskProcessor:
    """
    Async task processor for running long-running operations in background
    Compatible with Socket Mode (which doesn't support full asyncio)
    """

    @staticmethod
    def submit_task(func: Callable, *args, task_id: str = None, **kwargs) -> str:
        """
        Submit a task to run in background thread pool
        Returns: task_id for tracking
        """
        if task_id is None:
            task_id = str(uuid.uuid4())[:8]

        logger.info(f"📋 Submitting task {task_id}: {func.__name__}")

        # Submit to thread pool
        future = _thread_pool.submit(func, *args, **kwargs)
        _running_tasks[task_id] = {
            'future': future,
            'function': func.__name__,
            'status': 'running'
        }

        # Add callback to update status
        def on_complete(f):
            try:
                if f.exception():
                    logger.error(f"❌ Task {task_id} failed: {f.exception()}")
                    _running_tasks[task_id]['status'] = 'failed'
                    _running_tasks[task_id]['error'] = str(f.exception())
                else:
                    logger.info(f"✅ Task {task_id} completed successfully")
                    _running_tasks[task_id]['status'] = 'completed'
                    _running_tasks[task_id]['result'] = f.result()
            except Exception as e:
                logger.error(f"❌ Error in task callback: {e}")

        future.add_done_callback(on_complete)

        return task_id

    @staticmethod
    async def run_async(func: Callable, *args, **kwargs) -> Any:
        """
        Run a blocking function asynchronously using thread pool
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(_thread_pool, func, *args, **kwargs)

    @staticmethod
    def get_task_status(task_id: str) -> dict:
        """
        Get status of a running task
        """
        return _running_tasks.get(task_id, {'status': 'not_found'})

    @staticmethod
    def cancel_task(task_id: str) -> bool:
        """
        Attempt to cancel a running task
        """
        if task_id in _running_tasks:
            future = _running_tasks[task_id]['future']
            cancelled = future.cancel()
            if cancelled:
                _running_tasks[task_id]['status'] = 'cancelled'
                logger.info(f"🚫 Task {task_id} cancelled")
            return cancelled
        return False

    @staticmethod
    def get_all_tasks() -> dict:
        """
        Get status of all tasks
        """
        return {
            task_id: {
                'function': info['function'],
                'status': info['status']
            }
            for task_id, info in _running_tasks.items()
        }

    @staticmethod
    def cleanup_completed_tasks():
        """
        Remove completed/failed tasks from tracking
        """
        to_remove = [
            task_id for task_id, info in _running_tasks.items()
            if info['status'] in ['completed', 'failed', 'cancelled']
        ]

        for task_id in to_remove:
            del _running_tasks[task_id]

        if to_remove:
            logger.info(f"🧹 Cleaned up {len(to_remove)} completed tasks")

    @staticmethod
    def shutdown():
        """
        Shutdown the thread pool gracefully
        """
        logger.info("🛑 Shutting down async task processor...")
        _thread_pool.shutdown(wait=True)
        logger.info("✅ Async task processor shutdown complete")
