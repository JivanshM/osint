"""
Rate Limiter — Token-bucket rate limiting per API provider.
Ensures compliance with each provider's terms of service.
"""
from __future__ import annotations

import time
import threading
import structlog

logger = structlog.get_logger()


class TokenBucketLimiter:
    """
    Token-bucket rate limiter with configurable QPS per API.
    Thread-safe for concurrent agent operations.
    """

    def __init__(self, max_tokens: int, refill_rate: float):
        """
        Args:
            max_tokens: Maximum burst capacity
            refill_rate: Tokens added per second
        """
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self.tokens = float(max_tokens)
        self.last_refill = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, tokens: int = 1, block: bool = True) -> bool:
        """
        Acquire tokens. Blocks until tokens are available if block=True.

        Args:
            tokens: Number of tokens to acquire
            block: If True, wait until tokens are available

        Returns:
            True if tokens were acquired
        """
        while True:
            with self._lock:
                self._refill()
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return True

            if not block:
                return False

            # Wait for tokens to refill
            wait_time = tokens / self.refill_rate
            time.sleep(min(wait_time, 1.0))

    def _refill(self):
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.last_refill = now
        self.tokens = min(self.max_tokens, self.tokens + elapsed * self.refill_rate)


# Pre-configured limiters matching API provider terms
API_RATE_LIMITS: dict[str, TokenBucketLimiter] = {
    "exa": TokenBucketLimiter(max_tokens=10, refill_rate=10.0),         # ~100 QPS burst 10
    "firecrawl": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),     # Conservative
    "jina": TokenBucketLimiter(max_tokens=10, refill_rate=5.0),
    "osint_industries": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),
    "fullcontact": TokenBucketLimiter(max_tokens=10, refill_rate=10.0), # 40ms response ≈ 25 QPS
    "dehashed": TokenBucketLimiter(max_tokens=5, refill_rate=3.0),
    "seon": TokenBucketLimiter(max_tokens=5, refill_rate=5.0),
    "shodan": TokenBucketLimiter(max_tokens=1, refill_rate=1.0),        # Free tier: 1 QPS
    "grayhat": TokenBucketLimiter(max_tokens=3, refill_rate=1.0),
    "intelx": TokenBucketLimiter(max_tokens=3, refill_rate=1.0),
    "opencorporates": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),
    "sayari": TokenBucketLimiter(max_tokens=5, refill_rate=3.0),
    "chainalysis": TokenBucketLimiter(max_tokens=5, refill_rate=5.0),
    "zerion": TokenBucketLimiter(max_tokens=5, refill_rate=3.0),
    "darkowl": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),
    "datastreamer": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),
    "spycloud": TokenBucketLimiter(max_tokens=5, refill_rate=3.0),
    "ipqs": TokenBucketLimiter(max_tokens=5, refill_rate=5.0),
    "gdelt": TokenBucketLimiter(max_tokens=5, refill_rate=2.0),
    "acled": TokenBucketLimiter(max_tokens=3, refill_rate=1.0),
    "open_meteo": TokenBucketLimiter(max_tokens=10, refill_rate=5.0),
    "peakvisor": TokenBucketLimiter(max_tokens=3, refill_rate=1.0),
}


def rate_limit(api_name: str):
    """
    Decorator that rate-limits API calls.

    Usage:
        @rate_limit("shodan")
        def my_shodan_call():
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            limiter = API_RATE_LIMITS.get(api_name)
            if limiter:
                limiter.acquire()
                logger.debug("Rate limit acquired", api=api_name)
            return func(*args, **kwargs)
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator
