"""Rate limiter for HTTP requests."""
import asyncio
import time
from collections import deque
from app.core.config import settings


class RateLimiter:
    """Token bucket rate limiter."""
    
    def __init__(self, max_requests_per_minute: int, delay_ms: int):
        self.max_requests = max_requests_per_minute
        self.delay_ms = delay_ms
        self.requests = deque()
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        """Wait until a request can be made."""
        async with self._lock:
            now = time.time()
            
            # Remove requests older than 1 minute
            while self.requests and now - self.requests[0] > 60:
                self.requests.popleft()
            
            # Check if we've hit the limit
            if len(self.requests) >= self.max_requests:
                wait_time = 60 - (now - self.requests[0])
                await asyncio.sleep(wait_time)
                now = time.time()
                # Clean up again
                while self.requests and now - self.requests[0] > 60:
                    self.requests.popleft()
            
            # Add delay between requests
            if self.delay_ms > 0:
                await asyncio.sleep(self.delay_ms / 1000.0)
            
            self.requests.append(now)


# Global rate limiter instance
rate_limiter = RateLimiter(
    max_requests_per_minute=settings.MAX_REQUESTS_PER_MIN,
    delay_ms=settings.REQUEST_DELAY_MS,
)
