import asyncio
import aiodns
import time
from app.config import settings
from app.logger import logger

class DNSEnricher:
    def __init__(self):
        self.resolver = aiodns.DNSResolver(timeout=settings.DNS_TIMEOUT)
        self.cache = {} # IP -> (hostname, expiry)
        self.ttl = settings.DNS_CACHE_TTL

    async def lookup(self, ip: str) -> str:
        # Check Cache
        if ip in self.cache:
            hostname, expiry = self.cache[ip]
            if time.time() < expiry:
                return hostname

        # Async lookup
        try:
            result = await asyncio.wait_for(
                self.resolver.gethostbyaddr(ip),
                timeout=settings.DNS_TIMEOUT
            )
            hostname = result.name
            self.cache[ip] = (hostname, time.time() + self.ttl)
            return hostname
        except Exception:
            # Fallback silently
            return None
