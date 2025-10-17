"""
Turbo Async Executor - Hyper-Agent-Turbo Optimization Module
Provides optimized async execution with parallel tool calls and rate limiting
"""

import asyncio
from typing import List, Callable, Any, Optional, Coroutine
from concurrent.futures import ThreadPoolExecutor
import time
from python.helpers.print_style import PrintStyle


class TurboAsyncExecutor:
    """Optimized async execution with parallel tool calls and intelligent scheduling"""
    
    def __init__(self, max_workers: int = 10, rate_limit: Optional[int] = None):
        """
        Initialize TurboAsyncExecutor
        
        Args:
            max_workers: Maximum number of parallel workers
            rate_limit: Optional rate limit (requests per second)
        """
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.semaphore = asyncio.Semaphore(max_workers)
        self.rate_limit = rate_limit
        self.last_execution_time = 0
        self.execution_count = 0
        self.total_time = 0
        
    async def execute_parallel(
        self, 
        tasks: List[Coroutine], 
        return_exceptions: bool = True,
        show_progress: bool = False
    ) -> List[Any]:
        """
        Execute multiple tasks in parallel with rate limiting
        
        Args:
            tasks: List of coroutines to execute
            return_exceptions: Whether to return exceptions or raise them
            show_progress: Whether to show progress updates
            
        Returns:
            List of results from all tasks
        """
        if not tasks:
            return []
            
        start_time = time.time()
        
        if show_progress:
            PrintStyle.standard(f"⚡ Executing {len(tasks)} tasks in parallel...")
        
        async with self.semaphore:
            # Apply rate limiting if configured
            if self.rate_limit:
                await self._apply_rate_limit()
            
            results = await asyncio.gather(*tasks, return_exceptions=return_exceptions)
        
        execution_time = time.time() - start_time
        self.execution_count += len(tasks)
        self.total_time += execution_time
        
        if show_progress:
            PrintStyle.standard(
                f"✅ Completed {len(tasks)} tasks in {execution_time:.2f}s "
                f"(avg: {execution_time/len(tasks):.2f}s per task)"
            )
        
        return results
    
    async def execute_with_timeout(
        self, 
        coro: Coroutine, 
        timeout: float,
        default: Any = None
    ) -> Any:
        """
        Execute coroutine with timeout
        
        Args:
            coro: Coroutine to execute
            timeout: Timeout in seconds
            default: Default value to return on timeout
            
        Returns:
            Result of coroutine or default value on timeout
        """
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            PrintStyle.standard(f"⚠️ Task timed out after {timeout}s")
            return default
    
    async def execute_with_retry(
        self,
        coro_factory: Callable[[], Coroutine],
        max_retries: int = 3,
        backoff_factor: float = 2.0,
        initial_delay: float = 1.0
    ) -> Any:
        """
        Execute coroutine with exponential backoff retry
        
        Args:
            coro_factory: Factory function that creates a new coroutine
            max_retries: Maximum number of retry attempts
            backoff_factor: Multiplier for delay between retries
            initial_delay: Initial delay in seconds
            
        Returns:
            Result of successful execution
            
        Raises:
            Exception from last failed attempt
        """
        delay = initial_delay
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                coro = coro_factory()
                return await coro
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    PrintStyle.standard(
                        f"⚠️ Attempt {attempt + 1} failed: {str(e)}. "
                        f"Retrying in {delay:.1f}s..."
                    )
                    await asyncio.sleep(delay)
                    delay *= backoff_factor
        
        # All retries exhausted
        raise last_exception
    
    async def execute_batched(
        self,
        tasks: List[Coroutine],
        batch_size: int = 5,
        show_progress: bool = True
    ) -> List[Any]:
        """
        Execute tasks in batches to control resource usage
        
        Args:
            tasks: List of coroutines to execute
            batch_size: Number of tasks per batch
            show_progress: Whether to show progress updates
            
        Returns:
            List of results from all tasks
        """
        if not tasks:
            return []
        
        results = []
        total_batches = (len(tasks) + batch_size - 1) // batch_size
        
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            batch_num = i // batch_size + 1
            
            if show_progress:
                PrintStyle.standard(
                    f"⚡ Processing batch {batch_num}/{total_batches} "
                    f"({len(batch)} tasks)..."
                )
            
            batch_results = await self.execute_parallel(batch, show_progress=False)
            results.extend(batch_results)
        
        return results
    
    async def _apply_rate_limit(self):
        """Apply rate limiting between executions"""
        if not self.rate_limit:
            return
        
        current_time = time.time()
        time_since_last = current_time - self.last_execution_time
        min_interval = 1.0 / self.rate_limit
        
        if time_since_last < min_interval:
            await asyncio.sleep(min_interval - time_since_last)
        
        self.last_execution_time = time.time()
    
    def get_stats(self) -> dict:
        """Get execution statistics"""
        avg_time = self.total_time / self.execution_count if self.execution_count > 0 else 0
        return {
            'total_executions': self.execution_count,
            'total_time': self.total_time,
            'average_time': avg_time,
            'throughput': self.execution_count / self.total_time if self.total_time > 0 else 0
        }
    
    def reset_stats(self):
        """Reset execution statistics"""
        self.execution_count = 0
        self.total_time = 0


# Global executor instance
_global_executor: Optional[TurboAsyncExecutor] = None


def get_turbo_executor(max_workers: int = 10) -> TurboAsyncExecutor:
    """Get or create global turbo executor instance"""
    global _global_executor
    if _global_executor is None:
        _global_executor = TurboAsyncExecutor(max_workers=max_workers)
    return _global_executor


async def turbo_parallel(*coros, show_progress: bool = False) -> List[Any]:
    """
    Convenience function for parallel execution
    
    Usage:
        results = await turbo_parallel(
            fetch_data(url1),
            fetch_data(url2),
            fetch_data(url3)
        )
    """
    executor = get_turbo_executor()
    return await executor.execute_parallel(list(coros), show_progress=show_progress)


async def turbo_timeout(coro: Coroutine, timeout: float, default: Any = None) -> Any:
    """
    Convenience function for timeout execution
    
    Usage:
        result = await turbo_timeout(slow_operation(), timeout=5.0, default="timeout")
    """
    executor = get_turbo_executor()
    return await executor.execute_with_timeout(coro, timeout, default)

