import geoip2.database
from functools import lru_cache
from app.config import settings
from app.logger import logger

class GeoIPEnricher:
    def __init__(self):
        try:
            self.reader = geoip2.database.Reader(settings.GEOIP_DB_PATH)
            logger.info("geoip_reader_initialized", path=settings.GEOIP_DB_PATH)
        except FileNotFoundError:
            logger.info("geoip_disabled_db_not_found", path=settings.GEOIP_DB_PATH)
            self.reader = None
        except Exception as e:
            logger.warning("geoip_reader_failed", error=str(e), path=settings.GEOIP_DB_PATH)
            self.reader = None

    @lru_cache(maxsize=10000)
    def lookup(self, ip: str):
        if not self.reader:
            return None, None
        
        try:
            response = self.reader.city(ip)
            return response.country.name, response.city.name
        except Exception:
            return None, None

    def close(self):
        if self.reader:
            self.reader.close()
